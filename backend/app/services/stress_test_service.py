"""Servicio de Stress Testing y batería de crisis financieras con persistencia local."""

import time
from dataclasses import asdict
from datetime import datetime

import numpy as np

from app.core.config import settings
from app.engine.monte_carlo import MonteCarloConfig
from app.engine.stress_testing import PRESET_SCENARIOS, StressScenario, run_stress_test
from app.schemas.simulation import PercentilePointResponse, RiskMetricsResponse
from app.schemas.stress_test import (
    StressBatteryItem,
    StressBatteryRequest,
    StressBatteryResponse,
    StressImpactResponse,
    StressScenarioPresetResponse,
    StressTestRequest,
    StressTestResponse,
)
from app.services.market_data import MarketDataProvider, default_market_data_provider
from app.services.simulation_service import SimulationService
from app.storage.local_store import LocalJSONStore


class StressTestService:
    """Ejecuta pruebas de estrés individuales o en batería y guarda resultados localmente."""

    def __init__(
        self,
        provider: MarketDataProvider = default_market_data_provider,
        store: LocalJSONStore | None = None,
    ) -> None:
        self.store = store or LocalJSONStore(settings.data_path)
        self.simulation_service = SimulationService(provider=provider, store=self.store)

    def list_presets(self) -> list[StressScenarioPresetResponse]:
        return [
            StressScenarioPresetResponse(
                key=s.key,
                name=s.name,
                description=s.description,
                initial_drawdown=s.initial_drawdown,
                return_shock=s.return_shock,
                volatility_multiplier=s.volatility_multiplier,
                correlation_shift=s.correlation_shift,
            )
            for s in PRESET_SCENARIOS.values()
        ]

    def _resolve_scenario(self, request: StressTestRequest) -> StressScenario:
        if request.preset_key and request.preset_key != "custom":
            preset = PRESET_SCENARIOS.get(request.preset_key)
            if preset is None:
                raise ValueError(f"Escenario predefinido '{request.preset_key}' no reconocido.")
            if request.asset_shocks:
                cleaned_shocks = {
                    k.strip().upper(): float(v) for k, v in request.asset_shocks.items()
                }
                return StressScenario(
                    key=preset.key,
                    name=preset.name,
                    description=preset.description,
                    initial_drawdown=preset.initial_drawdown,
                    return_shock=preset.return_shock,
                    volatility_multiplier=preset.volatility_multiplier,
                    correlation_shift=preset.correlation_shift,
                    asset_shocks=cleaned_shocks,
                )
            return preset

        cleaned_shocks = (
            {k.strip().upper(): float(v) for k, v in request.asset_shocks.items()}
            if request.asset_shocks
            else None
        )
        return StressScenario(
            key="custom",
            name=request.custom_name or "Escenario Hipotético Personalizado",
            description=request.custom_description
            or "Escenario definido por el usuario con choques personalizados.",
            initial_drawdown=request.initial_drawdown,
            return_shock=request.return_shock,
            volatility_multiplier=request.volatility_multiplier,
            correlation_shift=request.correlation_shift,
            asset_shocks=cleaned_shocks,
        )

    def run_single_stress_test(self, request: StressTestRequest) -> StressTestResponse:
        scenario = self._resolve_scenario(request)
        tickers = list(request.weights.keys())
        weights_vec = np.array([request.weights[t] for t in tickers], dtype=np.float64)

        log_returns, common_days = self.simulation_service._load_aligned_log_returns(
            tickers=tickers, period=request.period
        )
        config = MonteCarloConfig(
            num_simulations=request.num_simulations,
            horizon_days=request.horizon_days,
            initial_capital=request.initial_capital,
            risk_free_rate=request.risk_free_rate,
            seed=request.seed,
        )

        output = run_stress_test(
            log_returns=log_returns,
            weights=weights_vec,
            tickers=tickers,
            scenario=scenario,
            config=config,
        )

        saved = self.store.add_simulation(
            {
                "name": f"Stress Test: {scenario.name}"[:150],
                "algorithm_type": "stress_test",
                "parameters": {
                    "scenario_key": scenario.key,
                    "initial_drawdown": scenario.initial_drawdown,
                    "return_shock": scenario.return_shock,
                    "volatility_multiplier": scenario.volatility_multiplier,
                    "correlation_shift": scenario.correlation_shift,
                    "initial_capital": request.initial_capital,
                    "num_simulations": request.num_simulations,
                    "horizon_days": request.horizon_days,
                    "historical_days_used": common_days,
                },
                "execution_time_ms": output.execution_time_ms,
                "num_workers": 1,
                "status": "COMPLETED",
                "expected_return": output.stressed_risk.expected_return,
                "volatility": output.stressed_risk.volatility,
                "var_95": output.stressed_risk.var_95,
                "cvar_95": output.stressed_risk.cvar_95,
                "sharpe_ratio": output.stressed_risk.sharpe_ratio,
                "weights": request.weights,
                "metrics": {
                    "baseline_risk": asdict(output.baseline_risk),
                    "stressed_risk": asdict(output.stressed_risk),
                    "impact": asdict(output.impact),
                },
            }
        )

        return StressTestResponse(
            simulation_id=int(saved["id"]),
            scenario=StressScenarioPresetResponse(
                key=scenario.key,
                name=scenario.name,
                description=scenario.description,
                initial_drawdown=scenario.initial_drawdown,
                return_shock=scenario.return_shock,
                volatility_multiplier=scenario.volatility_multiplier,
                correlation_shift=scenario.correlation_shift,
            ),
            weights=request.weights,
            initial_capital=request.initial_capital,
            num_simulations=request.num_simulations,
            horizon_days=request.horizon_days,
            historical_days_used=common_days,
            baseline_risk=RiskMetricsResponse(**asdict(output.baseline_risk)),
            stressed_risk=RiskMetricsResponse(**asdict(output.stressed_risk)),
            impact=StressImpactResponse(**asdict(output.impact)),
            baseline_percentiles=[
                PercentilePointResponse(**asdict(p)) for p in output.baseline_percentiles
            ],
            stressed_percentiles=[
                PercentilePointResponse(**asdict(p)) for p in output.stressed_percentiles
            ],
            execution_time_ms=output.execution_time_ms,
            created_at=datetime.fromisoformat(saved["created_at"]),
        )

    def run_all_presets(self, request: StressBatteryRequest) -> StressBatteryResponse:
        t0 = time.perf_counter()
        tickers = list(request.weights.keys())
        weights_vec = np.array([request.weights[t] for t in tickers], dtype=np.float64)

        log_returns, _ = self.simulation_service._load_aligned_log_returns(
            tickers=tickers, period=request.period
        )
        shared_seed = (
            int(request.seed)
            if request.seed is not None
            else int(np.random.SeedSequence().entropy % (2**31 - 1))
        )
        config = MonteCarloConfig(
            num_simulations=request.num_simulations,
            horizon_days=request.horizon_days,
            initial_capital=request.initial_capital,
            risk_free_rate=request.risk_free_rate,
            seed=shared_seed,
        )

        items: list[StressBatteryItem] = []
        baseline_risk_resp: RiskMetricsResponse | None = None
        precomputed_baseline = None

        for scenario in PRESET_SCENARIOS.values():
            out = run_stress_test(
                log_returns=log_returns,
                weights=weights_vec,
                tickers=tickers,
                scenario=scenario,
                config=config,
                precomputed_baseline=precomputed_baseline,
            )
            if precomputed_baseline is None:
                precomputed_baseline = (out.baseline_risk, out.baseline_percentiles)
                baseline_risk_resp = RiskMetricsResponse(**asdict(out.baseline_risk))
            items.append(
                StressBatteryItem(
                    preset_key=scenario.key,
                    scenario_name=scenario.name,
                    median_final_value=out.stressed_risk.median_final_value,
                    median_delta_pct=out.impact.median_delta_pct,
                    var_95=out.stressed_risk.var_95,
                    cvar_95=out.stressed_risk.cvar_95,
                    loss_probability=out.stressed_risk.loss_probability,
                    stressed_volatility=out.stressed_risk.volatility,
                )
            )

        items.sort(key=lambda x: x.cvar_95, reverse=True)
        total_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        assert baseline_risk_resp is not None
        return StressBatteryResponse(
            weights=request.weights,
            initial_capital=request.initial_capital,
            baseline_risk=baseline_risk_resp,
            scenarios=items,
            most_severe_scenario=items[0].scenario_name,
            total_execution_time_ms=total_ms,
        )
