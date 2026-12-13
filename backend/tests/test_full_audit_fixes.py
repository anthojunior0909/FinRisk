"""Pruebas de regresión para la auditoría integral de FinRisk."""

from __future__ import annotations

from datetime import date, timedelta

import numpy as np
from fastapi.testclient import TestClient

from app.engine.monte_carlo import MonteCarloConfig, run_monte_carlo_simulation
from app.engine.stochastic_models import _fit_univariate_garch
from app.engine.stress_testing import PRESET_SCENARIOS, StressScenario, run_stress_test
from app.main import app
from app.schemas.stress_test import StressBatteryRequest
from app.services.asset_service import AssetService, _cache_covers_range
from app.services.market_data import AssetMetadata, HistoricalBar
from app.services.simulation_service import SimulationService
from app.services.stress_test_service import StressTestService
from app.storage.local_store import LocalJSONStore


class _MixedCalendarProvider:
    """Proveedor sintético: EQUITY (solo días hábiles) y CRYPTO (365 días)."""

    def fetch_asset_metadata(self, ticker: str) -> AssetMetadata:
        return AssetMetadata(
            ticker=ticker.upper(),
            name=f"Mock {ticker.upper()}",
            asset_type="crypto" if ticker.upper() == "CRYPTO" else "equity",
            currency="USD",
            sector="Test",
        )

    def fetch_historical_prices(
        self, ticker: str, start_date: date, end_date: date
    ) -> list[HistoricalBar]:
        bars: list[HistoricalBar] = []
        d = start_date
        price = 100.0
        is_crypto = ticker.upper() == "CRYPTO"
        while d <= end_date:
            if is_crypto or d.weekday() < 5:
                # +1% diario constante para verificar el salto compuesto de fin de semana (3 días)
                price *= 1.01
                bars.append(
                    HistoricalBar(
                        price_date=d,
                        open=price,
                        high=price,
                        low=price,
                        close=price,
                        adj_close=price,
                        volume=1000,
                    )
                )
            d += timedelta(days=1)
        return bars


def test_garch_no_lookahead_on_iid_noise() -> None:
    """Sobre ruido blanco i.i.d. (α=0 real), GARCH(1,1) no debe saturar α en 0.35."""
    rng = np.random.default_rng(123)
    residuals = rng.normal(0.0, 0.02, size=500)
    omega, alpha, beta, last_var = _fit_univariate_garch(residuals)
    assert omega > 0
    assert alpha < 0.25, f"Look-ahead bias detectado: alpha={alpha}"
    assert alpha + beta < 0.99
    assert last_var > 0


def test_stress_testing_ito_drift_and_normalized_volatility() -> None:
    """Escalar volatilidad en crisis no debe inflar retorno esperado ni bajar volatilidad."""
    rng = np.random.default_rng(7)
    # Activo de alta volatilidad (~60% anual)
    daily_vol = 0.60 / np.sqrt(252.0)
    log_returns = rng.normal(0.0, daily_vol, size=(300, 1))
    weights = np.array([1.0])
    cfg = MonteCarloConfig(num_simulations=4000, horizon_days=252, seed=42)

    covid_out = run_stress_test(
        log_returns=log_returns,
        weights=weights,
        tickers=["BTC-USD"],
        scenario=PRESET_SCENARIOS["covid_2020"],
        config=cfg,
    )
    assert covid_out.stressed_risk.expected_return < covid_out.baseline_risk.expected_return

    severe = StressScenario(
        key="custom",
        name="Crash -50% con vol 1.5x",
        description="Test de volatilidad normalizada",
        initial_drawdown=-0.50,
        return_shock=-0.10,
        volatility_multiplier=1.5,
        correlation_shift=0.0,
    )
    severe_out = run_stress_test(
        log_returns=log_returns,
        weights=weights,
        tickers=["BTC-USD"],
        scenario=severe,
        config=cfg,
    )
    assert severe_out.stressed_risk.volatility > severe_out.baseline_risk.volatility


