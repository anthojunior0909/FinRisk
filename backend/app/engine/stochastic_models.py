"""Modelos estocásticos avanzados para simulación Monte Carlo (NumPy + SciPy).

Implementa desde primeros principios:
1. Distribución t de Student multivariada (colas pesadas con covarianza exacta).
2. Cadena de Markov de 3 regímenes (Normal, Crisis, Recuperación).
3. Volatilidad dinámica CCC-GARCH(1,1) con variance targeting y calibración MLE.
"""

from dataclasses import dataclass
from typing import Any, Literal

import numpy as np
from scipy.optimize import minimize
from scipy.stats import kurtosis

SimulationModelType = Literal["gbm", "student_t", "markov_regime", "garch"]

REGIME_NAMES = ("Normal", "Crisis", "Recuperación")


def _safe_cholesky(cov_matrix: np.ndarray) -> np.ndarray:
    """Factorización de Cholesky segura; devuelve matriz cero si la varianza es nula."""
    n = cov_matrix.shape[0]
    if np.allclose(cov_matrix, 0.0, atol=1e-15):
        return np.zeros((n, n), dtype=np.float64)
    try:
        return np.linalg.cholesky(cov_matrix)
    except np.linalg.LinAlgError:
        eigvals, eigvecs = np.linalg.eigh(cov_matrix)
        eigvals = np.maximum(eigvals, 0.0)
        return eigvecs * np.sqrt(eigvals)[np.newaxis, :]


def _draw_antithetic_normals(
    rng: np.random.Generator,
    batch: int,
    horizon_days: int,
    n_assets: int,
    use_antithetic: bool,
) -> np.ndarray:
    if not use_antithetic or batch < 2:
        return rng.standard_normal((batch, horizon_days, n_assets))
    half = batch // 2
    z_half = rng.standard_normal((half, horizon_days, n_assets))
    if batch % 2 == 0:
        return np.concatenate([z_half, -z_half], axis=0)
    z_extra = rng.standard_normal((1, horizon_days, n_assets))
    return np.concatenate([z_half, -z_half, z_extra], axis=0)


# ---------------------------------------------------------------------------
# 1. Distribución t de Student Multivariada
# ---------------------------------------------------------------------------


def estimate_student_t_df(log_returns: np.ndarray) -> float:
    """Estima grados de libertad ν a partir de la curtosis excesiva histórica."""
    port_ret = np.mean(log_returns, axis=1)
    if port_ret.size < 10 or float(np.std(port_ret)) <= 1e-12:
        return 6.0
    excess_kurt = float(kurtosis(port_ret, fisher=True, bias=False))
    if not np.isfinite(excess_kurt) or excess_kurt <= 0.25:
        return 12.0
    # Para t_ν, exceso de curtosis = 6 / (ν - 4) => ν = 4 + 6 / κ
    return round(float(np.clip(4.0 + 6.0 / excess_kurt, 3.5, 30.0)), 2)


def simulate_student_t_batch(
    rng: np.random.Generator,
    batch: int,
    horizon_days: int,
    drift: np.ndarray,
    chol: np.ndarray,
    df: float,
    use_antithetic: bool,
) -> np.ndarray:
    """Genera log-retornos diarios con shocks t-Student multivariados preservando Σ."""
    n_assets = drift.shape[0]
    z = _draw_antithetic_normals(rng, batch, horizon_days, n_assets, use_antithetic)

    if use_antithetic and batch >= 2:
        half = batch // 2
        u_half = rng.chisquare(df, size=(half, horizon_days, 1))
        if batch % 2 == 0:
            u = np.concatenate([u_half, u_half], axis=0)
        else:
            u_extra = rng.chisquare(df, size=(1, horizon_days, 1))
            u = np.concatenate([u_half, u_half, u_extra], axis=0)
    else:
        u = rng.chisquare(df, size=(batch, horizon_days, 1))

    # Factor sqrt((ν-2)/ν) preserva la covarianza teórica exacta Σ
    scale = float(np.sqrt((df - 2.0) / df))
    t_shocks = (z @ chol.T) * (scale / np.sqrt(u / df))
    return drift + t_shocks


# ---------------------------------------------------------------------------
# 2. Regímenes de Mercado — Cadena de Markov de 3 Estados
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class MarkovCalibration:
    transition_matrix: np.ndarray  # (3, 3)
    regime_means: np.ndarray  # (3, N)
    regime_chols_t: np.ndarray  # (3, N, N) transpuestas listas para einsum
    initial_state: int


