"""Pruebas unitarias e integración para Backtesting Kupiec, Shrinkage y Fricciones Reales."""

from collections.abc import Generator
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.api.v1.simulations import get_simulation_service
from app.engine.backtesting import run_var_backtest
from app.engine.monte_carlo import MonteCarloConfig, run_monte_carlo_simulation
from app.engine.shrinkage import apply_markowitz_shrinkage
from app.main import app
from app.services.simulation_service import SimulationService
from app.storage.local_store import LocalJSONStore
from tests.test_monte_carlo import DeterministicMultiAssetProvider


@pytest.fixture
def realism_client(tmp_path: Path) -> Generator[TestClient, None, None]:
    service = SimulationService(
        provider=DeterministicMultiAssetProvider(),
        store=LocalJSONStore(tmp_path),
    )
    app.dependency_overrides[get_simulation_service] = lambda: service
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def test_kupiec_backtest_passes_on_normal_and_rejects_extreme_shocks() -> None:
    rng = np.random.default_rng(42)
    n_days = 400
    base_date = date(2024, 1, 1)
    dates = [(base_date + timedelta(days=i)).isoformat() for i in range(n_days)]
    normal_rets = rng.normal(0.0004, 0.012, size=n_days)

    res_ok = run_var_backtest(
        portfolio_returns=normal_rets,
        dates=dates,
        model="normal",
        estimation_window=60,
        confidence_level=0.95,
    )
    assert res_ok.total_observations == n_days - 60
    assert res_ok.kupiec_passed is True
    assert res_ok.basel_zone == "green"

    # Inyectamos choques extremos dispersos en la zona OOS -> Kupiec rechaza y Basilea = rojo
    shocked = normal_rets.copy()
    shocked[70::7] = -0.06
    res_bad = run_var_backtest(
        portfolio_returns=shocked,
        dates=dates,
        model="normal",
        estimation_window=60,
        confidence_level=0.95,
    )
    assert res_bad.kupiec_passed is False
    assert res_bad.basel_zone == "red"
    assert res_bad.kupiec_p_value < 0.05


def test_markowitz_shrinkage_compresses_extremes_and_preserves_psd() -> None:
    mu = np.array([0.45, 0.10, 0.02], dtype=np.float64)
    cov = np.array(
        [
            [0.09, 0.04, 0.02],
            [0.04, 0.04, 0.015],
            [0.02, 0.015, 0.02],
        ],
        dtype=np.float64,
    )

    s_mu, s_cov = apply_markowitz_shrinkage(mu, cov, return_shrinkage=0.40, cov_shrinkage=0.30)
    assert np.std(s_mu) < np.std(mu)
    assert np.mean(s_mu) == pytest.approx(np.mean(mu), rel=1e-9)
    assert np.allclose(s_cov, s_cov.T)
    assert np.all(np.linalg.eigvalsh(s_cov) > 0)
    assert abs(s_cov[0, 1]) < abs(cov[0, 1])


def test_monte_carlo_real_frictions_reduce_net_wealth() -> None:
    rng = np.random.default_rng(7)
    log_returns = rng.normal(loc=[0.0008, 0.0006], scale=[0.015, 0.012], size=(250, 2))
    weights = np.array([0.5, 0.5])

    out_gross = run_monte_carlo_simulation(
        log_returns,
        weights,
        MonteCarloConfig(num_simulations=3_000, horizon_days=252, initial_capital=10_000, seed=42),
    )
    out_net = run_monte_carlo_simulation(
        log_returns,
        weights,
        MonteCarloConfig(
            num_simulations=3_000,
            horizon_days=252,
            initial_capital=10_000,
            seed=42,
            commission_bps=25.0,
            rebalance_frequency="monthly",
            capital_gains_tax_rate=0.15,
        ),
    )

    assert out_gross.friction_summary is None
    assert out_net.friction_summary is not None
    assert out_net.friction_summary.avg_commission_cost > 0
    assert out_net.friction_summary.avg_tax_cost > 0
    assert out_net.friction_summary.net_median_final < out_net.friction_summary.gross_median_final
    assert out_net.friction_summary.total_friction_drag_pct > 0


def test_backtest_var_rest_endpoint(realism_client: TestClient) -> None:
    res = realism_client.post(
        "/api/v1/simulations/backtest-var",
        json={
            "weights": {"AAPL": 0.5, "MSFT": 0.5},
            "period": "1y",
            "model": "student_t",
            "estimation_window": 60,
            "confidence_level": 0.95,
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["total_observations"] > 100
    assert 0.0 <= data["kupiec_p_value"] <= 1.0
    assert data["basel_zone"] in ("green", "yellow", "red")
    assert len(data["points"]) == data["total_observations"]
