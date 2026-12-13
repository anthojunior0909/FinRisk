"""Búsqueda probabilística Las Vegas con muestreo uniforme Hit-and-Run MCMC en politopos."""

import time
from dataclasses import dataclass

import numpy as np

from app.engine.backtracking import PortfolioPoint


@dataclass(frozen=True)
class LasVegasConfig:
    target_sharpe: float = 1.0
    max_iterations: int = 50_000
    min_weight_per_asset: float = 0.0
    max_weight_per_asset: float = 0.60
    risk_free_rate: float = 0.04
    max_volatility: float | None = None
    min_return: float | None = None
    seed: int | None = None
    max_frontier_points: int = 180


@dataclass(frozen=True)
class ConvergencePoint:
    iteration: int
    best_sharpe: float


@dataclass(frozen=True)
class LasVegasOutput:
    success: bool
    best_portfolio: PortfolioPoint
    iterations_used: int
    execution_time_ms: float
    convergence_history: list[ConvergencePoint]
    frontier_sample: list[PortfolioPoint]


def _hit_and_run_step(
    rng: np.random.Generator,
    current: np.ndarray,
    min_w: float,
    max_w: float,
) -> np.ndarray:
    """Ejecuta un paso Hit-and-Run uniforme sobre {w in [min_w, max_w]^N : sum(w) = 1}."""
    n = current.size
    d = rng.standard_normal(n)
    d -= float(np.mean(d))
    norm = float(np.linalg.norm(d))
    if norm <= 1e-12:
        return current
    d /= norm

    t_min = -float("inf")
    t_max = float("inf")
    for i in range(n):
        di = float(d[i])
        if abs(di) <= 1e-15:
            continue
        low_i = (min_w - float(current[i])) / di
        high_i = (max_w - float(current[i])) / di
        if di > 0.0:
            if low_i > t_min:
                t_min = low_i
            if high_i < t_max:
                t_max = high_i
        else:
            if high_i > t_min:
                t_min = high_i
            if low_i < t_max:
                t_max = low_i

    if not (np.isfinite(t_min) and np.isfinite(t_max)) or t_max <= t_min:
        return current

    step = float(rng.uniform(t_min, t_max))
    nxt = current + step * d
    nxt = np.clip(nxt, min_w, max_w)
    total = float(np.sum(nxt))
    return nxt / total if total > 0 else current


def _sample_bounded_weights(
    rng: np.random.Generator,
    n_assets: int,
    min_w: float,
    max_w: float,
    state: np.ndarray | None = None,
) -> np.ndarray:
    """Muestrea uniformemente sobre el símplex acotado [min_w, max_w]^N sin sesgo de frontera."""
    if abs(max_w - min_w) <= 1e-12 or abs(1.0 - n_assets * min_w) <= 1e-12:
        return np.full(n_assets, 1.0 / n_assets, dtype=np.float64)

    current = (
        state
        if state is not None
        else np.full(n_assets, 1.0 / n_assets, dtype=np.float64)
    )
    # 2 pasos de adelgazamiento (thinning) por muestra para baja autocorrelación
    current = _hit_and_run_step(rng, current, min_w, max_w)
    current = _hit_and_run_step(rng, current, min_w, max_w)
    return current


def run_las_vegas_optimization(
    mean_annual: np.ndarray,
    cov_annual: np.ndarray,
    tickers: list[str],
    config: LasVegasConfig,
) -> LasVegasOutput:
    """Ejecuta Las Vegas con muestreo uniforme Hit-and-Run hasta hallar cartera verificada."""
    t0 = time.perf_counter()

    n_assets = len(tickers)
    if n_assets < 2:
        raise ValueError("Se requieren al menos 2 activos para optimizar una cartera.")
    if config.min_weight_per_asset > config.max_weight_per_asset:
        raise ValueError("min_weight_per_asset no puede superar a max_weight_per_asset.")
    if (
        config.min_weight_per_asset * n_assets > 1.0 + 1e-9
        or config.max_weight_per_asset * n_assets < 1.0 - 1e-9
    ):
        raise ValueError(
            f"Restricciones infactibles: con {n_assets} activos y pesos en "
            f"[{config.min_weight_per_asset:.2f}, {config.max_weight_per_asset:.2f}] "
            "no es posible sumar 1.0."
        )

    mu = np.asarray(mean_annual, dtype=np.float64)
    cov = np.asarray(cov_annual, dtype=np.float64)
    rng = np.random.default_rng(config.seed)

    # Burn-in breve de Hit-and-Run para estacionariedad uniforme en el politopo
    chain_state = np.full(n_assets, 1.0 / n_assets, dtype=np.float64)
    for _ in range(15):
        chain_state = _hit_and_run_step(
            rng, chain_state, config.min_weight_per_asset, config.max_weight_per_asset
        )

    success = False
    best_sharpe = -1e18
    best_point: PortfolioPoint | None = None
    convergence_history: list[ConvergencePoint] = []
    frontier_sample: list[PortfolioPoint] = []
    valid_seen = 0
    iterations_used = 0

    for iteration in range(1, config.max_iterations + 1):
        iterations_used = iteration
        chain_state = _sample_bounded_weights(
            rng,
            n_assets,
            config.min_weight_per_asset,
            config.max_weight_per_asset,
            state=chain_state,
        )
        w = chain_state
        port_ret = float(w @ mu)
        port_vol = float(np.sqrt(max(float(w @ cov @ w), 0.0)))
        port_sharpe = (
            float((port_ret - config.risk_free_rate) / port_vol) if port_vol > 1e-12 else 0.0
        )

        meets_vol = config.max_volatility is None or port_vol <= config.max_volatility + 1e-9
        meets_ret = config.min_return is None or port_ret >= config.min_return - 1e-9
        if not (meets_vol and meets_ret):
            continue

        valid_seen += 1
        point = PortfolioPoint(
            expected_return=round(port_ret, 6),
            volatility=round(port_vol, 6),
            sharpe_ratio=round(port_sharpe, 4),
            weights={tickers[i]: round(float(w[i]), 4) for i in range(n_assets)},
        )

        if len(frontier_sample) < config.max_frontier_points:
            frontier_sample.append(point)
        else:
            replace_idx = int(rng.integers(0, valid_seen))
            if replace_idx < config.max_frontier_points:
                frontier_sample[replace_idx] = point

        if port_sharpe > best_sharpe:
            best_sharpe = port_sharpe
            best_point = point
            convergence_history.append(
                ConvergencePoint(iteration=iteration, best_sharpe=round(port_sharpe, 4))
            )

        if port_sharpe >= config.target_sharpe:
            success = True
            best_point = point
            break

    if best_point is None:
        raise ValueError(
            "Ninguna cartera aleatoria cumplió las restricciones de "
            "volatilidad máxima / retorno mínimo."
        )

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return LasVegasOutput(
        success=success,
        best_portfolio=best_point,
        iterations_used=iterations_used,
        execution_time_ms=elapsed_ms,
        convergence_history=convergence_history,
        frontier_sample=frontier_sample,
    )