def calibrate_markov_regimes(log_returns: np.ndarray) -> MarkovCalibration:
    """Calibra 3 regímenes (Normal, Crisis, Recuperación) y su matriz de transición P."""
    t_hist, n_assets = log_returns.shape
    global_mean = np.mean(log_returns, axis=0)
    global_cov = np.cov(log_returns, rowvar=False, ddof=1)
    if global_cov.ndim == 0:
        global_cov = np.array([[float(global_cov)]], dtype=np.float64)

    # Serie agregada de cartera equiponderada para detectar episodios de volatilidad
    port = np.mean(log_returns, axis=1)
    window = min(15, max(5, t_hist // 10))
    rolling_vol = np.empty(t_hist, dtype=np.float64)
    rolling_mean = np.empty(t_hist, dtype=np.float64)
    for t in range(t_hist):
        start = max(0, t - window + 1)
        seg = port[start : t + 1]
        rolling_vol[t] = float(np.std(seg, ddof=1)) if seg.size > 1 else float(np.std(port))
        rolling_mean[t] = float(np.mean(seg))

    vol_q75 = float(np.percentile(rolling_vol, 75))
    states = np.zeros(t_hist, dtype=np.int64)
    for t in range(t_hist):
        if rolling_vol[t] >= vol_q75 and vol_q75 > 0:
            states[t] = 1  # Crisis / Alta volatilidad
        elif rolling_mean[t] >= 0.0:
            states[t] = 0  # Normal / Alcista
        else:
            states[t] = 2  # Recuperación / Transición

    # Matriz de transición con suavizado de Laplace (garantiza ergodicidad)
    counts = np.full((3, 3), 0.5, dtype=np.float64)
    for t in range(1, t_hist):
        counts[states[t - 1], states[t]] += 1.0
    transition_matrix = counts / counts.sum(axis=1, keepdims=True)

    regime_means = np.empty((3, n_assets), dtype=np.float64)
    regime_chols_t = np.empty((3, n_assets, n_assets), dtype=np.float64)

    # Factores de regularización por si un régimen tiene pocas muestras
    default_vol_scales = (0.85, 1.55, 1.10)
    default_mean_shifts = (0.0002, -0.0008, 0.0003)

    for k in range(3):
        mask = states == k
        sub = log_returns[mask]
        if sub.shape[0] >= max(10, n_assets + 2):
            m_k = np.mean(sub, axis=0)
            c_k = np.cov(sub, rowvar=False, ddof=1)
            if c_k.ndim == 0:
                c_k = np.array([[float(c_k)]], dtype=np.float64)
            # Shrinkage ligero hacia global para estabilidad numérica
            c_k = 0.85 * c_k + 0.15 * global_cov
        else:
            m_k = global_mean + default_mean_shifts[k]
            c_k = global_cov * (default_vol_scales[k] ** 2)

        regime_means[k] = m_k
        regime_chols_t[k] = _safe_cholesky(c_k).T

    return MarkovCalibration(
        transition_matrix=transition_matrix,
        regime_means=regime_means,
        regime_chols_t=regime_chols_t,
        initial_state=int(states[-1]),
    )


def simulate_markov_batch(
    rng: np.random.Generator,
    batch: int,
    horizon_days: int,
    calibration: MarkovCalibration,
    use_antithetic: bool,
) -> tuple[np.ndarray, np.ndarray]:
    """Simula log-retornos bajo Cadena de Markov de 3 regímenes y devuelve conteo de estados."""
    n_assets = calibration.regime_means.shape[1]
    z = _draw_antithetic_normals(rng, batch, horizon_days, n_assets, use_antithetic)
    p_cdf = np.cumsum(calibration.transition_matrix, axis=1)

    daily_log_ret = np.empty((batch, horizon_days, n_assets), dtype=np.float64)
    states = np.full(batch, calibration.initial_state, dtype=np.int64)
    state_counts = np.zeros(3, dtype=np.int64)

    for t in range(horizon_days):
        u = rng.random((batch, 1))
        cdf_rows = p_cdf[states]
        states = np.sum(u > cdf_rows[:, :-1], axis=1).astype(np.int64)

        state_counts += np.bincount(states, minlength=3)
        shocks = np.einsum("bi,bij->bj", z[:, t, :], calibration.regime_chols_t[states])
        daily_log_ret[:, t, :] = calibration.regime_means[states] + shocks

    return daily_log_ret, state_counts


# ---------------------------------------------------------------------------
# 3. Volatilidad Dinámica CCC-GARCH(1,1)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class GarchCalibration:
    mean_daily: np.ndarray  # (N,)
    omega: np.ndarray  # (N,)
    alpha: np.ndarray  # (N,)
    beta: np.ndarray  # (N,)
    initial_var: np.ndarray  # (N,)
    corr_chol_t: np.ndarray  # (N, N) transpuesta de Cholesky de correlación


def _fit_univariate_garch(residuals: np.ndarray) -> tuple[float, float, float, float]:
    """Ajusta GARCH(1,1) por MLE con variance targeting: ω = var_unc * (1 - α - β)."""
    var_unc = float(np.var(residuals, ddof=1))
    if var_unc <= 1e-14 or residuals.size < 25:
        return var_unc * 0.02, 0.08, 0.90, max(var_unc, 1e-12)

    eps2 = residuals * residuals

    def neg_log_likelihood(params: np.ndarray) -> float:
        alpha, beta = float(params[0]), float(params[1])
        if alpha < 0.005 or beta < 0.40 or (alpha + beta) >= 0.992:
            return 1e12
        omega = var_unc * (1.0 - alpha - beta)
        sigma2 = var_unc
        nll = 0.0
        for e2 in eps2:
            if sigma2 <= 1e-15:
                return 1e12
            nll += np.log(sigma2) + e2 / sigma2
            sigma2 = omega + alpha * e2 + beta * sigma2
        return 0.5 * float(nll)

    res = minimize(
        neg_log_likelihood,
        x0=np.array([0.08, 0.88], dtype=np.float64),
        method="Nelder-Mead",
        options={"maxiter": 180, "xatol": 1e-3, "fatol": 1e-3},
    )

    if res.success and res.fun < 1e11:
        alpha = float(np.clip(res.x[0], 0.01, 0.35))
        beta = float(np.clip(res.x[1], 0.50, 0.97))
        if alpha + beta >= 0.99:
            scale = 0.985 / (alpha + beta)
            alpha *= scale
            beta *= scale
    else:
        alpha, beta = 0.08, 0.90

    omega = var_unc * (1.0 - alpha - beta)
    sigma2 = var_unc
    for e2 in eps2:
        sigma2 = omega + alpha * e2 + beta * sigma2
    return omega, alpha, beta, max(sigma2, 1e-12)


def calibrate_garch_11(log_returns: np.ndarray) -> GarchCalibration:
    """Calibra CCC-GARCH(1,1) multivariado por activo + matriz de correlación constante."""
    t_hist, n_assets = log_returns.shape
    mean_daily = np.mean(log_returns, axis=0)
    residuals = log_returns - mean_daily

    omega = np.empty(n_assets, dtype=np.float64)
    alpha = np.empty(n_assets, dtype=np.float64)
    beta = np.empty(n_assets, dtype=np.float64)
    initial_var = np.empty(n_assets, dtype=np.float64)
    std_resid = np.empty((t_hist, n_assets), dtype=np.float64)

    for i in range(n_assets):
        w_i, a_i, b_i, last_var_i = _fit_univariate_garch(residuals[:, i])
        omega[i] = w_i
        alpha[i] = a_i
        beta[i] = b_i
        initial_var[i] = last_var_i

        # Residuos estandarizados para estimar la matriz de correlación condicional constante
        var_series = np.empty(t_hist, dtype=np.float64)
        v = float(np.var(residuals[:, i], ddof=1)) or 1e-12
        for t in range(t_hist):
            var_series[t] = max(v, 1e-12)
            v = w_i + a_i * (residuals[t, i] ** 2) + b_i * v
        std_resid[:, i] = residuals[:, i] / np.sqrt(var_series)

    if n_assets == 1:
        corr = np.array([[1.0]], dtype=np.float64)
    else:
        corr = np.corrcoef(std_resid, rowvar=False)
        corr = np.nan_to_num(corr, nan=0.0)
        np.fill_diagonal(corr, 1.0)
        corr = np.clip(corr, -0.999, 0.999)

    return GarchCalibration(
        mean_daily=mean_daily,
        omega=omega,
        alpha=alpha,
        beta=beta,
        initial_var=initial_var,
        corr_chol_t=_safe_cholesky(corr).T,
    )


def simulate_garch_batch(
    rng: np.random.Generator,
    batch: int,
    horizon_days: int,
    calibration: GarchCalibration,
    use_antithetic: bool,
) -> tuple[np.ndarray, float]:
    """Simula log-retornos con varianza condicional GARCH(1,1) y correlación constante."""
    n_assets = calibration.mean_daily.shape[0]
    z = _draw_antithetic_normals(rng, batch, horizon_days, n_assets, use_antithetic)

    daily_log_ret = np.empty((batch, horizon_days, n_assets), dtype=np.float64)
    var_t = np.broadcast_to(calibration.initial_var, (batch, n_assets)).copy()
    omega = calibration.omega
    alpha = calibration.alpha
    beta = calibration.beta
    corr_chol_t = calibration.corr_chol_t

    final_vol_sum = 0.0
    for t in range(horizon_days):
        u_t = z[:, t, :] @ corr_chol_t
        eps_t = np.sqrt(np.maximum(var_t, 1e-14)) * u_t
        daily_log_ret[:, t, :] = calibration.mean_daily + eps_t
        var_t = omega + alpha * (eps_t * eps_t) + beta * var_t
        if t == horizon_days - 1:
            final_vol_sum = float(np.mean(np.sqrt(np.maximum(var_t, 0.0))) * np.sqrt(252.0))

    return daily_log_ret, final_vol_sum


def format_garch_diagnostics(
    calibration: GarchCalibration,
    tickers: list[str] | None = None,
    avg_terminal_vol: float = 0.0,
) -> dict[str, Any]:
    n = calibration.alpha.shape[0]
    labels = tickers if tickers and len(tickers) == n else [f"Asset_{i + 1}" for i in range(n)]
    params = {}
    for i, name in enumerate(labels):
        a = round(float(calibration.alpha[i]), 4)
        b = round(float(calibration.beta[i]), 4)
        params[name] = {
            "alpha": a,
            "beta": b,
            "persistence": round(a + b, 4),
        }
    return {
        "garch_params": params,
        "avg_terminal_volatility_pct": round(avg_terminal_vol * 100.0, 2),
    }
