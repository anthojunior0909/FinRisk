"""Simulador de escenarios de mercado mediante Monte Carlo correlacionado (GBM + Cholesky)."""

import time
from dataclasses import dataclass

import numpy as np

from app.engine.risk_metrics import (
    HistogramBin,
    RiskSummary,
    build_histogram,
    compute_risk_metrics,
)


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
        # Factor L tal que L @ L.T == cov_psd (funciona incluso para matrices semidefinidas)
        return eigvecs * np.sqrt(eigvals)[np.newaxis, :]


def _select_time_indices(horizon_days: int, max_points: int) -> np.ndarray:
    if horizon_days + 1 <= max_points:
        return np.arange(horizon_days + 1, dtype=np.int64)
    indices = np.linspace(0, horizon_days, num=max_points, dtype=np.int64)
    indices[-1] = horizon_days
    return np.unique(indices)


def _draw_standard_normals(
    rng: np.random.Generator,
    batch: int,
    horizon_days: int,
    n_assets: int,
    use_antithetic: bool,
) -> np.ndarray:
    """Genera shocks N(0, I) con reducción de varianza opcional mediante Antithetic Variates."""
    if not use_antithetic or batch < 2:
        return rng.standard_normal((batch, horizon_days, n_assets))

    half = batch // 2
    z_half = rng.standard_normal((half, horizon_days, n_assets))
    if batch % 2 == 0:
        return np.concatenate([z_half, -z_half], axis=0)
    z_extra = rng.standard_normal((1, horizon_days, n_assets))
    return np.concatenate([z_half, -z_half, z_extra], axis=0)


def run_monte_carlo_simulation(
    log_returns: np.ndarray,
    weights: np.ndarray,
    config: MonteCarloConfig,
) -> MonteCarloOutput:
    """Ejecuta simulación Monte Carlo multivariada correlacionada (GBM vectorizado por lotes).

    Nota matemática: `log_returns` son retornos logarítmicos diarios r_t = ln(P_t / P_{t-1}),
    cuya media muestral `mean_daily` ya corresponde al drift de Itô (μ_aritmético - 0.5·σ²).
    """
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

    # La media de log-retornos ya incluye el término de Itô (-0.5 * σ²)
    drift = np.mean(log_returns, axis=0)
    cov_daily = np.cov(log_returns, rowvar=False, ddof=1)
    if cov_daily.ndim == 0:
        cov_daily = np.array([[float(cov_daily)]], dtype=np.float64)

    chol = _safe_cholesky(cov_daily)
    analytical_vol = float(np.sqrt(max(float(w @ cov_daily @ w), 0.0)) * np.sqrt(252.0))

    time_indices = _select_time_indices(config.horizon_days, config.max_timeline_points)
    n_time_pts = time_indices.size

    rng = np.random.default_rng(config.seed)
    total_sims = config.num_simulations
    chunk_size = max(2, min(config.chunk_size, total_sims))
    if chunk_size % 2 == 1 and chunk_size < total_sims:
        chunk_size += 1

    timeline_matrix = np.empty((total_sims, n_time_pts), dtype=np.float64)
    sample_paths: list[list[float]] = []

    offset = 0
    while offset < total_sims:
        batch = min(chunk_size, total_sims - offset)
        z = _draw_standard_normals(
            rng, batch, config.horizon_days, n_assets, config.use_antithetic
        )
        correlated_shocks = z @ chol.T
        daily_log_ret = drift + correlated_shocks

        cum_log_ret = np.cumsum(daily_log_ret, axis=1)
        asset_growth = np.empty((batch, config.horizon_days + 1, n_assets), dtype=np.float64)
        asset_growth[:, 0, :] = 1.0
        asset_growth[:, 1:, :] = np.exp(cum_log_ret)

        portfolio_values = config.initial_capital * np.tensordot(asset_growth, w, axes=([2], [0]))
        sampled_timeline = portfolio_values[:, time_indices]
        timeline_matrix[offset : offset + batch, :] = sampled_timeline

        if len(sample_paths) < config.num_sample_paths:
            needed = min(config.num_sample_paths - len(sample_paths), batch)
            for i in range(needed):
                sample_paths.append([round(float(v), 2) for v in sampled_timeline[i]])

        offset += batch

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

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return MonteCarloOutput(
        risk=risk,
        percentile_paths=percentile_paths,
        sample_paths=sample_paths,
        histogram=histogram,
        execution_time_ms=elapsed_ms,
    )
