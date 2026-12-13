"""Motor algorítmico de FinRisk.

Desacoplado de FastAPI y del almacenamiento para permitir pruebas unitarias
aisladas y benchmarks reproducibles entre versiones secuenciales y paralelas.
"""

from app.engine.backtesting import (
    BacktestModelType,
    BacktestOutput,
    BacktestPoint,
    run_var_backtest,
)
from app.engine.backtracking import (
    BacktrackingConfig,
    BacktrackingOutput,
    OptimizationObjective,
    PortfolioPoint,
    run_backtracking_optimization,
)
from app.engine.las_vegas import (
    ConvergencePoint,
    LasVegasConfig,
    LasVegasOutput,
    run_las_vegas_optimization,
)
from app.engine.monte_carlo import (
    FrictionSummary,
    MonteCarloConfig,
    MonteCarloOutput,
    PercentilePoint,
    RebalanceFrequency,
    run_monte_carlo_simulation,
)
from app.engine.parallelism import (
    BenchmarkResult,
    ExecutionBackend,
    ParallelMonteCarloOutput,
    benchmark_monte_carlo_scaling,
    get_recommended_worker_counts,
    run_parallel_monte_carlo,
)
from app.engine.risk_metrics import HistogramBin, RiskSummary, build_histogram, compute_risk_metrics
from app.engine.shrinkage import apply_markowitz_shrinkage
from app.engine.stochastic_models import (
    SimulationModelType,
    calibrate_garch_11,
    calibrate_markov_regimes,
    estimate_student_t_df,
)
from app.engine.stress_testing import (
    PRESET_SCENARIOS,
    StressImpact,
    StressScenario,
    StressTestOutput,
    apply_stress_to_moments,
    run_stress_test,
)

__all__ = [
    "MonteCarloConfig",
    "MonteCarloOutput",
    "FrictionSummary",
    "RebalanceFrequency",
    "PercentilePoint",
    "run_monte_carlo_simulation",
    "BacktestModelType",
    "BacktestPoint",
    "BacktestOutput",
    "run_var_backtest",
    "apply_markowitz_shrinkage",
    "SimulationModelType",
    "estimate_student_t_df",
    "calibrate_markov_regimes",
    "calibrate_garch_11",
    "RiskSummary",
    "HistogramBin",
    "compute_risk_metrics",
    "build_histogram",
    "OptimizationObjective",
    "PortfolioPoint",
    "BacktrackingConfig",
    "BacktrackingOutput",
    "run_backtracking_optimization",
    "LasVegasConfig",
    "LasVegasOutput",
    "ConvergencePoint",
    "run_las_vegas_optimization",
    "PRESET_SCENARIOS",
    "StressScenario",
    "StressImpact",
    "StressTestOutput",
    "apply_stress_to_moments",
    "run_stress_test",
    "BenchmarkResult",
    "ExecutionBackend",
    "ParallelMonteCarloOutput",
    "get_recommended_worker_counts",
    "run_parallel_monte_carlo",
    "benchmark_monte_carlo_scaling",
]
