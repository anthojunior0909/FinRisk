"""Simulador de crisis financieras y escenarios hipotéticos (Stress Testing)."""

import time
from dataclasses import dataclass

import numpy as np

from app.engine.monte_carlo import (
    MonteCarloConfig,
    PercentilePoint,
    _draw_standard_normals,
    _safe_cholesky,
    _select_time_indices,
)
from app.engine.risk_metrics import RiskSummary, compute_risk_metrics


@dataclass(frozen=True)
class StressScenario:
    name: str
    description: str
    return_shock: float
    volatility_multiplier: float = 1.5
    initial_drawdown: float = 0.0
    correlation_shift: float = 0.0
    key: str = "custom"
    asset_shocks: dict[str, float] | None = None


PRESET_SCENARIOS: dict[str, StressScenario] = {
    "crisis_2008": StressScenario(
        key="crisis_2008",
        name="Crisis Financiera Global (2008)",
        description=(
            "Colapso crediticio sistémico tipo Lehman Brothers: desplome súbito, "
            "alta volatilidad y fuerte contagio entre activos."
        ),
        initial_drawdown=-0.35,
        return_shock=-0.15,
        volatility_multiplier=2.4,
        correlation_shift=0.55,
    ),
    "covid_2020": StressScenario(
        key="covid_2020",
        name="Crash Pandemia COVID-19 (2020)",
        description=(
            "Caída vertical en semanas con pico extremo de volatilidad (VIX > 80) "
            "y correlaciones disparadas hacia 1."
        ),
        initial_drawdown=-0.30,
        return_shock=-0.05,
        volatility_multiplier=2.8,
        correlation_shift=0.65,
    ),
    "dotcom_2000": StressScenario(
        key="dotcom_2000",
        name="Estallido Burbuja Dot-Com (2000–2002)",
        description=(
            "Mercado bajista prolongado con fuerte contracción de retornos esperados "
            "y volatilidad elevada sostenida."
        ),
        initial_drawdown=-0.25,
        return_shock=-0.20,
        volatility_multiplier=1.9,
        correlation_shift=0.35,
    ),
    "inflation_2022": StressScenario(
        key="inflation_2022",
        name="Shock Inflacionario y Alza de Tasas (2022)",
        description=(
            "Endurecimiento monetario agresivo con caída moderada-alta en renta variable "
            "y aumento de correlación entre sectores."
        ),
        initial_drawdown=-0.18,
        return_shock=-0.10,
        volatility_multiplier=1.6,
        correlation_shift=0.40,
    ),
    "flash_crash": StressScenario(
        key="flash_crash",
        name="Flash Crash y Pánico de Liquidez",
        description=(
            "Choque súbito de liquidez con caída rápida, salto abrupto de volatilidad "
            "y máximo contagio de correlaciones."
        ),
        initial_drawdown=-0.15,
        return_shock=0.0,
        volatility_multiplier=2.2,
        correlation_shift=0.70,
    ),
}


@dataclass(frozen=True)
class StressImpact:
    median_delta_amount: float
    median_delta_pct: float
    var_95_delta: float
    cvar_95_delta: float
    loss_probability_delta: float
    stressed_volatility: float


@dataclass(frozen=True)
class StressTestOutput:
    scenario: StressScenario
    baseline_risk: RiskSummary
    stressed_risk: RiskSummary
    impact: StressImpact
    baseline_percentiles: list[PercentilePoint]
    stressed_percentiles: list[PercentilePoint]
    execution_time_ms: float


def apply_stress_to_moments(
    mean_daily: np.ndarray,
    cov_daily: np.ndarray,
    scenario: StressScenario,
) -> tuple[np.ndarray, np.ndarray]:
    """Aplica choque de retorno, multiplicador de volatilidad y contagio de correlaciones."""
    std = np.sqrt(np.maximum(np.diag(cov_daily), 1e-12))
    inv_std = 1.0 / std
    corr = cov_daily * np.outer(inv_std, inv_std)
    corr = np.clip(corr, -1.0, 1.0)
    np.fill_diagonal(corr, 1.0)

    lam = float(np.clip(scenario.correlation_shift, 0.0, 0.95))
    if corr.shape[0] > 1 and lam > 0.0:
        ones = np.ones_like(corr)
        stressed_corr = (1.0 - lam) * corr + lam * ones
        np.fill_diagonal(stressed_corr, 1.0)
    else:
        stressed_corr = corr

    vol_mult = max(float(scenario.volatility_multiplier), 0.1)
    stressed_std = std * vol_mult
    stressed_cov = stressed_corr * np.outer(stressed_std, stressed_std)
    stressed_cov = 0.5 * (stressed_cov + stressed_cov.T)

    # Ajuste de Itô/Jensen para que escalar la volatilidad no infle el retorno aritmético esperado
    ito_delta = 0.5 * (np.diag(stressed_cov) - np.diag(cov_daily))
    stressed_mean = mean_daily + (scenario.return_shock / 252.0) - ito_delta
    return stressed_mean, stressed_cov


