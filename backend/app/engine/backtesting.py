"""Backtesting out-of-sample de VaR con Prueba de Kupiec (POF) y semáforo de Basilea."""

from dataclasses import dataclass
from typing import Literal

import numpy as np
from scipy.stats import chi2, kurtosis, norm
from scipy.stats import t as student_t

BacktestModelType = Literal["normal", "student_t", "ewma"]


@dataclass(frozen=True)
class BacktestPoint:
    date: str
    actual_return: float
    predicted_var: float
    is_violation: bool


@dataclass(frozen=True)
class BacktestOutput:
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
    points: list[BacktestPoint]


def _compute_kupiec_pof(total: int, violations: int, expected_rate: float) -> tuple[float, float]:
    """Calcula el estadístico de razón de verosimilitud de Kupiec (LR_POF ~ χ²_1) y su p-valor."""
    if total <= 0:
        raise ValueError("total debe ser positivo.")
    p = float(np.clip(expected_rate, 1e-6, 1.0 - 1e-6))
    x = int(violations)
    t_n = int(total)

    if x == 0:
        lr = -2.0 * (t_n * np.log(1.0 - p))
    elif x == t_n:
        lr = -2.0 * (t_n * np.log(p))
    else:
        p_hat = x / t_n
        ll_null = (t_n - x) * np.log(1.0 - p) + x * np.log(p)
        ll_alt = (t_n - x) * np.log(1.0 - p_hat) + x * np.log(p_hat)
        lr = -2.0 * (ll_null - ll_alt)

    lr = max(0.0, float(lr))
    p_value = float(1.0 - chi2.cdf(lr, df=1))
    return round(lr, 4), round(p_value, 4)


def run_var_backtest(
    portfolio_returns: np.ndarray,
    dates: list[str],
    model: BacktestModelType = "normal",
    estimation_window: int = 60,
    confidence_level: float = 0.95,
    ewma_lambda: float = 0.94,
) -> BacktestOutput:
    """Ejecuta backtesting out-of-sample día a día con ventana móvil (sin data leakage)."""
    rets = np.asarray(portfolio_returns, dtype=np.float64)
    n = rets.size
    if n != len(dates):
        raise ValueError("portfolio_returns y dates deben tener la misma longitud.")
    if estimation_window < 20:
        raise ValueError("estimation_window debe ser al menos 20 días.")
    if n <= estimation_window + 10:
        raise ValueError(
            f"Se necesitan más observaciones históricas ({n}) que la ventana de estimación "
            f"({estimation_window}) + 10 días de evaluación."
        )
    if not (0.80 <= confidence_level <= 0.995):
        raise ValueError("confidence_level debe estar entre 0.80 y 0.995.")

    alpha = 1.0 - confidence_level
    z_norm = float(norm.ppf(alpha))  # Negativo (ej. -1.6449 para 95%)

    points: list[BacktestPoint] = []
    violations = 0

    for idx in range(estimation_window, n):
        window = rets[idx - estimation_window : idx]
        mu_hat = float(np.mean(window))

        if model == "ewma":
            centered = window - mu_hat
            k_len = centered.size
            weights_ewma = (1.0 - ewma_lambda) * (ewma_lambda ** np.arange(k_len - 1, -1, -1))
            weights_ewma /= float(np.sum(weights_ewma))
            ewma_var = max(float(np.sum(weights_ewma * centered * centered)), 1e-12)
            sigma_hat = float(np.sqrt(ewma_var))
            var_pred = max(0.0, -(mu_hat + z_norm * sigma_hat))
        elif model == "student_t":
            sigma_hat = float(np.std(window, ddof=1))
            ex_k = float(kurtosis(window, fisher=True, bias=False))
            df = (
                float(np.clip(4.0 + 6.0 / max(ex_k, 0.25), 3.5, 30.0))
                if np.isfinite(ex_k)
                else 8.0
            )
            t_q = float(student_t.ppf(alpha, df)) * float(np.sqrt((df - 2.0) / df))
            var_pred = max(0.0, -(mu_hat + t_q * sigma_hat))
        else:
            sigma_hat = float(np.std(window, ddof=1))
            var_pred = max(0.0, -(mu_hat + z_norm * sigma_hat))

        actual_r = float(rets[idx])
        is_viol = actual_r < -var_pred
        if is_viol:
            violations += 1

        points.append(
            BacktestPoint(
                date=dates[idx],
                actual_return=round(actual_r, 6),
                predicted_var=round(var_pred, 6),
                is_violation=is_viol,
            )
        )

    total_oos = len(points)
    lr_stat, p_val = _compute_kupiec_pof(total_oos, violations, alpha)
    viol_rate = violations / total_oos

    if viol_rate <= alpha * 1.45 and p_val >= 0.05:
        basel_zone: Literal["green", "yellow", "red"] = "green"
    elif viol_rate <= alpha * 2.2:
        basel_zone = "yellow"
    else:
        basel_zone = "red"

    return BacktestOutput(
        model=model,
        confidence_level=confidence_level,
        estimation_window=estimation_window,
        total_observations=total_oos,
        violations_count=violations,
        expected_violations=round(total_oos * alpha, 2),
        violation_rate=round(viol_rate, 6),
        expected_rate=round(alpha, 6),
        kupiec_lr_stat=lr_stat,
        kupiec_p_value=p_val,
        kupiec_passed=p_val >= 0.05,
        basel_zone=basel_zone,
        points=points,
    )
