"""Búsqueda exacta de carteras óptimas mediante Backtracking con Branch-and-Bound."""

import math
import time
from dataclasses import dataclass
from typing import Literal

import numpy as np

OptimizationObjective = Literal["max_sharpe", "min_volatility", "max_return"]


@dataclass(frozen=True)
class BacktrackingConfig:
    step_size: float = 0.05
    min_weight_per_asset: float = 0.0
    max_weight_per_asset: float = 0.60
    risk_free_rate: float = 0.04
    objective: OptimizationObjective = "max_sharpe"
    max_volatility: float | None = None
    min_return: float | None = None
    max_nodes: int = 250_000
    max_frontier_points: int = 180


@dataclass(frozen=True)
class PortfolioPoint:
    expected_return: float
    volatility: float
    sharpe_ratio: float
    weights: dict[str, float]


@dataclass(frozen=True)
class BacktrackingOutput:
    best_portfolio: PortfolioPoint
    execution_time_ms: float
    nodes_visited: int
    valid_portfolios_evaluated: int
    pruned_branches: int
    search_exhausted: bool
    frontier_sample: list[PortfolioPoint]


def _objective_score(
    expected_return: float,
    volatility: float,
    sharpe_ratio: float,
    objective: OptimizationObjective,
) -> float:
    if objective == "max_sharpe":
        return sharpe_ratio
    if objective == "min_volatility":
        return -volatility
    return expected_return


