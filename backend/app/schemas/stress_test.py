from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.schemas.asset import HistoryPeriod
from app.schemas.simulation import PercentilePointResponse, RiskMetricsResponse


def _validate_weights(raw: dict[str, float]) -> dict[str, float]:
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
        raise ValueError(f"Los pesos deben sumar 1.0 (100%). Suma recibida: {total:.4f}.")
    return {k: round(v / total, 6) for k, v in normalized.items() if v > 0}


class StressScenarioPresetResponse(BaseModel):
    key: str
    name: str
    description: str
    initial_drawdown: float
    return_shock: float
    volatility_multiplier: float
    correlation_shift: float


class StressTestRequest(BaseModel):
    weights: dict[str, float] = Field(..., min_length=1, examples=[{"AAPL": 0.5, "MSFT": 0.5}])
    period: HistoryPeriod = Field(default="1y")
    initial_capital: float = Field(default=10_000.0, gt=0)
    num_simulations: int = Field(default=5_000, ge=200, le=50_000)
    horizon_days: int = Field(default=252, ge=10, le=1260)
    risk_free_rate: float = Field(default=0.04, ge=-0.1, le=0.5)
    seed: int | None = Field(default=42, ge=0, le=2_147_483_647)

    # Si `preset_key` está presente y != "custom", se usan los parámetros de esa crisis histórica
    preset_key: str | None = Field(default="crisis_2008")
    custom_name: str | None = Field(default=None, max_length=120)
    custom_description: str | None = Field(default=None, max_length=250)
    initial_drawdown: float = Field(default=-0.25, ge=-0.9, le=0.5)
    return_shock: float = Field(default=-0.10, ge=-1.0, le=1.0)
    volatility_multiplier: float = Field(default=2.0, ge=0.5, le=5.0)
    correlation_shift: float = Field(default=0.50, ge=0.0, le=0.95)
    asset_shocks: dict[str, float] | None = Field(default=None)

    @field_validator("weights")
    @classmethod
    def check_weights(cls, value: dict[str, float]) -> dict[str, float]:
        return _validate_weights(value)

    @field_validator("asset_shocks")
    @classmethod
    def check_asset_shocks(cls, value: dict[str, float] | None) -> dict[str, float] | None:
        if value is None:
            return None
        cleaned: dict[str, float] = {}
        for ticker, shock in value.items():
            sym = ticker.strip().upper()
            if not sym:
                raise ValueError("Ticker vacío en asset_shocks.")
            val = float(shock)
            if not (val == val and abs(val) != float("inf")):
                raise ValueError(f"Shock inválido (NaN/Inf) para '{sym}'.")
            if val < -0.95 or val > 2.0:
                raise ValueError(
                    f"El shock de '{sym}' debe estar entre -0.95 y 2.0 (recibido: {val})."
                )
            cleaned[sym] = val
        return cleaned


class StressImpactResponse(BaseModel):
    median_delta_amount: float
    median_delta_pct: float
    var_95_delta: float
    cvar_95_delta: float
    loss_probability_delta: float
    stressed_volatility: float


class StressTestResponse(BaseModel):
    simulation_id: int
    scenario: StressScenarioPresetResponse
    weights: dict[str, float]
    initial_capital: float
    num_simulations: int
    horizon_days: int
    historical_days_used: int
    baseline_risk: RiskMetricsResponse
    stressed_risk: RiskMetricsResponse
    impact: StressImpactResponse
    baseline_percentiles: list[PercentilePointResponse]
    stressed_percentiles: list[PercentilePointResponse]
    execution_time_ms: float
    created_at: datetime


class StressBatteryRequest(BaseModel):
    weights: dict[str, float] = Field(..., min_length=1)
    period: HistoryPeriod = Field(default="1y")
    initial_capital: float = Field(default=10_000.0, gt=0)
    num_simulations: int = Field(default=3_000, ge=200, le=25_000)
    horizon_days: int = Field(default=252, ge=10, le=1260)
    risk_free_rate: float = Field(default=0.04, ge=-0.1, le=0.5)
    seed: int | None = Field(default=42, ge=0, le=2_147_483_647)

    @field_validator("weights")
    @classmethod
    def check_weights(cls, value: dict[str, float]) -> dict[str, float]:
        return _validate_weights(value)


class StressBatteryItem(BaseModel):
    preset_key: str
    scenario_name: str
    median_final_value: float
    median_delta_pct: float
    var_95: float
    cvar_95: float
    loss_probability: float
    stressed_volatility: float


class StressBatteryResponse(BaseModel):
    weights: dict[str, float]
    initial_capital: float
    baseline_risk: RiskMetricsResponse
    scenarios: list[StressBatteryItem]
    most_severe_scenario: str
    total_execution_time_ms: float
