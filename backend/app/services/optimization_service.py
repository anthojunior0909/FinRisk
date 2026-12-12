"""Servicio de optimización de carteras (Backtracking y Las Vegas) con persistencia MySQL."""

from dataclasses import asdict

import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from app.engine.backtracking import BacktrackingConfig, run_backtracking_optimization
from app.engine.las_vegas import LasVegasConfig, run_las_vegas_optimization
from app.models.simulation import SimulationResult, SimulationRun
from app.schemas.optimization import (
    BacktrackingRequest,
    BacktrackingResponse,
    CompareOptimizationRequest,
    CompareOptimizationResponse,
    ComparisonSummary,
    ConvergencePointResponse,
    LasVegasRequest,
    LasVegasResponse,
    PortfolioPointResponse,
)
from app.services.asset_service import AssetService
from app.services.market_data import MarketDataProvider, default_market_data_provider
from app.services.simulation_service import (
    MIN_COMMON_TRADING_DAYS,
    InsufficientHistoricalDataError,
)


class OptimizationService:
    """Coordina estimación anualizada (μ, Σ), ejecución de algoritmos y persistencia MySQL."""

    def __init__(self, provider: MarketDataProvider = default_market_data_provider) -> None:
        self.asset_service = AssetService(provider=provider)

    def _compute_annual_stats(
        self,
        db: Session,
        tickers: list[str],
        period: str,
    ) -> tuple[np.ndarray, np.ndarray, int]:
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

        log_returns = np.log(price_df / price_df.shift(1)).dropna(how="any").to_numpy(np.float64)
        mean_annual = np.mean(log_returns, axis=0) * 252.0
        cov_annual = np.cov(log_returns, rowvar=False, ddof=1) * 252.0
        if cov_annual.ndim == 0:
            cov_annual = np.array([[float(cov_annual)]], dtype=np.float64)
        return mean_annual, cov_annual, int(len(price_df))

    def run_backtracking(
        self,
        db: Session,
        request: BacktrackingRequest,
    ) -> BacktrackingResponse:
        mean_annual, cov_annual, common_days = self._compute_annual_stats(
            db, request.tickers, request.period
        )
        config = BacktrackingConfig(
            step_size=request.step_size,
            min_weight_per_asset=request.min_weight_per_asset,
            max_weight_per_asset=request.max_weight_per_asset,
            risk_free_rate=request.risk_free_rate,
            objective=request.objective,
            max_volatility=request.max_volatility,
            min_return=request.min_return,
        )
        output = run_backtracking_optimization(
            mean_annual=mean_annual,
            cov_annual=cov_annual,
            tickers=request.tickers,
            config=config,
        )

        run_name = request.name or f"Backtracking ({', '.join(request.tickers)})"
        sim_run = SimulationRun(
            name=run_name[:150],
            algorithm_type="backtracking",
            parameters_json={
                "tickers": request.tickers,
                "period": request.period,
                "step_size": request.step_size,
                "min_weight_per_asset": request.min_weight_per_asset,
                "max_weight_per_asset": request.max_weight_per_asset,
                "objective": request.objective,
                "historical_days_used": common_days,
            },
            execution_time_ms=output.execution_time_ms,
            num_workers=1,
            status="COMPLETED",
        )
        sim_result = SimulationResult(
            expected_return=output.best_portfolio.expected_return,
            volatility=output.best_portfolio.volatility,
            sharpe_ratio=output.best_portfolio.sharpe_ratio,
            weights_json=output.best_portfolio.weights,
            metrics_json={
                "nodes_visited": output.nodes_visited,
                "valid_portfolios_evaluated": output.valid_portfolios_evaluated,
                "pruned_branches": output.pruned_branches,
                "search_exhausted": output.search_exhausted,
            },
        )
        sim_run.results.append(sim_result)
        db.add(sim_run)
        db.commit()
        db.refresh(sim_run)

        return BacktrackingResponse(
            simulation_id=sim_run.id,
            name=sim_run.name,
            tickers=request.tickers,
            historical_days_used=common_days,
            execution_time_ms=output.execution_time_ms,
            nodes_visited=output.nodes_visited,
            valid_portfolios_evaluated=output.valid_portfolios_evaluated,
            pruned_branches=output.pruned_branches,
            search_exhausted=output.search_exhausted,
            best_portfolio=PortfolioPointResponse(**asdict(output.best_portfolio)),
            frontier_sample=[PortfolioPointResponse(**asdict(p)) for p in output.frontier_sample],
            created_at=sim_run.created_at,
        )

    def run_las_vegas(
        self,
        db: Session,
        request: LasVegasRequest,
    ) -> LasVegasResponse:
        mean_annual, cov_annual, common_days = self._compute_annual_stats(
            db, request.tickers, request.period
        )
        config = LasVegasConfig(
            target_sharpe=request.target_sharpe,
            max_iterations=request.max_iterations,
            min_weight_per_asset=request.min_weight_per_asset,
            max_weight_per_asset=request.max_weight_per_asset,
            risk_free_rate=request.risk_free_rate,
            max_volatility=request.max_volatility,
            min_return=request.min_return,
            seed=request.seed,
        )
        output = run_las_vegas_optimization(
            mean_annual=mean_annual,
            cov_annual=cov_annual,
            tickers=request.tickers,
            config=config,
        )

        run_name = request.name or f"Las Vegas ({', '.join(request.tickers)})"
        sim_run = SimulationRun(
            name=run_name[:150],
            algorithm_type="las_vegas",
            parameters_json={
                "tickers": request.tickers,
                "period": request.period,
                "target_sharpe": request.target_sharpe,
                "max_iterations": request.max_iterations,
                "seed": request.seed,
                "historical_days_used": common_days,
            },
            execution_time_ms=output.execution_time_ms,
            num_workers=1,
            status="COMPLETED" if output.success else "MAX_ITERATIONS_REACHED",
        )
        sim_result = SimulationResult(
            expected_return=output.best_portfolio.expected_return,
            volatility=output.best_portfolio.volatility,
            sharpe_ratio=output.best_portfolio.sharpe_ratio,
            weights_json=output.best_portfolio.weights,
            metrics_json={
                "success": output.success,
                "iterations_used": output.iterations_used,
            },
        )
        sim_run.results.append(sim_result)
        db.add(sim_run)
        db.commit()
        db.refresh(sim_run)

        return LasVegasResponse(
            simulation_id=sim_run.id,
            name=sim_run.name,
            tickers=request.tickers,
            historical_days_used=common_days,
            success=output.success,
            target_sharpe=request.target_sharpe,
            iterations_used=output.iterations_used,
            execution_time_ms=output.execution_time_ms,
            best_portfolio=PortfolioPointResponse(**asdict(output.best_portfolio)),
            convergence_history=[
                ConvergencePointResponse(**asdict(c)) for c in output.convergence_history
            ],
            frontier_sample=[PortfolioPointResponse(**asdict(p)) for p in output.frontier_sample],
            created_at=sim_run.created_at,
        )

    def compare(
        self,
        db: Session,
        request: CompareOptimizationRequest,
    ) -> CompareOptimizationResponse:
        bt_res = self.run_backtracking(
            db,
            BacktrackingRequest(
                tickers=request.tickers,
                period=request.period,
                step_size=request.step_size,
                min_weight_per_asset=request.min_weight_per_asset,
                max_weight_per_asset=request.max_weight_per_asset,
                risk_free_rate=request.risk_free_rate,
                objective=request.objective,
                max_volatility=request.max_volatility,
                min_return=request.min_return,
            ),
        )

        # Si el usuario no definió target_sharpe, fijamos el 95% del óptimo discreto
        bt_sharpe = bt_res.best_portfolio.sharpe_ratio
        if request.target_sharpe is not None:
            effective_target = request.target_sharpe
        else:
            effective_target = round(bt_sharpe * 0.95 if bt_sharpe > 0 else bt_sharpe - 0.05, 4)

        lv_res = self.run_las_vegas(
            db,
            LasVegasRequest(
                tickers=request.tickers,
                period=request.period,
                target_sharpe=effective_target,
                max_iterations=request.max_iterations,
                min_weight_per_asset=request.min_weight_per_asset,
                max_weight_per_asset=request.max_weight_per_asset,
                risk_free_rate=request.risk_free_rate,
                max_volatility=request.max_volatility,
                min_return=request.min_return,
                seed=request.seed,
            ),
        )

        bt_time = max(bt_res.execution_time_ms, 0.01)
        lv_time = max(lv_res.execution_time_ms, 0.01)
        if lv_time <= bt_time:
            faster = "las_vegas"
            ratio = round(bt_time / lv_time, 2)
        else:
            faster = "backtracking"
            ratio = round(lv_time / bt_time, 2)

        sharpe_gap = round(
            bt_res.best_portfolio.sharpe_ratio - lv_res.best_portfolio.sharpe_ratio, 4
        )

        return CompareOptimizationResponse(
            backtracking=bt_res,
            las_vegas=lv_res,
            summary=ComparisonSummary(
                faster_algorithm=faster,
                speed_ratio=ratio,
                sharpe_gap=sharpe_gap,
                effective_target_sharpe=effective_target,
            ),
        )
