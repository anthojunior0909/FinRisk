from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.engine.backtracking import OptimizationObjective
from app.schemas.asset import HistoryPeriod


def _validate_tickers(raw: list[str]) -> list[str]:
    seen: set[str] = set()
    cleaned: list[str] = []
    for t in raw:
        sym = t.strip().upper()
        if sym and sym not in seen:
            seen.add(sym)
            cleaned.append(sym)
    if len(cleaned) < 2:
        raise ValueError("Debes proporcionar al menos 2 tickers distintos para optimizar.")
    return cleaned


class PortfolioPointResponse(BaseModel):
    expected_return: float
    volatility: float
    sharpe_ratio: float
    weights: dict[str, float]


class ConvergencePointResponse(BaseModel):
    iteration: int
    best_sharpe: float


class BacktrackingRequest(BaseModel):
    name: str | None = Field(default=None, max_length=150)
    tickers: list[str] = Field(..., min_length=2, examples=[["AAPL", "MSFT", "SPY"]])
    period: HistoryPeriod = Field(default="1y")
    step_size: float = Field(default=0.05, gt=0.0, le=0.5)
    min_weight_per_asset: float = Field(default=0.0, ge=0.0, le=1.0)
    max_weight_per_asset: float = Field(default=0.60, gt=0.0, le=1.0)
    risk_free_rate: float = Field(default=0.04, ge=-0.1, le=0.5)
    objective: OptimizationObjective = Field(default="max_sharpe")
    max_volatility: float | None = Field(default=None, gt=0.0)
    min_return: float | None = Field(default=None)
    use_shrinkage: bool = Field(default=False)
    return_shrinkage: float = Field(default=0.35, ge=0.0, le=1.0)
    cov_shrinkage: float = Field(default=0.20, ge=0.0, le=1.0)

    @field_validator("tickers")
    @classmethod
    def normalize_tickers(cls, value: list[str]) -> list[str]:
        return _validate_tickers(value)


class BacktrackingResponse(BaseModel):
    simulation_id: int
    name: str
    algorithm_type: str = "backtracking"
    tickers: list[str]
    historical_days_used: int
    execution_time_ms: float
    nodes_visited: int
    valid_portfolios_evaluated: int
    pruned_branches: int
    search_exhausted: bool
    best_portfolio: PortfolioPointResponse
    frontier_sample: list[PortfolioPointResponse]
    created_at: datetime


class LasVegasRequest(BaseModel):
    name: str | None = Field(default=None, max_length=150)
    tickers: list[str] = Field(..., min_length=2, examples=[["AAPL", "MSFT", "SPY"]])
    period: HistoryPeriod = Field(default="1y")
    target_sharpe: float = Field(default=0.8, ge=-5.0, le=10.0)
    max_iterations: int = Field(default=25_000, ge=100, le=200_000)
    min_weight_per_asset: float = Field(default=0.0, ge=0.0, le=1.0)
    max_weight_per_asset: float = Field(default=0.60, gt=0.0, le=1.0)
    risk_free_rate: float = Field(default=0.04, ge=-0.1, le=0.5)
    max_volatility: float | None = Field(default=None, gt=0.0)
    min_return: float | None = Field(default=None)
    use_shrinkage: bool = Field(default=False)
    return_shrinkage: float = Field(default=0.35, ge=0.0, le=1.0)
    cov_shrinkage: float = Field(default=0.20, ge=0.0, le=1.0)
    seed: int | None = Field(default=None, ge=0, le=2_147_483_647)

    @field_validator("tickers")
    @classmethod
    def normalize_tickers(cls, value: list[str]) -> list[str]:
        return _validate_tickers(value)


class LasVegasResponse(BaseModel):
    simulation_id: int
    name: str
    algorithm_type: str = "las_vegas"
    tickers: list[str]
    historical_days_used: int
    success: bool
    target_sharpe: float
    iterations_used: int
    execution_time_ms: float
    best_portfolio: PortfolioPointResponse
    convergence_history: list[ConvergencePointResponse]
    frontier_sample: list[PortfolioPointResponse]
    created_at: datetime


class CompareOptimizationRequest(BaseModel):
    tickers: list[str] = Field(..., min_length=2, examples=[["AAPL", "MSFT", "SPY"]])
    period: HistoryPeriod = Field(default="1y")
    step_size: float = Field(default=0.05, gt=0.0, le=0.5)
    min_weight_per_asset: float = Field(default=0.0, ge=0.0, le=1.0)
    max_weight_per_asset: float = Field(default=0.60, gt=0.0, le=1.0)
    risk_free_rate: float = Field(default=0.04, ge=-0.1, le=0.5)
    objective: OptimizationObjective = Field(default="max_sharpe")
    max_volatility: float | None = Field(default=None, gt=0.0)
    min_return: float | None = Field(default=None)
    use_shrinkage: bool = Field(default=False)
    return_shrinkage: float = Field(default=0.35, ge=0.0, le=1.0)
    cov_shrinkage: float = Field(default=0.20, ge=0.0, le=1.0)
    target_sharpe: float | None = Field(
        default=None,
        ge=-5.0,
        le=10.0,
        description="Si se omite, se usa el 95% del Sharpe óptimo hallado por Backtracking.",
    )
    max_iterations: int = Field(default=25_000, ge=100, le=200_000)
    seed: int | None = Field(default=None, ge=0, le=2_147_483_647)

    @field_validator("tickers")
    @classmethod
    def normalize_tickers(cls, value: list[str]) -> list[str]:
        return _validate_tickers(value)


class ComparisonSummary(BaseModel):
    faster_algorithm: str
    speed_ratio: float
    sharpe_gap: float
    effective_target_sharpe: float


class CompareOptimizationResponse(BaseModel):
    backtracking: BacktrackingResponse
    las_vegas: LasVegasResponse
    summary: ComparisonSummary
