"""Servicio de benchmarking de paralelismo y comparativa transversal de algoritmos."""

import os
import platform
from datetime import datetime

import numpy as np

from app.core.config import settings
from app.engine.backtracking import BacktrackingConfig, run_backtracking_optimization
from app.engine.las_vegas import LasVegasConfig, run_las_vegas_optimization
from app.engine.monte_carlo import MonteCarloConfig
from app.engine.parallelism import (
    benchmark_monte_carlo_scaling,
    get_recommended_worker_counts,
)
from app.schemas.benchmark import (
    AlgorithmComparisonItem,
    BenchmarkRequest,
    BenchmarkResponse,
    SystemInfoResponse,
    WorkerBenchmarkPoint,
)
from app.services.market_data import MarketDataProvider, default_market_data_provider
from app.services.simulation_service import SimulationService
from app.storage.local_store import LocalJSONStore


class BenchmarkService:
    """Evalúa escalabilidad paralela (Speedup/Eficiencia) y compara algoritmos."""

    def __init__(
        self,
        provider: MarketDataProvider = default_market_data_provider,
        store: LocalJSONStore | None = None,
    ) -> None:
        self.store = store or LocalJSONStore(settings.data_path)
        self.simulation_service = SimulationService(provider=provider, store=self.store)

    def get_system_info(self) -> SystemInfoResponse:
        cores = os.cpu_count() or 1
        return SystemInfoResponse(
            cpu_count=cores,
            recommended_workers=get_recommended_worker_counts(cores),
            python_version=platform.python_version(),
            numpy_version=np.__version__,
        )

    def run_benchmark(self, request: BenchmarkRequest) -> BenchmarkResponse:
        tickers = request.tickers
        n_assets = len(tickers)
        equal_weights = np.full(n_assets, 1.0 / n_assets, dtype=np.float64)

        log_returns, common_days = self.simulation_service._load_aligned_log_returns(
            tickers=tickers, period=request.period
        )

        mc_cfg = MonteCarloConfig(
            num_simulations=request.num_simulations,
            horizon_days=request.horizon_days,
            initial_capital=10_000.0,
            risk_free_rate=0.04,
            seed=request.seed,
        )
        mc_bench = benchmark_monte_carlo_scaling(
            log_returns=log_returns,
            weights=equal_weights,
            config=mc_cfg,
            worker_counts=request.worker_counts,
            backend=request.backend,
        )

        scaling_points = [
            WorkerBenchmarkPoint(
                num_workers=r.num_workers,
                execution_time_ms=r.execution_time_ms,
                speedup=r.speedup,
                ideal_speedup=float(r.num_workers),
                efficiency_pct=r.efficiency_pct,
                throughput_per_sec=r.throughput_per_sec,
            )
            for r in mc_bench.results
        ]

        mean_annual = np.mean(log_returns, axis=0) * 252.0
        cov_annual = np.cov(log_returns, rowvar=False, ddof=1) * 252.0
        if cov_annual.ndim == 0:
            cov_annual = np.array([[float(cov_annual)]], dtype=np.float64)

        max_w = max(0.60, round(1.0 / n_assets + 0.15, 2))
        bt_out = run_backtracking_optimization(
            mean_annual=mean_annual,
            cov_annual=cov_annual,
            tickers=tickers,
            config=BacktrackingConfig(
                step_size=request.step_size,
                min_weight_per_asset=0.0,
                max_weight_per_asset=min(1.0, max_w),
                risk_free_rate=0.04,
            ),
        )

        bt_sharpe = bt_out.best_portfolio.sharpe_ratio
        lv_target = round(bt_sharpe * 0.95 if bt_sharpe > 0 else bt_sharpe - 0.05, 4)
        lv_out = run_las_vegas_optimization(
            mean_annual=mean_annual,
            cov_annual=cov_annual,
            tickers=tickers,
            config=LasVegasConfig(
                target_sharpe=lv_target,
                max_iterations=request.max_iterations,
                min_weight_per_asset=0.0,
                max_weight_per_asset=min(1.0, max_w),
                risk_free_rate=0.04,
                seed=request.seed,
            ),
        )

        seq_mc = mc_bench.results[0]
        best_mc = min(mc_bench.results, key=lambda r: r.execution_time_ms)

        algo_comparison = [
            AlgorithmComparisonItem(
                algorithm="monte_carlo_seq",
                label="Monte Carlo (Secuencial 1w)",
                num_workers=1,
                execution_time_ms=seq_mc.execution_time_ms,
                operations_summary=(
                    f"{request.num_simulations:,} escenarios × {request.horizon_days}d"
                ),
                sharpe_or_metric=mc_bench.seq_risk.sharpe_ratio,
            ),
            AlgorithmComparisonItem(
                algorithm=f"monte_carlo_{request.backend}",
                label=f"Monte Carlo (Paralelo {best_mc.num_workers}w)",
                num_workers=best_mc.num_workers,
                execution_time_ms=best_mc.execution_time_ms,
                operations_summary=(
                    f"Speedup {best_mc.speedup:.2f}× · "
                    f"{best_mc.throughput_per_sec:,.0f} sims/s"
                ),
                sharpe_or_metric=mc_bench.best_risk.sharpe_ratio,
            ),
            AlgorithmComparisonItem(
                algorithm="backtracking",
                label="Backtracking con Poda",
                num_workers=1,
                execution_time_ms=bt_out.execution_time_ms,
                operations_summary=(
                    f"{bt_out.nodes_visited:,} nodos · {bt_out.pruned_branches:,} ramas podadas"
                ),
                sharpe_or_metric=bt_out.best_portfolio.sharpe_ratio,
            ),
            AlgorithmComparisonItem(
                algorithm="las_vegas",
                label="Algoritmo Las Vegas",
                num_workers=1,
                execution_time_ms=lv_out.execution_time_ms,
                operations_summary=(
                    f"{lv_out.iterations_used:,} iteraciones "
                    f"({'éxito' if lv_out.success else 'tope'})"
                ),
                sharpe_or_metric=lv_out.best_portfolio.sharpe_ratio,
            ),
        ]

        saved = self.store.add_simulation(
            {
                "name": f"Benchmark ({', '.join(tickers)}) [{request.backend}]"[:150],
                "algorithm_type": "benchmark",
                "parameters": {
                    "tickers": tickers,
                    "backend": request.backend,
                    "num_simulations": request.num_simulations,
                    "horizon_days": request.horizon_days,
                    "historical_days_used": common_days,
                },
                "execution_time_ms": best_mc.execution_time_ms,
                "num_workers": best_mc.num_workers,
                "status": "COMPLETED",
                "expected_return": mc_bench.risk.expected_return,
                "volatility": mc_bench.risk.volatility,
                "var_95": mc_bench.risk.var_95,
                "cvar_95": mc_bench.risk.cvar_95,
                "sharpe_ratio": mc_bench.risk.sharpe_ratio,
                "weights": {t: round(1.0 / n_assets, 4) for t in tickers},
                "metrics": {
                    "best_num_workers": mc_bench.best_num_workers,
                    "max_speedup": mc_bench.max_speedup,
                    "scaling_results": [p.model_dump() for p in scaling_points],
                    "algorithm_comparison": [a.model_dump() for a in algo_comparison],
                },
            }
        )

        return BenchmarkResponse(
            simulation_id=int(saved["id"]),
            tickers=tickers,
            backend=request.backend,
            cpu_count=os.cpu_count() or 1,
            num_simulations=request.num_simulations,
            horizon_days=request.horizon_days,
            scaling_results=scaling_points,
            algorithm_comparison=algo_comparison,
            best_num_workers=mc_bench.best_num_workers,
            max_speedup=mc_bench.max_speedup,
            created_at=datetime.fromisoformat(saved["created_at"]),
        )
