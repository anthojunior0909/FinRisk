"""Simulador de escenarios de mercado mediante Monte Carlo (GBM, t-Student, Markov y GARCH).

Soporta fricciones reales: comisiones de transacción (bps), rebalanceo periódico
(mensual/trimestral) con turnover real e impuesto sobre ganancias de capital.
"""

import time
from dataclasses import dataclass, field
from typing import Any, Literal

import numpy as np

from app.engine.risk_metrics import (
    HistogramBin,
    RiskSummary,
    build_histogram,
    compute_risk_metrics,
)
from app.engine.stochastic_models import (
    REGIME_NAMES,
    SimulationModelType,
    _draw_antithetic_normals,
    _safe_cholesky,
    calibrate_garch_11,
    calibrate_markov_regimes,
    estimate_student_t_df,
    format_garch_diagnostics,
    simulate_garch_batch,
    simulate_markov_batch,
    simulate_student_t_batch,
)

_draw_standard_normals = _draw_antithetic_normals

RebalanceFrequency = Literal["none", "monthly", "quarterly"]
REBALANCE_DAYS: dict[RebalanceFrequency, int] = {
    "none": 0,
    "monthly": 21,
    "quarterly": 63,
}


@dataclass(frozen=True)
class FrictionSummary:
    gross_median_final: float
    net_median_final: float
    avg_commission_cost: float
    avg_tax_cost: float
    total_friction_drag_pct: float
    commission_bps: float
    rebalance_frequency: RebalanceFrequency
    capital_gains_tax_rate: float


@dataclass(frozen=True)
class MonteCarloConfig:
    num_simulations: int = 10_000
    horizon_days: int = 252
    initial_capital: float = 10_000.0
    risk_free_rate: float = 0.04
    seed: int | None = None
    chunk_size: int = 5_000
    max_timeline_points: int = 120
    num_sample_paths: int = 15
    use_antithetic: bool = True
    model_type: SimulationModelType = "gbm"
    student_t_df: float | None = None
    commission_bps: float = 0.0
    rebalance_frequency: RebalanceFrequency = "none"
    capital_gains_tax_rate: float = 0.0


@dataclass(frozen=True)
class PercentilePoint:
    day: int
    p5: float
    p25: float
    p50: float
    p75: float
    p95: float


@dataclass(frozen=True)
class MonteCarloOutput:
    risk: RiskSummary
    percentile_paths: list[PercentilePoint]
    sample_paths: list[list[float]]
    histogram: list[HistogramBin]
    execution_time_ms: float
    model_type: SimulationModelType = "gbm"
    model_diagnostics: dict[str, Any] = field(default_factory=dict)
    friction_summary: FrictionSummary | None = None


def _select_time_indices(horizon_days: int, max_points: int) -> np.ndarray:
    if horizon_days + 1 <= max_points:
        return np.arange(horizon_days + 1, dtype=np.int64)
    indices = np.linspace(0, horizon_days, num=max_points, dtype=np.int64)
    indices[-1] = horizon_days
    return np.unique(indices)


