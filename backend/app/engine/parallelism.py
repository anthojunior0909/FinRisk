"""Herramientas de benchmarking y ejecución paralela (ThreadPoolExecutor y ProcessPoolExecutor)."""

import os
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from dataclasses import dataclass
from typing import Literal

import numpy as np

from app.engine.monte_carlo import MonteCarloConfig, _draw_standard_normals, _safe_cholesky
from app.engine.risk_metrics import RiskSummary, compute_risk_metrics

ExecutionBackend = Literal["threads", "processes"]


@dataclass(frozen=True)
class BenchmarkResult:
    algorithm: str
    num_workers: int
    execution_time_ms: float
    speedup: float
    efficiency_pct: float = 100.0
    throughput_per_sec: float = 0.0
    details: str | None = None


@dataclass(frozen=True)
class ParallelMonteCarloOutput:
    results: list[BenchmarkResult]
    best_num_workers: int
    max_speedup: float
    backend: ExecutionBackend
    num_simulations: int
    horizon_days: int
    risk: RiskSummary
    seq_risk: RiskSummary
    best_risk: RiskSummary


def get_recommended_worker_counts(cpu_count: int | None = None) -> list[int]:
    """Devuelve lista progresiva de workers [1, 2, 4, ...] acotada al número de núcleos CPU."""
    cores = max(1, cpu_count or (os.cpu_count() or 1))
    candidates = [1]
    p = 2
    while p < cores and p <= 8:
        candidates.append(p)
        p *= 2
    if cores > 1 and cores not in candidates and cores <= 16:
        candidates.append(cores)
    return candidates


def _run_mc_worker(
    args: tuple[
        int,
        int,
        np.ndarray,
        np.ndarray,
        np.ndarray,
        float,
        int,
        bool,
        np.random.SeedSequence,
    ],
) -> np.ndarray:
    """Worker top-level (serializable para multiprocessing) que simula un lote."""
    (
        batch_sims,
        horizon_days,
        drift,
        chol,
        weights,
        initial_capital,
        chunk_size,
        use_antithetic,
        seed_seq,
    ) = args
    n_assets = drift.shape[0]
    rng = np.random.default_rng(seed_seq)

    final_values = np.empty(batch_sims, dtype=np.float64)
    offset = 0
    step = max(2, min(chunk_size, batch_sims))
    if step % 2 == 1 and step < batch_sims:
        step += 1

    while offset < batch_sims:
        n = min(step, batch_sims - offset)
        z = _draw_standard_normals(rng, n, horizon_days, n_assets, use_antithetic)
        daily_log_ret = drift + (z @ chol.T)
        cum_final_ret = np.sum(daily_log_ret, axis=1)
        asset_final_growth = np.exp(cum_final_ret)
        final_values[offset : offset + n] = initial_capital * (asset_final_growth @ weights)
        offset += n

    return final_values