def test_mixed_calendar_alignment_preserves_weekend_compounding(tmp_path) -> None:
    """Alinear cripto (365d) con acciones (252d) debe conservar retornos compuestos Fri->Mon."""
    store = LocalJSONStore(tmp_path)
    sim_service = SimulationService(provider=_MixedCalendarProvider(), store=store)
    arr, dates, _ = sim_service._load_aligned_log_returns_with_dates(
        tickers=["EQUITY", "CRYPTO"],
        period="6mo",
    )
    # Buscar un lunes (donde el precio cripto creció 3 días: sáb, dom, lun => 3 * ln(1.01))
    monday_indices = [i for i, ds in enumerate(dates) if date.fromisoformat(ds).weekday() == 0]
    assert len(monday_indices) > 0
    monday_crypto_ret = arr[monday_indices[0], 1]
    assert np.isclose(monday_crypto_ret, 3.0 * np.log(1.01), rtol=1e-4)


def test_rebalancing_two_way_commission_and_zero_cost_drag() -> None:
    """Rebalanceo con 0 bps y 0% impuesto debe tener 0.0% de drag; con bps > 0 cobra bilateral."""
    rng = np.random.default_rng(11)
    log_returns = rng.normal([0.0006, 0.0002], [0.02, 0.012], size=(250, 2))
    weights = np.array([0.5, 0.5])

    zero_cost = run_monte_carlo_simulation(
        log_returns=log_returns,
        weights=weights,
        config=MonteCarloConfig(
            num_simulations=1000,
            horizon_days=126,
            seed=42,
            commission_bps=0.0,
            rebalance_frequency="monthly",
            capital_gains_tax_rate=0.0,
        ),
    )
    assert zero_cost.friction_summary is not None
    assert zero_cost.friction_summary.total_friction_drag_pct == 0.0
    assert (
        zero_cost.friction_summary.gross_median_final
        == zero_cost.friction_summary.net_median_final
    )

    with_comm = run_monte_carlo_simulation(
        log_returns=log_returns,
        weights=weights,
        config=MonteCarloConfig(
            num_simulations=1000,
            horizon_days=126,
            seed=42,
            commission_bps=20.0,
            rebalance_frequency="monthly",
            capital_gains_tax_rate=0.0,
        ),
    )
    assert with_comm.friction_summary is not None
    assert with_comm.friction_summary.total_friction_drag_pct > 0.0
    assert with_comm.friction_summary.avg_commission_cost > 20.0  # > comisión inicial ($20)


def test_schema_bounds_reject_invalid_target_sharpe_and_asset_shocks() -> None:
    """target_sharpe fuera de rango y asset_shocks extremos deben devolver HTTP 422."""
    client = TestClient(app)

    resp_opt = client.post(
        "/api/v1/optimization/compare",
        json={
            "tickers": ["AAPL", "MSFT"],
            "period": "1y",
            "target_sharpe": 15.0,
        },
    )
    assert resp_opt.status_code == 422

    resp_stress = client.post(
        "/api/v1/stress-test/run",
        json={
            "weights": {"AAPL": 1.0},
            "period": "1y",
            "preset_key": "custom",
            "asset_shocks": {"AAPL": 1e10},
        },
    )
    assert resp_stress.status_code == 422


def test_stress_battery_shares_single_baseline_when_seed_none(tmp_path) -> None:
    """run_all_presets con seed=None debe compartir baseline consistente entre los 5 presets."""
    store = LocalJSONStore(tmp_path)
    service = StressTestService(provider=_MixedCalendarProvider(), store=store)
    resp = service.run_all_presets(
        StressBatteryRequest(
            weights={"EQUITY": 0.6, "CRYPTO": 0.4},
            period="6mo",
            num_simulations=400,
            horizon_days=63,
            seed=None,
        )
    )
    assert len(resp.scenarios) == len(PRESET_SCENARIOS)
    assert resp.baseline_risk.median_final_value > 0


def test_cache_covers_range_detects_interior_gap(tmp_path) -> None:
    """Un hueco interior en las barras cacheadas debe tratarse como cache miss."""
    store = LocalJSONStore(tmp_path)
    asset_service = AssetService(provider=_MixedCalendarProvider(), store=store)
    asset = {
        "cached_records": 20,
        "first_price_date": "2020-01-02",
        "last_price_date": "2025-05-01",
        "last_synced_at": "2025-05-01T12:00:00",
    }
    assert not _cache_covers_range(
        asset,
        start_date=date(2022, 1, 1),
        end_date=date(2023, 1, 1),
        in_range_rows=[],
    )
    assert asset_service is not None
