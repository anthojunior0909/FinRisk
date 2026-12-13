"""Servicio de optimización de carteras (Backtracking y Las Vegas) con persistencia local."""

from dataclasses import asdict
from datetime import datetime

import numpy as np

from app.core.config import settings
from app.engine.backtracking import BacktrackingConfig, run_backtracking_optimization
from app.engine.las_vegas import LasVegasConfig, run_las_vegas_optimization
from app.engine.shrinkage import apply_markowitz_shrinkage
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
from app.services.market_data import MarketDataProvider, default_market_data_provider
from app.services.simulation_service import SimulationService
from app.storage.local_store import LocalJSONStore


class OptimizationService:
    """Coordina estimación anualizada (μ, Σ), ejecución de algoritmos y persistencia local."""

    def __init__(
        self,
        provider: MarketDataProvider = default_market_data_provider,
        store: LocalJSONStore | None = None,
    ) -> None:
        self.store = store or LocalJSONStore(settings.data_path)
        self.simulation_service = SimulationService(provider=provider, store=self.store)

    def _compute_annual_stats(
        self,
        tickers: list[str],
        period: str,
        use_shrinkage: bool = False,
        return_shrinkage: float = 0.35,
        cov_shrinkage: float = 0.20,
    ) -> tuple[np.ndarray, np.ndarray, int]:
        log_returns, common_days = self.simulation_service._load_aligned_log_returns(
            tickers=tickers, period=period
        )
        mean_annual = np.mean(log_returns, axis=0) * 252.0
        cov_annual = np.cov(log_returns, rowvar=False, ddof=1) * 252.0
        if cov_annual.ndim == 0:
            cov_annual = np.array([[float(cov_annual)]], dtype=np.float64)
        if use_shrinkage:
            mean_annual, cov_annual = apply_markowitz_shrinkage(
                mean_annual,
                cov_annual,
                return_shrinkage=return_shrinkage,
                cov_shrinkage=cov_shrinkage,
            )
        return mean_annual, cov_annual, common_days

    def run_backtracking(self, request: BacktrackingRequest) -> BacktrackingResponse:
        mean_annual, cov_annual, common_days = self._compute_annual_stats(
            request.tickers,
            request.period,
            use_shrinkage=request.use_shrinkage,
            return_shrinkage=request.return_shrinkage,
            cov_shrinkage=request.cov_shrinkage,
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
        saved = self.store.add_simulation(
            {
                "name": run_name[:150],
                "algorithm_type": "backtracking",
                "parameters": {
                    "tickers": request.tickers,
                    "period": request.period,
                    "step_size": request.step_size,
                    "min_weight_per_asset": request.min_weight_per_asset,
                    "max_weight_per_asset": request.max_weight_per_asset,
                    "objective": request.objective,
                    "historical_days_used": common_days,
                },
                "execution_time_ms": output.execution_time_ms,
                "num_workers": 1,
                "status": "COMPLETED",
                "expected_return": output.best_portfolio.expected_return,
                "volatility": output.best_portfolio.volatility,
                "sharpe_ratio": output.best_portfolio.sharpe_ratio,
                "weights": output.best_portfolio.weights,
                "metrics": {
                    "nodes_visited": output.nodes_visited,
                    "valid_portfolios_evaluated": output.valid_portfolios_evaluated,
                    "pruned_branches": output.pruned_branches,
                    "search_exhausted": output.search_exhausted,
                },
            }
        )

        return BacktrackingResponse(
            simulation_id=int(saved["id"]),
            name=saved["name"],
            tickers=request.tickers,
            historical_days_used=common_days,
            execution_time_ms=output.execution_time_ms,
            nodes_visited=output.nodes_visited,
            valid_portfolios_evaluated=output.valid_portfolios_evaluated,
            pruned_branches=output.pruned_branches,
            search_exhausted=output.search_exhausted,
            best_portfolio=PortfolioPointResponse(**asdict(output.best_portfolio)),
            frontier_sample=[PortfolioPointResponse(**asdict(p)) for p in output.frontier_sample],
            created_at=datetime.fromisoformat(saved["created_at"]),
        )

    def run_las_vegas(self, request: LasVegasRequest) -> LasVegasResponse:
        mean_annual, cov_annual, common_days = self._compute_annual_stats(
            request.tickers,
            request.period,
            use_shrinkage=request.use_shrinkage,
            return_shrinkage=request.return_shrinkage,
            cov_shrinkage=request.cov_shrinkage,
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
        saved = self.store.add_simulation(
            {
                "name": run_name[:150],
                "algorithm_type": "las_vegas",
                "parameters": {
                    "tickers": request.tickers,
                    "period": request.period,
                    "target_sharpe": request.target_sharpe,
                    "max_iterations": request.max_iterations,
                    "seed": request.seed,
                    "historical_days_used": common_days,
                },
                "execution_time_ms": output.execution_time_ms,
                "num_workers": 1,
                "status": "COMPLETED" if output.success else "MAX_ITERATIONS_REACHED",
                "expected_return": output.best_portfolio.expected_return,
                "volatility": output.best_portfolio.volatility,
                "sharpe_ratio": output.best_portfolio.sharpe_ratio,
                "weights": output.best_portfolio.weights,
                "metrics": {
                    "success": output.success,
                    "iterations_used": output.iterations_used,
                },
            }
        )

        return LasVegasResponse(
            simulation_id=int(saved["id"]),
            name=saved["name"],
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
            created_at=datetime.fromisoformat(saved["created_at"]),
        )

    def compare(self, request: CompareOptimizationRequest) -> CompareOptimizationResponse:
        bt_res = self.run_backtracking(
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
                use_shrinkage=request.use_shrinkage,
                return_shrinkage=request.return_shrinkage,
                cov_shrinkage=request.cov_shrinkage,
            )
        )

        bt_sharpe = bt_res.best_portfolio.sharpe_ratio
        if request.target_sharpe is not None:
            effective_target = request.target_sharpe
        else:
            raw_target = bt_sharpe * 0.95 if bt_sharpe > 0 else bt_sharpe - 0.05
            effective_target = round(max(-5.0, min(10.0, raw_target)), 4)

        lv_res = self.run_las_vegas(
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
                use_shrinkage=request.use_shrinkage,
                return_shrinkage=request.return_shrinkage,
                cov_shrinkage=request.cov_shrinkage,
                seed=request.seed,
            )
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
