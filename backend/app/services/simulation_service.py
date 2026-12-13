"""Servicio de orquestación y persistencia de simulaciones en almacenamiento local JSON."""

from dataclasses import asdict
from datetime import datetime

import numpy as np
import pandas as pd

from app.core.config import settings
from app.engine.monte_carlo import MonteCarloConfig, run_monte_carlo_simulation
from app.schemas.simulation import (
    HistogramBinResponse,
    MonteCarloRequest,
    MonteCarloResponse,
    PercentilePointResponse,
    RiskMetricsResponse,
    SimulationRunSummary,
)
from app.services.asset_service import AssetService
from app.services.market_data import MarketDataProvider, default_market_data_provider
from app.storage.local_store import LocalJSONStore

MIN_COMMON_TRADING_DAYS = 30


class InsufficientHistoricalDataError(Exception):
    """Se lanza cuando los activos no comparten suficientes sesiones históricas comunes."""


class SimulationService:
    """Coordina carga de retornos históricos, ejecución del motor y persistencia local."""

    def __init__(
        self,
        provider: MarketDataProvider = default_market_data_provider,
        store: LocalJSONStore | None = None,
    ) -> None:
        self.store = store or LocalJSONStore(settings.data_path)
        self.asset_service = AssetService(provider=provider, store=self.store)

    def _load_aligned_log_returns(
        self,
        tickers: list[str],
        period: str,
    ) -> tuple[np.ndarray, int]:
        """Calcula log-retornos diarios por calendario propio antes de alinear por fecha común."""
        ret_map: dict[str, pd.Series] = {}
        for ticker in tickers:
            history = self.asset_service.get_asset_history(
                ticker=ticker,
                period=period,  # type: ignore[arg-type]
                force_refresh=False,
            )
            dates = [p.price_date for p in history.prices]
            closes = [p.adj_close for p in history.prices]
            s = pd.Series(closes, index=pd.Index(dates, name="price_date")).sort_index()
            s = s[s > 0]
            ret_map[ticker] = np.log(s / s.shift(1)).dropna()

        aligned_returns = pd.DataFrame(ret_map).dropna(how="any").sort_index()
        if len(aligned_returns) < MIN_COMMON_TRADING_DAYS - 1:
            raise InsufficientHistoricalDataError(
                f"Los activos {', '.join(tickers)} solo comparten {len(aligned_returns)} retornos "
                f"diarios comunes (mínimo requerido: {MIN_COMMON_TRADING_DAYS - 1})."
            )

        return aligned_returns.to_numpy(dtype=np.float64), int(len(aligned_returns) + 1)

    def run_monte_carlo(self, request: MonteCarloRequest) -> MonteCarloResponse:
        tickers = list(request.weights.keys())
        weights_vec = np.array([request.weights[t] for t in tickers], dtype=np.float64)

        log_returns, common_days = self._load_aligned_log_returns(
            tickers=tickers, period=request.period
        )

        config = MonteCarloConfig(
            num_simulations=request.num_simulations,
            horizon_days=request.horizon_days,
            initial_capital=request.initial_capital,
            risk_free_rate=request.risk_free_rate,
            seed=request.seed,
            use_antithetic=request.use_antithetic,
        )
        output = run_monte_carlo_simulation(
            log_returns=log_returns,
            weights=weights_vec,
            config=config,
        )

        run_name = request.name or f"Monte Carlo ({', '.join(tickers)})"
        params_payload = {
            "period": request.period,
            "initial_capital": request.initial_capital,
            "num_simulations": request.num_simulations,
            "horizon_days": request.horizon_days,
            "risk_free_rate": request.risk_free_rate,
            "seed": request.seed,
            "historical_days_used": common_days,
        }
        metrics_payload = {
            "risk": asdict(output.risk),
            "percentile_paths": [asdict(p) for p in output.percentile_paths],
            "sample_paths": output.sample_paths,
            "histogram": [asdict(b) for b in output.histogram],
        }

        saved = self.store.add_simulation(
            {
                "name": run_name[:150],
                "algorithm_type": "monte_carlo",
                "parameters": params_payload,
                "execution_time_ms": output.execution_time_ms,
                "num_workers": 1,
                "status": "COMPLETED",
                "expected_return": output.risk.expected_return,
                "volatility": output.risk.volatility,
                "var_95": output.risk.var_95,
                "cvar_95": output.risk.cvar_95,
                "sharpe_ratio": output.risk.sharpe_ratio,
                "weights": request.weights,
                "metrics": metrics_payload,
            }
        )
        return self._build_monte_carlo_response(saved)

    def list_simulations(
        self,
        algorithm_type: str | None = None,
        limit: int = 30,
    ) -> list[SimulationRunSummary]:
        runs = self.store.list_simulations(algorithm_type=algorithm_type, limit=limit)
        return [
            SimulationRunSummary(
                id=int(run["id"]),
                name=run["name"],
                algorithm_type=run["algorithm_type"],
                execution_time_ms=run.get("execution_time_ms"),
                num_workers=int(run.get("num_workers", 1)),
                status=run.get("status", "COMPLETED"),
                parameters=run.get("parameters") or {},
                weights=run.get("weights"),
                expected_return=run.get("expected_return"),
                volatility=run.get("volatility"),
                var_95=run.get("var_95"),
                cvar_95=run.get("cvar_95"),
                sharpe_ratio=run.get("sharpe_ratio"),
                created_at=datetime.fromisoformat(run["created_at"]),
            )
            for run in runs
        ]

    def get_simulation(self, simulation_id: int) -> MonteCarloResponse | None:
        run = self.store.get_simulation(simulation_id)
        if run is None or not run.get("metrics") or "risk" not in run["metrics"]:
            return None
        return self._build_monte_carlo_response(run)

    def delete_simulation(self, simulation_id: int) -> bool:
        return self.store.delete_simulation(simulation_id)

    @staticmethod
    def _build_monte_carlo_response(run: dict) -> MonteCarloResponse:
        params = run.get("parameters") or {}
        metrics = run.get("metrics") or {}
        return MonteCarloResponse(
            simulation_id=int(run["id"]),
            name=run["name"],
            algorithm_type=run["algorithm_type"],
            execution_time_ms=float(run.get("execution_time_ms") or 0.0),
            num_workers=int(run.get("num_workers", 1)),
            weights=run.get("weights") or {},
            initial_capital=float(params.get("initial_capital", 10_000.0)),
            num_simulations=int(params.get("num_simulations", 10_000)),
            horizon_days=int(params.get("horizon_days", 252)),
            period=str(params.get("period", "1y")),
            historical_days_used=int(params.get("historical_days_used", 0)),
            risk=RiskMetricsResponse(**metrics["risk"]),
            percentile_paths=[
                PercentilePointResponse(**p) for p in metrics.get("percentile_paths", [])
            ],
            sample_paths=metrics.get("sample_paths", []),
            histogram=[HistogramBinResponse(**b) for b in metrics.get("histogram", [])],
            created_at=datetime.fromisoformat(run["created_at"]),
        )