def _evolve_portfolio_with_frictions(
    daily_log_ret: np.ndarray,
    weights: np.ndarray,
    initial_capital: float,
    commission_bps: float,
    rebalance_frequency: RebalanceFrequency,
    capital_gains_tax_rate: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Evoluciona trayectorias aplicando comisión inicial, rebalanceo periódico e impuestos.

    Returns:
        (portfolio_values_net, gross_final_values, total_commissions, taxes_paid)
    """
    batch, horizon_days, _ = daily_log_ret.shape
    comm_rate = max(0.0, commission_bps) / 10_000.0
    tax_rate = float(np.clip(capital_gains_tax_rate, 0.0, 0.80))
    rebal_step = REBALANCE_DAYS[rebalance_frequency]

    portfolio_values = np.empty((batch, horizon_days + 1), dtype=np.float64)
    init_comm = initial_capital * comm_rate
    total_comm = np.full(batch, init_comm, dtype=np.float64)

    holdings = (initial_capital - init_comm) * weights[np.newaxis, :]  # (batch, N)
    gross_holdings = initial_capital * weights[np.newaxis, :]  # misma frecuencia sin costos
    portfolio_values[:, 0] = initial_capital - init_comm

    daily_growth = np.exp(daily_log_ret)
    for t in range(horizon_days):
        holdings = holdings * daily_growth[:, t, :]
        gross_holdings = gross_holdings * daily_growth[:, t, :]
        val_t = np.sum(holdings, axis=1)

        if rebal_step > 0 and ((t + 1) % rebal_step == 0) and (t + 1 < horizon_days):
            safe_val = np.maximum(val_t, 1e-12)
            cur_w = holdings / safe_val[:, np.newaxis]
            # Volumen operado bilateral (ventas + compras) = sum(|w_actual - w_objetivo|)
            two_way_turnover = np.sum(np.abs(cur_w - weights[np.newaxis, :]), axis=1)
            rebal_cost = val_t * two_way_turnover * comm_rate
            total_comm += rebal_cost
            val_t = np.maximum(val_t - rebal_cost, 0.0)
            holdings = val_t[:, np.newaxis] * weights[np.newaxis, :]

            gross_val_t = np.sum(gross_holdings, axis=1)
            gross_holdings = gross_val_t[:, np.newaxis] * weights[np.newaxis, :]

        portfolio_values[:, t + 1] = val_t

    pre_tax_final = portfolio_values[:, -1].copy()
    taxes = tax_rate * np.maximum(0.0, pre_tax_final - initial_capital)
    portfolio_values[:, -1] = pre_tax_final - taxes

    # Valor bruto con idéntico calendario de rebalanceo pero sin comisiones ni impuestos
    gross_final = np.sum(gross_holdings, axis=1)
    return portfolio_values, gross_final, total_comm, taxes


def run_monte_carlo_simulation(
    log_returns: np.ndarray,
    weights: np.ndarray,
    config: MonteCarloConfig,
    tickers: list[str] | None = None,
) -> MonteCarloOutput:
    """Ejecuta simulación Monte Carlo multivariada bajo GBM, t-Student, Markov o GARCH(1,1)."""
    t0 = time.perf_counter()

    if log_returns.ndim != 2 or log_returns.shape[0] < 2:
        raise ValueError("Se requieren al menos 2 observaciones de retornos históricos.")
    if config.horizon_days <= 0:
        raise ValueError("horizon_days debe ser mayor que cero.")

    n_assets = log_returns.shape[1]
    w = np.asarray(weights, dtype=np.float64)
    if w.shape != (n_assets,):
        raise ValueError("La dimensión de weights no coincide con el número de activos.")
    w_sum = float(np.sum(w))
    if w_sum <= 0:
        raise ValueError("La suma de los pesos debe ser positiva.")
    w = w / w_sum

    drift = np.mean(log_returns, axis=0)
    cov_daily = np.cov(log_returns, rowvar=False, ddof=1)
    if cov_daily.ndim == 0:
        cov_daily = np.array([[float(cov_daily)]], dtype=np.float64)

    chol = _safe_cholesky(cov_daily)
    has_frictions = (
        config.commission_bps > 0.0
        or config.rebalance_frequency != "none"
        or config.capital_gains_tax_rate > 0.0
    )
    analytical_vol: float | None = (
        None
        if has_frictions
        else float(np.sqrt(max(float(w @ cov_daily @ w), 0.0)) * np.sqrt(252.0))
    )

    diagnostics: dict[str, Any] = {"model_type": config.model_type}
    df_used = 6.0
    markov_cal = None
    garch_cal = None

    if config.model_type == "student_t":
        df_used = (
            float(config.student_t_df)
            if config.student_t_df is not None
            else estimate_student_t_df(log_returns)
        )
        if df_used <= 2.1:
            raise ValueError("student_t_df debe ser mayor a 2.1 para que exista varianza finita.")
        diagnostics["df_used"] = round(df_used, 2)
    elif config.model_type == "markov_regime":
        markov_cal = calibrate_markov_regimes(log_returns)
        analytical_vol = None
    elif config.model_type == "garch":
        garch_cal = calibrate_garch_11(log_returns)
        analytical_vol = None

    time_indices = _select_time_indices(config.horizon_days, config.max_timeline_points)
    n_time_pts = time_indices.size

    rng = np.random.default_rng(config.seed)
    total_sims = config.num_simulations
    chunk_size = max(2, min(config.chunk_size, total_sims))
    if chunk_size % 2 == 1 and chunk_size < total_sims:
        chunk_size += 1

    timeline_matrix = np.empty((total_sims, n_time_pts), dtype=np.float64)
    gross_finals = np.empty(total_sims, dtype=np.float64) if has_frictions else None
    comm_costs = np.empty(total_sims, dtype=np.float64) if has_frictions else None
    tax_costs = np.empty(total_sims, dtype=np.float64) if has_frictions else None

    sample_paths: list[list[float]] = []
    markov_counts = np.zeros(3, dtype=np.int64)
    garch_vol_acc = 0.0
    garch_paths_acc = 0

    offset = 0
    while offset < total_sims:
        batch = min(chunk_size, total_sims - offset)
        if config.model_type == "gbm":
            z = _draw_antithetic_normals(
                rng, batch, config.horizon_days, n_assets, config.use_antithetic
            )
            daily_log_ret = drift + (z @ chol.T)
        elif config.model_type == "student_t":
            daily_log_ret = simulate_student_t_batch(
                rng, batch, config.horizon_days, drift, chol, df_used, config.use_antithetic
            )
        elif config.model_type == "markov_regime":
            assert markov_cal is not None
            daily_log_ret, counts = simulate_markov_batch(
                rng, batch, config.horizon_days, markov_cal, config.use_antithetic
            )
            markov_counts += counts
        else:
            assert garch_cal is not None
            daily_log_ret, avg_vol = simulate_garch_batch(
                rng, batch, config.horizon_days, garch_cal, config.use_antithetic
            )
            garch_vol_acc += avg_vol * batch
            garch_paths_acc += batch

        if has_frictions:
            portfolio_values, batch_gross, batch_comm, batch_tax = _evolve_portfolio_with_frictions(
                daily_log_ret=daily_log_ret,
                weights=w,
                initial_capital=config.initial_capital,
                commission_bps=config.commission_bps,
                rebalance_frequency=config.rebalance_frequency,
                capital_gains_tax_rate=config.capital_gains_tax_rate,
            )
            assert gross_finals is not None and comm_costs is not None and tax_costs is not None
            gross_finals[offset : offset + batch] = batch_gross
            comm_costs[offset : offset + batch] = batch_comm
            tax_costs[offset : offset + batch] = batch_tax
        else:
            cum_log_ret = np.cumsum(daily_log_ret, axis=1)
            asset_growth = np.empty((batch, config.horizon_days + 1, n_assets), dtype=np.float64)
            asset_growth[:, 0, :] = 1.0
            asset_growth[:, 1:, :] = np.exp(cum_log_ret)
            portfolio_values = config.initial_capital * np.tensordot(
                asset_growth, w, axes=([2], [0])
            )

        sampled_timeline = portfolio_values[:, time_indices]
        timeline_matrix[offset : offset + batch, :] = sampled_timeline

        if len(sample_paths) < config.num_sample_paths:
            needed = min(config.num_sample_paths - len(sample_paths), batch)
            for i in range(needed):
                sample_paths.append([round(float(v), 2) for v in sampled_timeline[i]])

        offset += batch

    if config.model_type == "markov_regime" and markov_cal is not None:
        total_steps = max(int(np.sum(markov_counts)), 1)
        diagnostics["regime_occupancy_pct"] = {
            REGIME_NAMES[i]: round((int(markov_counts[i]) / total_steps) * 100.0, 2)
            for i in range(3)
        }
        diagnostics["transition_matrix"] = [
            [round(float(x), 4) for x in row] for row in markov_cal.transition_matrix
        ]
    elif config.model_type == "garch" and garch_cal is not None:
        diagnostics.update(
            format_garch_diagnostics(
                garch_cal,
                tickers=tickers,
                avg_terminal_vol=garch_vol_acc / max(garch_paths_acc, 1),
            )
        )

    final_values = timeline_matrix[:, -1]

    p5, p25, p50, p75, p95 = np.percentile(timeline_matrix, [5, 25, 50, 75, 95], axis=0)
    percentile_paths = [
        PercentilePoint(
            day=int(time_indices[i]),
            p5=round(float(p5[i]), 2),
            p25=round(float(p25[i]), 2),
            p50=round(float(p50[i]), 2),
            p75=round(float(p75[i]), 2),
            p95=round(float(p95[i]), 2),
        )
        for i in range(n_time_pts)
    ]

    risk = compute_risk_metrics(
        final_values=final_values,
        initial_capital=config.initial_capital,
        horizon_days=config.horizon_days,
        risk_free_rate=config.risk_free_rate,
        analytical_volatility=analytical_vol,
    )
    histogram = build_histogram(
        final_values=final_values,
        var_95_cutoff_value=risk.p5_final_value,
        bins=36,
    )

    friction_summary: FrictionSummary | None = None
    if (
        has_frictions
        and gross_finals is not None
        and comm_costs is not None
        and tax_costs is not None
    ):
        gross_med = float(np.percentile(gross_finals, 50))
        net_med = risk.median_final_value
        drag_pct = (
            ((gross_med - net_med) / gross_med) * 100.0 if gross_med > 1e-9 else 0.0
        )
        friction_summary = FrictionSummary(
            gross_median_final=round(gross_med, 2),
            net_median_final=round(net_med, 2),
            avg_commission_cost=round(float(np.mean(comm_costs)), 2),
            avg_tax_cost=round(float(np.mean(tax_costs)), 2),
            total_friction_drag_pct=round(drag_pct, 2),
            commission_bps=config.commission_bps,
            rebalance_frequency=config.rebalance_frequency,
            capital_gains_tax_rate=config.capital_gains_tax_rate,
        )

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return MonteCarloOutput(
        risk=risk,
        percentile_paths=percentile_paths,
        sample_paths=sample_paths,
        histogram=histogram,
        execution_time_ms=elapsed_ms,
        model_type=config.model_type,
        model_diagnostics=diagnostics,
        friction_summary=friction_summary,
    )
