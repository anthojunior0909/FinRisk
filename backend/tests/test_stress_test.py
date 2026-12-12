from collections.abc import Generator
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.api.v1.stress_test import get_stress_test_service
from app.engine.monte_carlo import MonteCarloConfig
from app.engine.stress_testing import (
    PRESET_SCENARIOS,
    StressScenario,
    apply_stress_to_moments,
    run_stress_test,
)
from app.main import app
from app.services.stress_test_service import StressTestService
from app.storage.local_store import LocalJSONStore
from tests.test_monte_carlo import DeterministicMultiAssetProvider


@pytest.fixture
def stress_client(tmp_path: Path) -> Generator[TestClient, None, None]:
    service = StressTestService(
        provider=DeterministicMultiAssetProvider(),
        store=LocalJSONStore(tmp_path),
    )
    app.dependency_overrides[get_stress_test_service] = lambda: service
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def test_apply_stress_increases_volatility_and_correlation() -> None:
    mean_daily = np.array([0.0005, 0.0004], dtype=np.float64)
    cov_daily = np.array([[0.0004, 0.00008], [0.00008, 0.0004]], dtype=np.float64)
    scenario = StressScenario(
        name="Test Crisis",
        description="Test",
        return_shock=-0.20,
        volatility_multiplier=2.0,
        correlation_shift=0.50,
    )

    s_mean, s_cov = apply_stress_to_moments(mean_daily, cov_daily, scenario)
    assert np.all(s_mean < mean_daily)
    assert np.sqrt(s_cov[0, 0]) == pytest.approx(np.sqrt(cov_daily[0, 0]) * 2.0, rel=1e-6)

    orig_corr = cov_daily[0, 1] / np.sqrt(cov_daily[0, 0] * cov_daily[1, 1])
    new_corr = s_cov[0, 1] / np.sqrt(s_cov[0, 0] * s_cov[1, 1])
    assert new_corr > orig_corr


def test_crisis_2008_worsens_median_and_var() -> None:
    rng = np.random.default_rng(77)
    log_returns = rng.normal(loc=[0.0005, 0.0004], scale=[0.015, 0.012], size=(250, 2))
    weights = np.array([0.5, 0.5])
    cfg = MonteCarloConfig(num_simulations=2_000, horizon_days=252, initial_capital=10_000, seed=42)

    out = run_stress_test(
        log_returns=log_returns,
        weights=weights,
        tickers=["AAPL", "MSFT"],
        scenario=PRESET_SCENARIOS["crisis_2008"],
        config=cfg,
    )

    assert out.impact.median_delta_amount < 0
    assert out.impact.var_95_delta > 0
    assert out.impact.cvar_95_delta > 0
    assert out.impact.loss_probability_delta > 0
    assert out.stressed_risk.volatility > out.baseline_risk.volatility


def test_stress_test_rest_endpoints(stress_client: TestClient) -> None:
    presets_res = stress_client.get("/api/v1/stress-test/presets")
    assert presets_res.status_code == 200
    assert len(presets_res.json()) == 5

    run_res = stress_client.post(
        "/api/v1/stress-test/run",
        json={
            "weights": {"AAPL": 0.5, "MSFT": 0.5},
            "preset_key": "covid_2020",
            "num_simulations": 1000,
            "horizon_days": 126,
            "seed": 42,
        },
    )
    assert run_res.status_code == 201
    assert run_res.json()["impact"]["median_delta_amount"] < 0

    bat_res = stress_client.post(
        "/api/v1/stress-test/run-all-presets",
        json={
            "weights": {"AAPL": 0.5, "MSFT": 0.5},
            "num_simulations": 500,
            "horizon_days": 126,
            "seed": 42,
        },
    )
    assert bat_res.status_code == 200
    assert len(bat_res.json()["scenarios"]) == 5
