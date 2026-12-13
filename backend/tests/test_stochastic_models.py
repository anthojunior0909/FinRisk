"""Pruebas matemáticas y de integración para t-Student, Markov y GARCH(1,1)."""

from collections.abc import Generator
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.api.v1.simulations import get_simulation_service
from app.engine.monte_carlo import MonteCarloConfig, run_monte_carlo_simulation
from app.engine.stochastic_models import calibrate_garch_11, calibrate_markov_regimes
from app.main import app
from app.services.simulation_service import SimulationService
from app.storage.local_store import LocalJSONStore
from tests.test_monte_carlo import DeterministicMultiAssetProvider


@pytest.fixture
def models_client(tmp_path: Path) -> Generator[TestClient, None, None]:
    service = SimulationService(
        provider=DeterministicMultiAssetProvider(),
        store=LocalJSONStore(tmp_path),
    )
    app.dependency_overrides[get_simulation_service] = lambda: service
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def test_student_t_heavier_tail_than_gbm_and_reproducible() -> None:
    rng = np.random.default_rng(10)
    log_returns = rng.normal(loc=[0.0004, 0.0003], scale=[0.016, 0.014], size=(250, 2))
    weights = np.array([0.5, 0.5])

    out_gbm = run_monte_carlo_simulation(
        log_returns,
        weights,
        MonteCarloConfig(num_simulations=10_000, horizon_days=63, seed=42, model_type="gbm"),
    )
    out_t1 = run_monte_carlo_simulation(
        log_returns,
        weights,
        MonteCarloConfig(
            num_simulations=10_000,
            horizon_days=63,
            seed=42,
            model_type="student_t",
            student_t_df=4.0,
        ),
    )
    out_t2 = run_monte_carlo_simulation(
        log_returns,
        weights,
        MonteCarloConfig(
            num_simulations=10_000,
            horizon_days=63,
            seed=42,
            model_type="student_t",
            student_t_df=4.0,
        ),
    )

    assert out_t1.risk == out_t2.risk
    assert out_t1.model_diagnostics["df_used"] == 4.0
    # Colas pesadas (ν=4) producen un CVaR 99% mayor que el modelo normal GBM
    assert out_t1.risk.cvar_99 > out_gbm.risk.cvar_99


def test_markov_regime_stochastic_matrix_and_occupancy() -> None:
    rng = np.random.default_rng(21)
    # Serie con episodios de baja y alta volatilidad
    calm = rng.normal(0.0008, 0.008, size=(120, 2))
    crisis = rng.normal(-0.0025, 0.030, size=(60, 2))
    recov = rng.normal(0.0012, 0.015, size=(70, 2))
    log_returns = np.vstack([calm, crisis, recov])

    cal = calibrate_markov_regimes(log_returns)
    row_sums = np.sum(cal.transition_matrix, axis=1)
    assert np.allclose(row_sums, 1.0, atol=1e-9)
    assert np.all(cal.transition_matrix > 0.0)

    out1 = run_monte_carlo_simulation(
        log_returns,
        np.array([0.5, 0.5]),
        MonteCarloConfig(
            num_simulations=3_000, horizon_days=126, seed=42, model_type="markov_regime"
        ),
    )
    out2 = run_monte_carlo_simulation(
        log_returns,
        np.array([0.5, 0.5]),
        MonteCarloConfig(
            num_simulations=3_000, horizon_days=126, seed=42, model_type="markov_regime"
        ),
    )
    assert out1.risk == out2.risk
    occ = out1.model_diagnostics["regime_occupancy_pct"]
    assert sum(occ.values()) == pytest.approx(100.0, abs=0.2)
    assert out1.risk.cvar_95 >= out1.risk.var_95


def test_garch_11_stationarity_and_reproducibility() -> None:
    rng = np.random.default_rng(33)
    log_returns = rng.normal(loc=[0.0005, 0.0003], scale=[0.015, 0.018], size=(250, 2))
    cal = calibrate_garch_11(log_returns)

    assert np.all(cal.omega > 0)
    assert np.all(cal.alpha > 0)
    assert np.all(cal.beta > 0)
    assert np.all(cal.alpha + cal.beta < 1.0)

    out1 = run_monte_carlo_simulation(
        log_returns,
        np.array([0.6, 0.4]),
        MonteCarloConfig(num_simulations=3_000, horizon_days=126, seed=7, model_type="garch"),
        tickers=["AAPL", "MSFT"],
    )
    out2 = run_monte_carlo_simulation(
        log_returns,
        np.array([0.6, 0.4]),
        MonteCarloConfig(num_simulations=3_000, horizon_days=126, seed=7, model_type="garch"),
        tickers=["AAPL", "MSFT"],
    )
    assert out1.risk == out2.risk
    assert "AAPL" in out1.model_diagnostics["garch_params"]
    assert out1.risk.cvar_95 >= out1.risk.var_95


def test_compare_models_rest_endpoint(models_client: TestClient) -> None:
    res = models_client.post(
        "/api/v1/simulations/compare-models",
        json={
            "weights": {"AAPL": 0.5, "MSFT": 0.5},
            "period": "1y",
            "initial_capital": 10000,
            "num_simulations": 1500,
            "horizon_days": 126,
            "seed": 42,
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert len(data["models"]) == 4
    types = [m["model_type"] for m in data["models"]]
    assert types == ["gbm", "student_t", "markov_regime", "garch"]
    for m in data["models"]:
        assert m["risk"]["cvar_95"] >= m["risk"]["var_95"]
