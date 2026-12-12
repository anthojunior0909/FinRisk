from collections.abc import Generator
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.api.v1.simulations import get_simulation_service
from app.engine.monte_carlo import MonteCarloConfig, run_monte_carlo_simulation
from app.main import app
from app.services.market_data import AssetMetadata, HistoricalBar, MarketDataProvider
from app.services.simulation_service import SimulationService
from app.storage.local_store import LocalJSONStore


class DeterministicMultiAssetProvider(MarketDataProvider):
    """Proveedor determinista con retornos sintéticos distintos por ticker."""

    def fetch_asset_metadata(self, ticker: str) -> AssetMetadata:
        sym = ticker.upper()
        return AssetMetadata(
            ticker=sym,
            name=f"{sym} Inc.",
            asset_type="EQUITY",
            currency="USD",
            sector="Technology",
        )

    def fetch_historical_prices(
        self,
        ticker: str,
        start_date: date,
        end_date: date,
    ) -> list[HistoricalBar]:
        sym = ticker.upper()
        rng = np.random.default_rng(abs(hash(sym)) % (2**31))
        bars: list[HistoricalBar] = []
        current = start_date
        price = 100.0
        while current <= end_date:
            if current.weekday() < 5:
                daily_ret = float(rng.normal(0.0005, 0.015))
                price = max(1.0, price * float(np.exp(daily_ret)))
                bars.append(
                    HistoricalBar(
                        price_date=current,
                        open=price * 0.995,
                        high=price * 1.01,
                        low=price * 0.99,
                        close=price,
                        adj_close=price,
                        volume=500_000,
                    )
                )
            current += timedelta(days=1)
        return bars


@pytest.fixture
def sim_client(tmp_path: Path) -> Generator[TestClient, None, None]:
    service = SimulationService(
        provider=DeterministicMultiAssetProvider(),
        store=LocalJSONStore(tmp_path),
    )
    app.dependency_overrides[get_simulation_service] = lambda: service
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def test_monte_carlo_reproducibility_and_risk_invariants() -> None:
    rng = np.random.default_rng(123)
    log_returns = rng.normal(loc=[0.0006, 0.0004], scale=[0.018, 0.014], size=(250, 2))
    weights = np.array([0.6, 0.4])

    cfg = MonteCarloConfig(num_simulations=4_000, horizon_days=252, initial_capital=10_000, seed=42)
    out1 = run_monte_carlo_simulation(log_returns, weights, cfg)
    out2 = run_monte_carlo_simulation(log_returns, weights, cfg)

    assert out1.risk == out2.risk
    assert out1.risk.cvar_95 >= out1.risk.var_95
    assert out1.risk.cvar_99 >= out1.risk.var_99
    assert out1.risk.var_99 >= out1.risk.var_95
    assert out1.risk.p5_final_value <= out1.risk.median_final_value <= out1.risk.p95_final_value
    assert 0.0 <= out1.risk.loss_probability <= 1.0
    assert len(out1.percentile_paths) <= cfg.max_timeline_points
    assert len(out1.histogram) == 36


def test_monte_carlo_capital_scaling_invariance() -> None:
    rng = np.random.default_rng(7)
    log_returns = rng.normal(loc=[0.0005, 0.0003], scale=[0.015, 0.012], size=(200, 2))
    weights = np.array([0.5, 0.5])

    out_10k = run_monte_carlo_simulation(
        log_returns,
        weights,
        MonteCarloConfig(num_simulations=2_000, horizon_days=126, initial_capital=10_000, seed=99),
    )
    out_20k = run_monte_carlo_simulation(
        log_returns,
        weights,
        MonteCarloConfig(num_simulations=2_000, horizon_days=126, initial_capital=20_000, seed=99),
    )

    assert out_10k.risk.expected_return == pytest.approx(out_20k.risk.expected_return, rel=1e-6)
    assert out_10k.risk.var_95 == pytest.approx(out_20k.risk.var_95, rel=1e-6)
    assert out_10k.risk.sharpe_ratio == pytest.approx(out_20k.risk.sharpe_ratio, rel=1e-6)
    assert out_20k.risk.median_final_value == pytest.approx(
        out_10k.risk.median_final_value * 2.0, rel=1e-3
    )


def test_monte_carlo_api_persistence_and_validation(sim_client: TestClient) -> None:
    bad_res = sim_client.post(
        "/api/v1/simulations/monte-carlo",
        json={"weights": {"AAPL": 0.4, "MSFT": 0.4}, "num_simulations": 500},
    )
    assert bad_res.status_code == 422

    res = sim_client.post(
        "/api/v1/simulations/monte-carlo",
        json={
            "name": "Cartera Tech 50/50",
            "weights": {"AAPL": 0.5, "MSFT": 0.5},
            "period": "1y",
            "initial_capital": 15000,
            "num_simulations": 2000,
            "horizon_days": 126,
            "seed": 42,
        },
    )
    assert res.status_code == 201
    data = res.json()
    sim_id = data["simulation_id"]
    assert data["name"] == "Cartera Tech 50/50"
    assert data["risk"]["cvar_95"] >= data["risk"]["var_95"]
    assert len(data["percentile_paths"]) > 10
    assert len(data["histogram"]) == 36

    list_res = sim_client.get("/api/v1/simulations")
    assert list_res.status_code == 200
    assert len(list_res.json()) == 1
    assert list_res.json()[0]["id"] == sim_id

    get_res = sim_client.get(f"/api/v1/simulations/{sim_id}")
    assert get_res.status_code == 200
    assert get_res.json()["simulation_id"] == sim_id

    del_res = sim_client.delete(f"/api/v1/simulations/{sim_id}")
    assert del_res.status_code == 204
    assert sim_client.get(f"/api/v1/simulations/{sim_id}").status_code == 404