def run_parallel_monte_carlo(
    log_returns: np.ndarray,
    weights: np.ndarray,
    config: MonteCarloConfig,
    num_workers: int = 1,
    backend: ExecutionBackend = "threads",
) -> tuple[RiskSummary, float]:
    """Ejecuta Monte Carlo distribuido en `num_workers` y devuelve (RiskSummary, elapsed_ms)."""
    if num_workers < 1:
        raise ValueError("num_workers debe ser al menos 1.")

    t0 = time.perf_counter()

    w = np.asarray(weights, dtype=np.float64)
    w_sum = float(np.sum(w))
    if w_sum <= 0:
        raise ValueError("La suma de los pesos debe ser positiva.")
    w = w / w_sum

    # La media de log-retornos ya corresponde al drift de Itô
    drift = np.mean(log_returns, axis=0)
    cov_daily = np.cov(log_returns, rowvar=False, ddof=1)
    if cov_daily.ndim == 0:
        cov_daily = np.array([[float(cov_daily)]], dtype=np.float64)

    chol = _safe_cholesky(cov_daily)
    analytical_vol = float(np.sqrt(max(float(w @ cov_daily @ w), 0.0)) * np.sqrt(252.0))

    workers = int(num_workers)
    base_seed_seq = np.random.SeedSequence(config.seed)
    child_seeds = base_seed_seq.spawn(workers)

    base_chunk = config.num_simulations // workers
    remainder = config.num_simulations % workers
    tasks = []
    for i in range(workers):
        count = base_chunk + (1 if i < remainder else 0)
        if count > 0:
            tasks.append(
                (
                    count,
                    config.horizon_days,
                    drift,
                    chol,
                    w,
                    config.initial_capital,
                    config.chunk_size,
                    config.use_antithetic,
                    child_seeds[i],
                )
            )

    if workers == 1:
        parts = [_run_mc_worker(tasks[0])]
    elif backend == "processes":
        with ProcessPoolExecutor(max_workers=workers) as executor:
            parts = list(executor.map(_run_mc_worker, tasks))
    else:
        with ThreadPoolExecutor(max_workers=workers) as executor:
            parts = list(executor.map(_run_mc_worker, tasks))

    final_values = np.concatenate(parts)
    risk = compute_risk_metrics(
        final_values=final_values,
        initial_capital=config.initial_capital,
        horizon_days=config.horizon_days,
        risk_free_rate=config.risk_free_rate,
        analytical_volatility=analytical_vol,
    )
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return risk, elapsed_ms


def benchmark_monte_carlo_scaling(
    log_returns: np.ndarray,
    weights: np.ndarray,
    config: MonteCarloConfig,
    worker_counts: list[int] | None = None,
    backend: ExecutionBackend = "threads",
) -> ParallelMonteCarloOutput:
    """Mide tiempo, Speedup (T1/Tp), Eficiencia (Sp/p) y Throughput al escalar workers."""
    raw_counts = worker_counts if worker_counts is not None else get_recommended_worker_counts()
    if any(p < 1 for p in raw_counts):
        raise ValueError("Todos los valores de worker_counts deben ser enteros >= 1.")
    counts = sorted({1, *raw_counts})

    # Warm-up ligero para estabilizar cachés de NumPy/BLAS antes de medir T1
    warmup_cfg = MonteCarloConfig(
        num_simulations=min(200, config.num_simulations),
        horizon_days=min(20, config.horizon_days),
        initial_capital=config.initial_capital,
        risk_free_rate=config.risk_free_rate,
        seed=config.seed,
        use_antithetic=config.use_antithetic,
    )
    run_parallel_monte_carlo(log_returns, weights, warmup_cfg, num_workers=1, backend="threads")

    results: list[BenchmarkResult] = []
    risk_by_workers: dict[int, RiskSummary] = {}
    t1_ms: float | None = None

    for p in counts:
        risk, elapsed_ms = run_parallel_monte_carlo(
            log_returns=log_returns,
            weights=weights,
            config=config,
            num_workers=p,
            backend=backend,
        )
        risk_by_workers[p] = risk
        if p == 1:
            t1_ms = max(elapsed_ms, 0.01)

        ref_t1 = t1_ms if t1_ms is not None else max(elapsed_ms, 0.01)
        speedup = round(ref_t1 / max(elapsed_ms, 0.01), 3)
        efficiency_pct = round((speedup / p) * 100.0, 1)
        throughput = round(config.num_simulations / (max(elapsed_ms, 0.01) / 1000.0), 1)

        results.append(
            BenchmarkResult(
                algorithm=f"monte_carlo_{backend}",
                num_workers=p,
                execution_time_ms=elapsed_ms,
                speedup=speedup,
                efficiency_pct=efficiency_pct,
                throughput_per_sec=throughput,
            )
        )

    best = min(results, key=lambda r: r.execution_time_ms)
    return ParallelMonteCarloOutput(
        results=results,
        best_num_workers=best.num_workers,
        max_speedup=best.speedup,
        backend=backend,
        num_simulations=config.num_simulations,
        horizon_days=config.horizon_days,
        risk=risk_by_workers[best.num_workers],
        seq_risk=risk_by_workers[1],
        best_risk=risk_by_workers[best.num_workers],
    )
