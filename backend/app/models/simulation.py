from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class SimulationRun(Base):
    """Registro de una ejecución algorítmica (Monte Carlo, Backtracking, Las Vegas, etc.)."""

    __tablename__ = "simulation_runs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    algorithm_type: Mapped[str] = mapped_column(
        String(50), index=True, nullable=False
    )  # monte_carlo | backtracking | las_vegas | stress_test | benchmark
    parameters_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    execution_time_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    num_workers: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="COMPLETED", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )

    results: Mapped[list["SimulationResult"]] = relationship(
        back_populates="simulation_run",
        cascade="all, delete-orphan",
    )


class SimulationResult(Base):
    """Métricas de riesgo, pesos de cartera y datos agregados de una simulación."""

    __tablename__ = "simulation_results"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    simulation_run_id: Mapped[int] = mapped_column(
        ForeignKey("simulation_runs.id", ondelete="CASCADE"), index=True, nullable=False
    )
    expected_return: Mapped[float | None] = mapped_column(Float, nullable=True)
    volatility: Mapped[float | None] = mapped_column(Float, nullable=True)
    var_95: Mapped[float | None] = mapped_column(Float, nullable=True)
    cvar_95: Mapped[float | None] = mapped_column(Float, nullable=True)
    sharpe_ratio: Mapped[float | None] = mapped_column(Float, nullable=True)
    weights_json: Mapped[dict[str, float] | None] = mapped_column(JSON, nullable=True)
    metrics_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    simulation_run: Mapped["SimulationRun"] = relationship(back_populates="results")
