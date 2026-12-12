"""Servicio de orquestación y persistencia de simulaciones en MySQL."""

from dataclasses import asdict

import numpy as np
import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.engine.monte_carlo import MonteCarloConfig, run_monte_carlo_simulation
from app.models.simulation import SimulationResult, SimulationRun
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

MIN_COMMON_TRADING_DAYS = 30


class InsufficientHistoricalDataError(Exception):
    """Se lanza cuando los activos no comparten suficientes sesiones históricas comunes."""


class SimulationService:
    """Coordina carga de retornos históricos, ejecución del motor y persistencia MySQL."""

    def __init__(self, provider: MarketDataProvider = default_market_data_provider) -> None:
        self.asset_service = AssetService(provider=provider)

    def _load_aligned_log_returns(
        self,
        db: Session,
        tickers: list[str],
        period: str,
    ) -> tuple[np.ndarray, int]:
        series_map: dict[str, pd.Series] = {}
        for ticker in tickers:
            history = self.asset_service.get_asset_history(
                db=db,
                ticker=ticker,
                period=period,  # type: ignore[arg-type]
                force_refresh=False,
            )
            dates = [p.price_date for p in history.prices]
            closes = [p.adj_close for p in history.prices]
            series_map[ticker] = pd.Series(closes, index=pd.Index(dates, name="price_date"))

        price_df = pd.DataFrame(series_map).dropna(how="any").sort_index()
        if len(price_df) < MIN_COMMON_TRADING_DAYS:
            raise InsufficientHistoricalDataError(
                f"Los activos {', '.join(tickers)} solo comparten {len(price_df)} sesiones "
                f"históricas comunes (mínimo requerido: {MIN_COMMON_TRADING_DAYS})."
            )

        log_returns_df = np.log(price_df / price_df.shift(1)).dropna(how="any")
        return log_returns_df.to_numpy(dtype=np.float64), int(len(price_df))

    def run_monte_carlo(self, db: Session, request: MonteCarloRequest) -> MonteCarloResponse:
        tickers = list(request.weights.keys())
        weights_vec = np.array([request.weights[t] for t in tickers], dtype=np.float64)

        log_returns, common_days = self._load_aligned_log_returns(
            db=db, tickers=tickers, period=request.period
        )

        config = MonteCarloConfig(
            num_simulations=request.num_simulations,
            horizon_days=request.horizon_days,
            initial_capital=request.initial_capital,
            risk_free_rate=request.risk_free_rate,
            seed=request.seed,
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

        sim_run = SimulationRun(
            name=run_name[:150],
            algorithm_type="monte_carlo",
            parameters_json=params_payload,
            execution_time_ms=output.execution_time_ms,
            num_workers=1,
            status="COMPLETED",
        )
        sim_result = SimulationResult(
            expected_return=output.risk.expected_return,
            volatility=output.risk.volatility,
            var_95=output.risk.var_95,
            cvar_95=output.risk.cvar_95,
            sharpe_ratio=output.risk.sharpe_ratio,
            weights_json=request.weights,
            metrics_json=metrics_payload,
        )
        sim_run.results.append(sim_result)

        db.add(sim_run)
        db.commit()
        db.refresh(sim_run)

        return self._build_monte_carlo_response(sim_run, sim_result)

    def list_simulations(
        self,
        db: Session,
        algorithm_type: str | None = None,
        limit: int = 30,
    ) -> list[SimulationRunSummary]:
        stmt = (
            select(SimulationRun)
            .options(joinedload(SimulationRun.results))
            .order_by(SimulationRun.created_at.desc(), SimulationRun.id.desc())
            .limit(limit)
        )
        if algorithm_type:
            stmt = stmt.where(SimulationRun.algorithm_type == algorithm_type)

        runs = db.execute(stmt).unique().scalars().all()
        summaries: list[SimulationRunSummary] = []
        for run in runs:
            res = run.results[0] if run.results else None
            summaries.append(
                SimulationRunSummary(
                    id=run.id,
                    name=run.name,
                    algorithm_type=run.algorithm_type,
                    execution_time_ms=run.execution_time_ms,
                    num_workers=run.num_workers,
                    status=run.status,
                    parameters=run.parameters_json or {},
                    weights=res.weights_json if res else None,
                    expected_return=res.expected_return if res else None,
                    volatility=res.volatility if res else None,
                    var_95=res.var_95 if res else None,
                    cvar_95=res.cvar_95 if res else None,
                    sharpe_ratio=res.sharpe_ratio if res else None,
                    created_at=run.created_at,
                )
            )
        return summaries

    def get_simulation(self, db: Session, simulation_id: int) -> MonteCarloResponse | None:
        stmt = (
            select(SimulationRun)
            .options(joinedload(SimulationRun.results))
            .where(SimulationRun.id == simulation_id)
        )
        run = db.execute(stmt).unique().scalar_one_or_none()
        if run is None or not run.results:
            return None
        return self._build_monte_carlo_response(run, run.results[0])

    def delete_simulation(self, db: Session, simulation_id: int) -> bool:
        run = db.execute(
            select(SimulationRun).where(SimulationRun.id == simulation_id)
        ).scalar_one_or_none()
        if run is None:
            return False
        db.delete(run)
        db.commit()
        return True

    @staticmethod
    def _build_monte_carlo_response(
        run: SimulationRun,
        result: SimulationResult,
    ) -> MonteCarloResponse:
        params = run.parameters_json or {}
        metrics = result.metrics_json or {}
        return MonteCarloResponse(
            simulation_id=run.id,
            name=run.name,
            algorithm_type=run.algorithm_type,
            execution_time_ms=float(run.execution_time_ms or 0.0),
            num_workers=run.num_workers,
            weights=result.weights_json or {},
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
            created_at=run.created_at,
        )
