"""Pruebas de regresión y rigor probabilístico derivadas de la auditoría técnica."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pytest

from app.engine.backtracking import BacktrackingConfig, run_backtracking_optimization
from app.engine.las_vegas import LasVegasConfig, _sample_bounded_weights, run_las_vegas_optimization
from app.engine.monte_carlo import MonteCarloConfig, run_monte_carlo_simulation
from app.engine.parallelism import benchmark_monte_carlo_scaling
from app.engine.risk_metrics import compute_risk_metrics
from app.storage.local_store import LocalJSONStore, _safe_filename


def test_monte_carlo_unbiased_no_double_ito_correction() -> None:
    """Verifica que E[V_T / V_0] coincida con exp(T * (μ_log + 0.5 σ²)) sin doble resta de Itô."""
    mu_arith = 0.12
    sigma = 0.25
    dt = 1.0 / 252.0
    mu_log_daily = (mu_arith - 0.5 * sigma * sigma) * dt
    sigma_daily = sigma * np.sqrt(dt)

    # Construimos serie sintética con media y varianza diarias exactas
    rng = np.random.default_rng(7)
    z = rng.standard_normal(500)
    z = (z - np.mean(z)) / np.std(z, ddof=1)
    log_returns = (mu_log_daily + sigma_daily * z).reshape(-1, 1)

    cfg = MonteCarloConfig(
        num_simulations=40_000,
        horizon_days=252,
        initial_capital=10_000.0,
        seed=42,
        use_antithetic=True,
    )
    out = run_monte_carlo_simulation(log_returns, np.array([1.0]), cfg)
    theoretical_return = float(np.exp(mu_arith) - 1.0)  # ~0.127497
    assert out.risk.expected_return == pytest.approx(theoretical_return, abs=0.008)
    assert out.risk.mcse_expected_return > 0
    assert out.risk.ci_95_return_low < out.risk.expected_return < out.risk.ci_95_return_high


def test_exact_discrete_cvar_with_ties_and_zero_variance() -> None:
    # 25 observaciones con empates: 1 pérdida de -50% y 24 pérdidas de -30%
    # Exact ES al 95% (masa 1.25): (1 * 0.50 + 0.25 * 0.30) / 1.25 = 0.46
    finals = np.array([5_000.0] + [7_000.0] * 24, dtype=np.float64)
    risk = compute_risk_metrics(finals, initial_capital=10_000.0, horizon_days=252)
    assert risk.cvar_95 == pytest.approx(0.46, abs=1e-4)

    # Varianza cero no debe inyectar jitter ni producir Sharpe absurdo
    zero_ret = np.zeros((60, 2), dtype=np.float64)
    out_zero = run_monte_carlo_simulation(
        zero_ret,
        np.array([0.5, 0.5]),
        MonteCarloConfig(num_simulations=500, horizon_days=20, initial_capital=10_000.0, seed=1),
    )
    assert out_zero.risk.volatility == 0.0
    assert out_zero.risk.sharpe_ratio == 0.0
    assert out_zero.risk.loss_probability == 0.0

    with pytest.raises(ValueError):
        compute_risk_metrics(finals, initial_capital=10_000.0, horizon_days=0)


def test_las_vegas_hit_and_run_no_boundary_pileup() -> None:
    """Verifica que el muestreo Hit-and-Run no acumula masa artificial en la frontera max_w."""
    rng = np.random.default_rng(123)
    state = np.full(3, 1.0 / 3.0)
    boundary_hits = 0
    samples = 2_000
    for _ in range(samples):
        state = _sample_bounded_weights(rng, 3, 0.0, 0.60, state=state)
        assert np.isclose(np.sum(state), 1.0, atol=1e-6)
        assert np.all(state >= -1e-9) and np.all(state <= 0.60 + 1e-9)
        if np.any(np.isclose(state, 0.60, atol=1e-4)):
            boundary_hits += 1

    # En distribución uniforme continua la probabilidad exacta de tocar la frontera es 0 (< 2%)
    assert boundary_hits / samples < 0.02

    # Verificar que run_las_vegas_optimization funciona y converge
    mu = np.array([0.16, 0.12, 0.08])
    cov = np.diag([0.04, 0.03, 0.02])
    lv = run_las_vegas_optimization(
        mu, cov, ["A", "B", "C"], LasVegasConfig(target_sharpe=0.70, max_iterations=5_000, seed=42)
    )
    assert lv.success is True
    assert lv.best_portfolio.sharpe_ratio >= 0.70


def test_backtracking_spectral_branch_and_bound_prunes_sharpe() -> None:
    tickers = ["A", "B", "C", "D", "E"]
    mu = np.array([0.22, 0.16, 0.12, 0.07, 0.03])
    cov = np.diag([0.05, 0.04, 0.035, 0.03, 0.025])
    out = run_backtracking_optimization(
        mu,
        cov,
        tickers,
        BacktrackingConfig(step_size=0.10, max_weight_per_asset=0.50, objective="max_sharpe"),
    )
    assert out.search_exhausted is True
    assert out.pruned_branches > 0
    assert out.best_portfolio.sharpe_ratio > 0.7


def test_parallelism_rejects_zero_workers() -> None:
    rng = np.random.default_rng(1)
    log_returns = rng.normal(0.0005, 0.01, size=(60, 2))
    with pytest.raises(ValueError):
        benchmark_monte_carlo_scaling(
            log_returns,
            np.array([0.5, 0.5]),
            MonteCarloConfig(num_simulations=500, horizon_days=20),
            worker_counts=[0],
        )


def test_local_json_store_concurrent_writes_and_safe_filenames(tmp_path: Path) -> None:
    assert _safe_filename("BRK/B") != _safe_filename("BRK_B")

    def writer(worker_idx: int) -> None:
        # Instancias separadas sobre el mismo directorio deben compartir lock sin WinError 32
        store = LocalJSONStore(tmp_path)
        for j in range(5):
            store.add_simulation(
                {
                    "name": f"sim-{worker_idx}-{j}",
                    "algorithm_type": "monte_carlo",
                    "parameters": {},
                }
            )

    with ThreadPoolExecutor(max_workers=8) as ex:
        list(ex.map(writer, range(8)))

    final_store = LocalJSONStore(tmp_path)
    sims = final_store.list_simulations(limit=100)
    assert len(sims) == 40
