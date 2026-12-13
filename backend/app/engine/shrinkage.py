"""Estabilización de estimaciones de Markowitz (Shrinkage James–Stein + Ledoit–Wolf)."""

import numpy as np


def apply_markowitz_shrinkage(
    mean_annual: np.ndarray,
    cov_annual: np.ndarray,
    return_shrinkage: float = 0.35,
    cov_shrinkage: float = 0.20,
) -> tuple[np.ndarray, np.ndarray]:
    """Aplica contracción (shrinkage) a (μ, Σ) para reducir sobreajuste a rachas recientes.

    - Retornos (James–Stein): μ' = (1 - δ)·μ + δ·mean(μ)·1
    - Covarianza (Ledoit–Wolf hacia diagonal): Σ' = (1 - λ)·Σ + λ·diag(Σ)
    """
    delta = float(np.clip(return_shrinkage, 0.0, 1.0))
    lam = float(np.clip(cov_shrinkage, 0.0, 1.0))

    mu = np.asarray(mean_annual, dtype=np.float64)
    cov = np.asarray(cov_annual, dtype=np.float64)

    grand_mean = float(np.mean(mu))
    shrunk_mean = (1.0 - delta) * mu + delta * np.full_like(mu, grand_mean)

    diag_target = np.diag(np.diag(cov))
    shrunk_cov = (1.0 - lam) * cov + lam * diag_target
    shrunk_cov = 0.5 * (shrunk_cov + shrunk_cov.T)
    return shrunk_mean, shrunk_cov
