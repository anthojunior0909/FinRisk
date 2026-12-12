from collections.abc import Generator

import numpy as np
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.v1.stress_test import get_stress_test_service
from app.db.base import Base
from app.db.session import get_db
from app.engine.monte_carlo import MonteCarloConfig
from app.engine.stress_testing import (
    PRESET_SCENARIOS,
    StressScenario,
    apply_stress_to_moments,
    run_stress_test,
)
from app.main import app
from app.services.stress_test_service import StressTestService
from tests.test_monte_carlo import DeterministicMultiAssetProvider


@pytest.fixture
def stress_client() -> Generator[TestClient, None, None]:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    service = StressTestService(provider=DeterministicMultiAssetProvider())

    def override_get_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    def override_get_stress_service() -> StressTestService:
        return service

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_stress_test_service] = override_get_stress_service
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=engine)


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
    assert new_corr == pytest.approx(0.5 * orig_corr + 0.5 * 1.0, rel=1e-6)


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
    run_data = run_res.json()
    assert run_data["scenario"]["key"] == "covid_2020"
    assert run_data["impact"]["median_delta_amount"] < 0
    assert run_data["impact"]["var_95_delta"] > 0

    custom_res = stress_client.post(
        "/api/v1/stress-test/run",
        json={
            "weights": {"AAPL": 0.5, "MSFT": 0.5},
            "preset_key": "custom",
            "custom_name": "Caída Tech -40%",
            "initial_drawdown": -0.40,
            "return_shock": -0.10,
            "volatility_multiplier": 2.2,
            "correlation_shift": 0.6,
            "num_simulations": 1000,
            "horizon_days": 126,
            "seed": 42,
        },
    )
    assert custom_res.status_code == 201
    assert custom_res.json()["scenario"]["name"] == "Caída Tech -40%"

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
    bat_data = bat_res.json()
    assert len(bat_data["scenarios"]) == 5
    assert bat_data["most_severe_scenario"] == bat_data["scenarios"][0]["scenario_name"]
