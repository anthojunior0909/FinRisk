from collections.abc import Generator
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.api.v1.benchmarks import get_benchmark_service
from app.engine.monte_carlo import MonteCarloConfig
from app.engine.parallelism import benchmark_monte_carlo_scaling, run_parallel_monte_carlo
from app.main import app
from app.services.benchmark_service import BenchmarkService
from app.storage.local_store import LocalJSONStore
from tests.test_monte_carlo import DeterministicMultiAssetProvider


@pytest.fixture
def bench_client(tmp_path: Path) -> Generator[TestClient, None, None]:
    service = BenchmarkService(
        provider=DeterministicMultiAssetProvider(),
        store=LocalJSONStore(tmp_path),
    )
    app.dependency_overrides[get_benchmark_service] = lambda: service
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def test_parallel_monte_carlo_and_scaling_metrics() -> None:
    rng = np.random.default_rng(11)
    log_returns = rng.normal(loc=[0.0005, 0.0004], scale=[0.015, 0.012], size=(200, 2))
    weights = np.array([0.5, 0.5])
    cfg = MonteCarloConfig(num_simulations=4_000, horizon_days=126, initial_capital=10_000, seed=42)

    risk, elapsed = run_parallel_monte_carlo(log_returns, weights, cfg, num_workers=2)
    assert elapsed > 0
    assert risk.cvar_95 >= risk.var_95
    assert 0.0 <= risk.loss_probability <= 1.0

    bench = benchmark_monte_carlo_scaling(
        log_returns=log_returns,
        weights=weights,
        config=cfg,
        worker_counts=[1, 2],
        backend="threads",
    )
    assert len(bench.results) == 2
    assert bench.results[0].speedup == pytest.approx(1.0, rel=1e-3)
    assert bench.results[1].speedup > 0


def test_benchmarks_rest_endpoints(bench_client: TestClient) -> None:
    info_res = bench_client.get("/api/v1/benchmarks/system-info")
    assert info_res.status_code == 200
    assert info_res.json()["cpu_count"] >= 1

    run_res = bench_client.post(
        "/api/v1/benchmarks/run",
        json={
            "tickers": ["AAPL", "MSFT", "SPY"],
            "period": "1y",
            "num_simulations": 4000,
            "horizon_days": 126,
            "worker_counts": [1, 2],
            "backend": "threads",
            "step_size": 0.10,
            "max_iterations": 2000,
            "seed": 42,
        },
    )
    assert run_res.status_code == 201
    assert len(run_res.json()["scaling_results"]) == 2
    assert len(run_res.json()["algorithm_comparison"]) == 4