def _simulate_from_moments(
    mean_daily: np.ndarray,
    cov_daily: np.ndarray,
    weights: np.ndarray,
    config: MonteCarloConfig,
    asset_initial_factors: np.ndarray,
    seed: int,
) -> tuple[RiskSummary, list[PercentilePoint]]:
    """Ejecuta simulación Monte Carlo vectorizada desde (μ_log, Σ) con factores de choque."""
    n_assets = mean_daily.shape[0]
    chol = _safe_cholesky(cov_daily)
    # mean_daily ya es la media de log-retornos (incluye el término de Itô)
    drift = mean_daily

    # Pesos efectivos normalizados post-choque inicial para volatilidad analítica coherente
    post_shock_exposure = weights * asset_initial_factors
    exposure_sum = float(np.sum(post_shock_exposure))
    effective_weights = post_shock_exposure / exposure_sum if exposure_sum > 0 else weights
    analytical_vol = float(
        np.sqrt(max(float(effective_weights @ cov_daily @ effective_weights), 0.0))
        * np.sqrt(252.0)
    )

    time_indices = _select_time_indices(config.horizon_days, config.max_timeline_points)
    n_time_pts = time_indices.size

    rng = np.random.default_rng(seed)
    total_sims = config.num_simulations
    chunk_size = max(2, min(config.chunk_size, total_sims))
    if chunk_size % 2 == 1 and chunk_size < total_sims:
        chunk_size += 1
    timeline_matrix = np.empty((total_sims, n_time_pts), dtype=np.float64)

    offset = 0
    while offset < total_sims:
        batch = min(chunk_size, total_sims - offset)
        z = _draw_standard_normals(
            rng, batch, config.horizon_days, n_assets, config.use_antithetic
        )
        daily_log_ret = drift + (z @ chol.T)
        cum_log_ret = np.cumsum(daily_log_ret, axis=1)

        asset_growth = np.empty((batch, config.horizon_days + 1, n_assets), dtype=np.float64)
        asset_growth[:, 0, :] = asset_initial_factors
        asset_growth[:, 1:, :] = asset_initial_factors * np.exp(cum_log_ret)

        portfolio_values = config.initial_capital * np.tensordot(
            asset_growth, weights, axes=([2], [0])
        )
        timeline_matrix[offset : offset + batch, :] = portfolio_values[:, time_indices]
        offset += batch

    final_values = timeline_matrix[:, -1]
    p5, p25, p50, p75, p95 = np.percentile(timeline_matrix, [5, 25, 50, 75, 95], axis=0)
    percentiles = [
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
    return risk, percentiles


def run_stress_test(
    log_returns: np.ndarray,
    weights: np.ndarray,
    tickers: list[str],
    scenario: StressScenario,
    config: MonteCarloConfig,
    precomputed_baseline: tuple[RiskSummary, list[PercentilePoint]] | None = None,
) -> StressTestOutput:
    """Compara escenario base vs. escenario de crisis usando Common Random Numbers."""
    t0 = time.perf_counter()

    if log_returns.ndim != 2 or log_returns.shape[0] < 2:
        raise ValueError("Se requieren al menos 2 observaciones históricas.")

    n_assets = len(tickers)
    w = np.asarray(weights, dtype=np.float64)
    w_sum = float(np.sum(w))
    if w_sum <= 0:
        raise ValueError("La suma de los pesos debe ser positiva.")
    w = w / w_sum

    mean_daily = np.mean(log_returns, axis=0)
    cov_daily = np.cov(log_returns, rowvar=False, ddof=1)
    if cov_daily.ndim == 0:
        cov_daily = np.array([[float(cov_daily)]], dtype=np.float64)

    # Semilla compartida CRN: si el usuario no fija seed, generamos una entropía fresca
    if config.seed is not None:
        shared_seed = int(config.seed)
    else:
        shared_seed = int(np.random.SeedSequence().entropy % (2**31 - 1))

    if precomputed_baseline is not None:
        baseline_risk, baseline_percentiles = precomputed_baseline
    else:
        base_factors = np.ones(n_assets, dtype=np.float64)
        baseline_risk, baseline_percentiles = _simulate_from_moments(
            mean_daily=mean_daily,
            cov_daily=cov_daily,
            weights=w,
            config=config,
            asset_initial_factors=base_factors,
            seed=shared_seed,
        )

    stressed_mean, stressed_cov = apply_stress_to_moments(mean_daily, cov_daily, scenario)
    stressed_factors = np.empty(n_assets, dtype=np.float64)
    for i, ticker in enumerate(tickers):
        if scenario.asset_shocks and ticker in scenario.asset_shocks:
            shock = float(scenario.asset_shocks[ticker])
        else:
            shock = float(scenario.initial_drawdown)
        stressed_factors[i] = max(0.05, 1.0 + shock)

    stressed_risk, stressed_percentiles = _simulate_from_moments(
        mean_daily=stressed_mean,
        cov_daily=stressed_cov,
        weights=w,
        config=config,
        asset_initial_factors=stressed_factors,
        seed=shared_seed,
    )

    median_delta_amount = round(
        stressed_risk.median_final_value - baseline_risk.median_final_value, 2
    )
    median_delta_pct = (
        round((median_delta_amount / baseline_risk.median_final_value) * 100.0, 2)
        if baseline_risk.median_final_value > 0
        else 0.0
    )
    impact = StressImpact(
        median_delta_amount=median_delta_amount,
        median_delta_pct=median_delta_pct,
        var_95_delta=round(stressed_risk.var_95 - baseline_risk.var_95, 6),
        cvar_95_delta=round(stressed_risk.cvar_95 - baseline_risk.cvar_95, 6),
        loss_probability_delta=round(
            stressed_risk.loss_probability - baseline_risk.loss_probability, 6
        ),
        stressed_volatility=stressed_risk.volatility,
    )

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return StressTestOutput(
        scenario=scenario,
        baseline_risk=baseline_risk,
        stressed_risk=stressed_risk,
        impact=impact,
        baseline_percentiles=baseline_percentiles,
        stressed_percentiles=stressed_percentiles,
        execution_time_ms=elapsed_ms,
    )
