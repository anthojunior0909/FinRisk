from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.engine.parallelism import ExecutionBackend
from app.schemas.asset import HistoryPeriod


class SystemInfoResponse(BaseModel):
    cpu_count: int
    recommended_workers: list[int]
    python_version: str
    numpy_version: str


class BenchmarkRequest(BaseModel):
    tickers: list[str] = Field(..., min_length=2, examples=[["AAPL", "MSFT", "SPY"]])
    period: HistoryPeriod = Field(default="1y")
    num_simulations: int = Field(default=25_000, ge=2_000, le=100_000)
    horizon_days: int = Field(default=252, ge=20, le=504)
    worker_counts: list[int] | None = Field(default=None)
    backend: ExecutionBackend = Field(default="threads")
    step_size: float = Field(default=0.05, gt=0.0, le=0.5)
    max_iterations: int = Field(default=20_000, ge=500, le=100_000)
    seed: int | None = Field(default=42, ge=0, le=2_147_483_647)

    @field_validator("worker_counts")
    @classmethod
    def validate_worker_counts(cls, raw: list[int] | None) -> list[int] | None:
        if raw is None:
            return None
        if not raw or any(w < 1 or w > 32 for w in raw):
            raise ValueError("Cada valor en worker_counts debe estar entre 1 y 32.")
        return raw

    @field_validator("tickers")
    @classmethod
    def normalize_tickers(cls, raw: list[str]) -> list[str]:
        seen: set[str] = set()
        cleaned: list[str] = []
        for t in raw:
            sym = t.strip().upper()
            if sym and sym not in seen:
                seen.add(sym)
                cleaned.append(sym)
        if len(cleaned) < 2:
            raise ValueError("Debes proporcionar al menos 2 tickers distintos para el benchmark.")
        return cleaned


class WorkerBenchmarkPoint(BaseModel):
    num_workers: int
    execution_time_ms: float
    speedup: float
    ideal_speedup: float
    efficiency_pct: float
    throughput_per_sec: float


class AlgorithmComparisonItem(BaseModel):
    algorithm: str
    label: str
    num_workers: int
    execution_time_ms: float
    operations_summary: str
    sharpe_or_metric: float


class BenchmarkResponse(BaseModel):
    simulation_id: int
    tickers: list[str]
    backend: ExecutionBackend
    cpu_count: int
    num_simulations: int
    horizon_days: int
    scaling_results: list[WorkerBenchmarkPoint]
    algorithm_comparison: list[AlgorithmComparisonItem]
    best_num_workers: int
    max_speedup: float
    created_at: datetime
