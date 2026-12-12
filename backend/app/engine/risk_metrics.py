"""Métricas probabilísticas de riesgo financiero: VaR, CVaR, volatilidad y Sharpe."""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class HistogramBin:
    bin_start: float
    bin_end: float
    midpoint: float
    count: int
    is_var_tail: bool


@dataclass(frozen=True)
class RiskSummary:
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


def compute_risk_metrics(
    final_values: np.ndarray,
    initial_capital: float,
    horizon_days: int,
    risk_free_rate: float = 0.04,
    analytical_volatility: float | None = None,
) -> RiskSummary:
    """Calcula VaR, CVaR, volatilidad anualizada, Sharpe y percentiles de riesgo."""
    if final_values.size == 0:
        raise ValueError("final_values no puede estar vacío.")
    if initial_capital <= 0:
        raise ValueError("initial_capital debe ser mayor que cero.")

    total_returns = (final_values - initial_capital) / initial_capital
    expected_return = float(np.mean(total_returns))

    years = horizon_days / 252.0
    if years > 0 and (1.0 + expected_return) > 0:
        annualized_return = float((1.0 + expected_return) ** (1.0 / years) - 1.0)
    else:
        annualized_return = -1.0

    if analytical_volatility is not None and analytical_volatility > 0:
        volatility = float(analytical_volatility)
    else:
        empirical_std = float(np.std(total_returns, ddof=1)) if total_returns.size > 1 else 0.0
        volatility = empirical_std / float(np.sqrt(years)) if years > 0 else empirical_std

    q05 = float(np.percentile(total_returns, 5))
    q01 = float(np.percentile(total_returns, 1))

    var_95 = -q05
    var_99 = -q01

    tail_95 = total_returns[total_returns <= q05]
    tail_99 = total_returns[total_returns <= q01]
    cvar_95 = float(-np.mean(tail_95)) if tail_95.size > 0 else var_95
    cvar_99 = float(-np.mean(tail_99)) if tail_99.size > 0 else var_99

    var_95_amount = float(var_95 * initial_capital)
    cvar_95_amount = float(cvar_95 * initial_capital)

    sharpe_ratio = (
        float((annualized_return - risk_free_rate) / volatility) if volatility > 1e-12 else 0.0
    )
    loss_probability = float(np.mean(final_values < initial_capital))

    p5_val, p50_val, p95_val = np.percentile(final_values, [5, 50, 95])

    return RiskSummary(
        expected_return=round(expected_return, 6),
        annualized_return=round(annualized_return, 6),
        volatility=round(volatility, 6),
        var_95=round(var_95, 6),
        cvar_95=round(cvar_95, 6),
        var_99=round(var_99, 6),
        cvar_99=round(cvar_99, 6),
        var_95_amount=round(var_95_amount, 2),
        cvar_95_amount=round(cvar_95_amount, 2),
        sharpe_ratio=round(sharpe_ratio, 4),
        loss_probability=round(loss_probability, 6),
        p5_final_value=round(float(p5_val), 2),
        median_final_value=round(float(p50_val), 2),
        p95_final_value=round(float(p95_val), 2),
    )


def build_histogram(
    final_values: np.ndarray,
    var_95_cutoff_value: float,
    bins: int = 36,
) -> list[HistogramBin]:
    """Construye los bins del histograma marcando la cola de riesgo <= VaR 95%."""
    counts, edges = np.histogram(final_values, bins=bins)
    result: list[HistogramBin] = []
    for idx, count in enumerate(counts):
        start = float(edges[idx])
        end = float(edges[idx + 1])
        mid = (start + end) / 2.0
        result.append(
            HistogramBin(
                bin_start=round(start, 2),
                bin_end=round(end, 2),
                midpoint=round(mid, 2),
                count=int(count),
                is_var_tail=mid <= var_95_cutoff_value,
            )
        )
    return result
