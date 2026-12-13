from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

from app.engine.backtesting import BacktestModelType
from app.engine.monte_carlo import RebalanceFrequency
from app.engine.stochastic_models import SimulationModelType
from app.schemas.asset import HistoryPeriod


class MonteCarloRequest(BaseModel):
    name: str | None = Field(default=None, max_length=150)
    weights: dict[str, float] = Field(
        ...,
        min_length=1,
        description="Mapa de ticker -> peso decimal (deben sumar 1.0).",
        examples=[{"AAPL": 0.5, "MSFT": 0.5}],
    )
    period: HistoryPeriod = Field(default="1y")
    initial_capital: float = Field(default=10_000.0, gt=0)
    num_simulations: int = Field(default=10_000, ge=100, le=100_000)
    horizon_days: int = Field(default=252, ge=5, le=1260)
    risk_free_rate: float = Field(default=0.04, ge=-0.1, le=0.5)
    seed: int | None = Field(default=None, ge=0, le=2_147_483_647)
    use_antithetic: bool = Field(default=True)
    model_type: SimulationModelType = Field(default="gbm")
    student_t_df: float | None = Field(default=None, ge=3.0, le=50.0)
    commission_bps: float = Field(default=0.0, ge=0.0, le=500.0)
    rebalance_frequency: RebalanceFrequency = Field(default="none")
    capital_gains_tax_rate: float = Field(default=0.0, ge=0.0, le=0.60)

    @field_validator("weights")
    @classmethod
    def validate_weights(cls, raw: dict[str, float]) -> dict[str, float]:
        if not raw:
            raise ValueError("Debes proporcionar al menos un activo en weights.")
        normalized: dict[str, float] = {}
        for ticker, weight in raw.items():
            sym = ticker.strip().upper()
            if not sym:
                raise ValueError("Los tickers no pueden estar vacíos.")
            if weight < 0 or weight > 1:
                raise ValueError(f"El peso de '{sym}' debe estar entre 0 y 1.")
            normalized[sym] = normalized.get(sym, 0.0) + float(weight)

        total = sum(normalized.values())
        if not (0.99 <= total <= 1.01):
            raise ValueError(
                f"Los pesos deben sumar 1.0 (100%). Suma recibida: {total:.4f}."
            )
        return {k: round(v / total, 6) for k, v in normalized.items() if v > 0}


class RiskMetricsResponse(BaseModel):
    expected_return: float
    annualized_return: float
    volatility: float
    var_95: float
    cvar_95: float
    var_99: float
    cvar_99: float
    var_95_amount: float
    cvar_95_amount: float
    sharpe_ratio: float
    loss_probability: float
    p5_final_value: float
    median_final_value: float
    p95_final_value: float
    mcse_expected_return: float = 0.0
    ci_95_return_low: float = 0.0
    ci_95_return_high: float = 0.0


class PercentilePointResponse(BaseModel):
    day: int
    p5: float
    p25: float
    p50: float
    p75: float
    p95: float


class HistogramBinResponse(BaseModel):
    bin_start: float
    bin_end: float
    midpoint: float
    count: int
    is_var_tail: bool


class FrictionSummaryResponse(BaseModel):
    gross_median_final: float
    net_median_final: float
    avg_commission_cost: float
    avg_tax_cost: float
    total_friction_drag_pct: float
    commission_bps: float
    rebalance_frequency: RebalanceFrequency
    capital_gains_tax_rate: float


class MonteCarloResponse(BaseModel):
    simulation_id: int
    name: str
    algorithm_type: str
    model_type: SimulationModelType = "gbm"
    model_diagnostics: dict[str, Any] = Field(default_factory=dict)
    friction_summary: FrictionSummaryResponse | None = None
    execution_time_ms: float
    num_workers: int
    weights: dict[str, float]
    initial_capital: float
    num_simulations: int
    horizon_days: int
    period: str
    historical_days_used: int
    risk: RiskMetricsResponse
    percentile_paths: list[PercentilePointResponse]
    sample_paths: list[list[float]]
    histogram: list[HistogramBinResponse]
    created_at: datetime


class SimulationRunSummary(BaseModel):
    id: int
    name: str
    algorithm_type: str
    execution_time_ms: float | None
    num_workers: int
    status: str
    parameters: dict[str, Any]
    weights: dict[str, float] | None
    expected_return: float | None
    volatility: float | None
    var_95: float | None
    cvar_95: float | None
    sharpe_ratio: float | None
    created_at: datetime


class CompareModelsRequest(BaseModel):
    weights: dict[str, float] = Field(..., min_length=1)
    period: HistoryPeriod = Field(default="1y")
    initial_capital: float = Field(default=10_000.0, gt=0)
    num_simulations: int = Field(default=5_000, ge=200, le=50_000)
    horizon_days: int = Field(default=252, ge=10, le=1260)
    risk_free_rate: float = Field(default=0.04, ge=-0.1, le=0.5)
    seed: int | None = Field(default=42, ge=0, le=2_147_483_647)
    use_antithetic: bool = Field(default=True)
    student_t_df: float | None = Field(default=None, ge=3.0, le=50.0)

    @field_validator("weights")
    @classmethod
    def check_weights(cls, raw: dict[str, float]) -> dict[str, float]:
        return MonteCarloRequest.validate_weights(raw)


class ModelComparisonEntry(BaseModel):
    model_type: SimulationModelType
    label: str
    execution_time_ms: float
    risk: RiskMetricsResponse
    model_diagnostics: dict[str, Any] = Field(default_factory=dict)


class CompareModelsResponse(BaseModel):
    weights: dict[str, float]
    initial_capital: float
    num_simulations: int
    horizon_days: int
    historical_days_used: int
    models: list[ModelComparisonEntry]


class BacktestRequest(BaseModel):
    weights: dict[str, float] = Field(..., min_length=1)
    period: HistoryPeriod = Field(default="2y")
    model: BacktestModelType = Field(default="normal")
    estimation_window: int = Field(default=60, ge=20, le=252)
    confidence_level: float = Field(default=0.95, ge=0.80, le=0.995)

    @field_validator("weights")
    @classmethod
    def check_weights(cls, raw: dict[str, float]) -> dict[str, float]:
        return MonteCarloRequest.validate_weights(raw)


class BacktestPointResponse(BaseModel):
    date: str
    actual_return: float
    predicted_var: float
    is_violation: bool


class BacktestResponse(BaseModel):
    weights: dict[str, float]
    model: BacktestModelType
    confidence_level: float
    estimation_window: int
    total_observations: int
    violations_count: int
    expected_violations: float
    violation_rate: float
    expected_rate: float
    kupiec_lr_stat: float
    kupiec_p_value: float
    kupiec_passed: bool
    basel_zone: Literal["green", "yellow", "red"]
    points: list[BacktestPointResponse]
