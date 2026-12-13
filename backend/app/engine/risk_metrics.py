"""Métricas probabilísticas de riesgo financiero: VaR, CVaR exacto, volatilidad, Sharpe y MCSE."""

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
    mcse_expected_return: float = 0.0
    ci_95_return_low: float = 0.0
    ci_95_return_high: float = 0.0


def _exact_discrete_cvar(losses: np.ndarray, alpha: float) -> float:
    """Calcula el Expected Shortfall (CVaR) discreto exacto (Acerbi–Tasche) aun con empates.

    Args:
        losses: Vector de pérdidas `-total_returns` (valores positivos = pérdida).
        alpha: Masa de cola superior en pérdidas (ej. 0.05 para CVaR 95%, 0.01 para CVaR 99%).
    """
    n = losses.size
    if n == 0:
        return 0.0
    sorted_losses = np.sort(losses)[::-1]  # Mayor pérdida primero
    tail_mass = alpha * n
    k = int(np.floor(tail_mass))
    frac = tail_mass - k

    if k == 0:
        return float(sorted_losses[0])
    if k >= n:
        return float(np.mean(sorted_losses))

    weighted_sum = float(np.sum(sorted_losses[:k]))
    if frac > 0.0:
        weighted_sum += frac * float(sorted_losses[k])
    return weighted_sum / tail_mass


def compute_risk_metrics(
    final_values: np.ndarray,
    initial_capital: float,
    horizon_days: int,
    risk_free_rate: float = 0.04,
    analytical_volatility: float | None = None,
) -> RiskSummary:
    """Calcula VaR, CVaR exacto, volatilidad anualizada, Sharpe, percentiles y MCSE."""
    if final_values.size == 0:
        raise ValueError("final_values no puede estar vacío.")
    if initial_capital <= 0:
        raise ValueError("initial_capital debe ser mayor que cero.")
    if horizon_days <= 0:
        raise ValueError("horizon_days debe ser mayor que cero.")

    total_returns = (final_values - initial_capital) / initial_capital
    expected_return = float(np.mean(total_returns))
    n_sims = total_returns.size

    sample_std = float(np.std(total_returns, ddof=1)) if n_sims > 1 else 0.0
    mcse = sample_std / float(np.sqrt(n_sims)) if n_sims > 1 else 0.0
    ci_half = 1.959964 * mcse

    years = horizon_days / 252.0
    if (1.0 + expected_return) > 0:
        annualized_return = float((1.0 + expected_return) ** (1.0 / years) - 1.0)
    else:
        annualized_return = -1.0

    if analytical_volatility is not None and analytical_volatility >= 0:
        volatility = float(analytical_volatility)
    else:
        volatility = sample_std / float(np.sqrt(years))

    losses = -total_returns
    var_95 = float(np.percentile(losses, 95))
    var_99 = float(np.percentile(losses, 99))

    cvar_95 = max(var_95, _exact_discrete_cvar(losses, alpha=0.05))
    cvar_99 = max(var_99, _exact_discrete_cvar(losses, alpha=0.01))

    var_95_amount = float(var_95 * initial_capital)
    cvar_95_amount = float(cvar_95 * initial_capital)

    sharpe_ratio = (
        float((annualized_return - risk_free_rate) / volatility) if volatility > 1e-10 else 0.0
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
        mcse_expected_return=round(mcse, 6),
        ci_95_return_low=round(expected_return - ci_half, 6),
        ci_95_return_high=round(expected_return + ci_half, 6),
    )


def build_histogram(
    final_values: np.ndarray,
    var_95_cutoff_value: float,
    bins: int = 36,
) -> list[HistogramBin]:
    """Construye los bins del histograma marcando la cola de riesgo <= VaR 95%."""
    if final_values.size == 0:
        return []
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