def run_backtracking_optimization(
    mean_annual: np.ndarray,
    cov_annual: np.ndarray,
    tickers: list[str],
    config: BacktrackingConfig,
) -> BacktrackingOutput:
    """Ejecuta Backtracking con poda de factibilidad, ordenamiento heurístico y B&B espectral."""
    t0 = time.perf_counter()

    n_assets = len(tickers)
    if n_assets < 2:
        raise ValueError("Se requieren al menos 2 activos para optimizar una cartera.")
    if config.step_size <= 0 or config.step_size > 0.5:
        raise ValueError("step_size debe estar en el rango (0, 0.5].")

    total_units = round(1.0 / config.step_size)
    if total_units < 2:
        raise ValueError("step_size demasiado grande para dividir la cartera.")

    min_units = math.ceil(config.min_weight_per_asset * total_units - 1e-9)
    max_units = math.floor(config.max_weight_per_asset * total_units + 1e-9)

    if min_units > max_units:
        raise ValueError("min_weight_per_asset no puede superar a max_weight_per_asset.")
    if min_units * n_assets > total_units or max_units * n_assets < total_units:
        raise ValueError(
            f"Restricciones infactibles: con {n_assets} activos y pesos en "
            f"[{config.min_weight_per_asset:.2f}, {config.max_weight_per_asset:.2f}] "
            "no es posible sumar 1.0."
        )

    mu_orig = np.asarray(mean_annual, dtype=np.float64)
    cov_orig = np.asarray(cov_annual, dtype=np.float64)

    # Ordenamiento heurístico por Sharpe individual descendente para encontrar mejores cotas antes
    indiv_vol = np.sqrt(np.maximum(np.diag(cov_orig), 1e-12))
    indiv_sharpe = (mu_orig - config.risk_free_rate) / indiv_vol
    order = np.argsort(-indiv_sharpe)

    mu = mu_orig[order]
    cov = cov_orig[np.ix_(order, order)]
    ordered_tickers = [tickers[int(i)] for i in order]

    # Cota inferior espectral: para todo w, w^T Σ w >= λ_min * ||w||_2^2
    eigvals = np.linalg.eigvalsh(cov)
    lambda_min = max(0.0, float(eigvals[0]))

    # Cota superior del retorno máximo alcanzable desde cada sufijo (válida si min_units >= 0)
    non_negative_weights = min_units >= 0
    suffix_max_ret = np.zeros(n_assets, dtype=np.float64)
    suffix_max_ret[-1] = mu[-1]
    for i in range(n_assets - 2, -1, -1):
        suffix_max_ret[i] = max(mu[i], suffix_max_ret[i + 1])

    current_units = [0] * n_assets
    nodes_visited = 0
    valid_evaluated = 0
    pruned_branches = 0
    search_exhausted = True

    best_score = -1e18
    best_vol = float("inf")
    best_sharpe = -1e18
    best_point: PortfolioPoint | None = None
    all_valid_samples: list[PortfolioPoint] = []
    rng_sample = np.random.default_rng(42)
    inv_total = 1.0 / float(total_units)

    def evaluate_leaf() -> None:
        nonlocal valid_evaluated, best_score, best_vol, best_sharpe, best_point
        w = np.array(current_units, dtype=np.float64) * inv_total
        port_ret = float(w @ mu)
        port_vol = float(np.sqrt(max(float(w @ cov @ w), 0.0)))
        port_sharpe = (
            float((port_ret - config.risk_free_rate) / port_vol) if port_vol > 1e-12 else 0.0
        )

        if config.max_volatility is not None and port_vol > config.max_volatility + 1e-9:
            return
        if config.min_return is not None and port_ret < config.min_return - 1e-9:
            return

        valid_evaluated += 1
        ordered_map = {ordered_tickers[i]: round(float(w[i]), 4) for i in range(n_assets)}
        point = PortfolioPoint(
            expected_return=round(port_ret, 6),
            volatility=round(port_vol, 6),
            sharpe_ratio=round(port_sharpe, 4),
            weights={t: ordered_map[t] for t in tickers},
        )

        score = _objective_score(port_ret, port_vol, port_sharpe, config.objective)
        if score > best_score:
            best_score = score
            best_vol = port_vol
            best_sharpe = port_sharpe
            best_point = point

        if len(all_valid_samples) < config.max_frontier_points:
            all_valid_samples.append(point)
        else:
            replace_idx = int(rng_sample.integers(0, valid_evaluated))
            if replace_idx < config.max_frontier_points:
                all_valid_samples[replace_idx] = point

    def dfs(idx: int, remaining: int, partial_ret: float, partial_w_sq: float) -> None:
        nonlocal nodes_visited, pruned_branches, search_exhausted
        if nodes_visited >= config.max_nodes:
            search_exhausted = False
            return
        nodes_visited += 1

        if idx == n_assets - 1:
            if min_units <= remaining <= max_units:
                current_units[idx] = remaining
                evaluate_leaf()
            else:
                pruned_branches += 1
            return

        rem_assets = n_assets - 1 - idx
        raw_low = min_units
        raw_high = min(max_units, remaining) if non_negative_weights else max_units
        low = max(min_units, remaining - rem_assets * max_units)
        high = min(max_units, remaining - rem_assets * min_units)

        if low > high:
            pruned_branches += max(1, raw_high - raw_low + 1)
            return

        if low > raw_low:
            pruned_branches += low - raw_low
        if raw_high > high:
            pruned_branches += raw_high - high

        # Recorrer en orden descendente de unidades favorece los activos de mayor Sharpe primero
        unit_range = (
            range(high, low - 1, -1)
            if config.objective != "min_volatility"
            else range(low, high + 1)
        )

        for units in unit_range:
            w_i = units * inv_total
            next_ret = partial_ret + w_i * float(mu[idx])
            next_w_sq = partial_w_sq + w_i * w_i
            rem_after = remaining - units
            rem_w = rem_after * inv_total

            # Cota inferior espectral de volatilidad por Cauchy-Schwarz
            min_norm_sq = next_w_sq + (rem_w * rem_w) / float(rem_assets)
            vol_lb = math.sqrt(lambda_min * min_norm_sq)

            if config.max_volatility is not None and vol_lb > config.max_volatility + 1e-9:
                pruned_branches += 1
                continue

            if config.objective == "min_volatility" and best_vol < float("inf"):
                if vol_lb > best_vol + 1e-9:
                    pruned_branches += 1
                    continue

            if non_negative_weights:
                max_possible_ret = next_ret + rem_w * float(suffix_max_ret[idx + 1])
                if config.min_return is not None and max_possible_ret < config.min_return - 1e-9:
                    pruned_branches += 1
                    continue
                if (
                    config.objective == "max_return"
                    and best_score > -1e17
                    and max_possible_ret < best_score - 1e-9
                ):
                    pruned_branches += 1
                    continue
                if config.objective == "max_sharpe" and best_sharpe > 1e-9:
                    excess_ub = max_possible_ret - config.risk_free_rate
                    if excess_ub <= 0.0:
                        pruned_branches += 1
                        continue
                    if vol_lb > 1e-12 and (excess_ub / vol_lb) < best_sharpe - 1e-9:
                        pruned_branches += 1
                        continue

            current_units[idx] = units
            dfs(idx + 1, rem_after, next_ret, next_w_sq)
            if not search_exhausted:
                return

    dfs(0, total_units, 0.0, 0.0)

    if best_point is None:
        raise ValueError(
            "Ninguna cartera discreta cumplió las restricciones especificadas "
            "(volatilidad máxima / retorno mínimo)."
        )

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return BacktrackingOutput(
        best_portfolio=best_point,
        execution_time_ms=elapsed_ms,
        nodes_visited=nodes_visited,
        valid_portfolios_evaluated=valid_evaluated,
        pruned_branches=pruned_branches,
        search_exhausted=search_exhausted,
        frontier_sample=all_valid_samples,
    )
