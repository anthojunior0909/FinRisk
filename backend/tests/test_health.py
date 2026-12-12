from fastapi.testclient import TestClient

from app.engine import (
    BacktrackingConfig,
    BenchmarkResult,
    LasVegasConfig,
    MonteCarloConfig,
    RiskSummary,
    StressScenario,
)


def test_root_endpoint(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["service"] == "FinRisk API"
    assert data["health"] == "/api/v1/health"


def test_health_endpoint_structure(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] in ("ok", "degraded")
    assert data["database"] in ("connected", "disconnected")
    assert data["service"] == "FinRisk API"


def test_engine_contracts_importable() -> None:
    assert MonteCarloConfig().num_simulations == 10_000
    assert BacktrackingConfig().step_size == 0.05
    assert LasVegasConfig().max_iterations == 50_000
    sample_risk = RiskSummary(
        expected_return=0.1,
        annualized_return=0.1,
        volatility=0.2,
        var_95=0.05,
        cvar_95=0.07,
        var_99=0.09,
        cvar_99=0.11,
        var_95_amount=500.0,
        cvar_95_amount=700.0,
        sharpe_ratio=0.5,
        loss_probability=0.3,
        p5_final_value=9500.0,
        median_final_value=11000.0,
        p95_final_value=14000.0,
    )
    assert sample_risk.sharpe_ratio == 0.5
    assert StressScenario("Crisis 2008", "Caída sistémica", -0.35).return_shock == -0.35
    assert BenchmarkResult("monte_carlo", 4, 120.5, 3.2).num_workers == 4
