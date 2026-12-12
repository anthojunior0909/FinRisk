from collections.abc import Generator

import numpy as np
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.v1.benchmarks import get_benchmark_service
from app.db.base import Base
from app.db.session import get_db
from app.engine.monte_carlo import MonteCarloConfig
from app.engine.parallelism import benchmark_monte_carlo_scaling, run_parallel_monte_carlo
from app.main import app
from app.services.benchmark_service import BenchmarkService
from tests.test_monte_carlo import DeterministicMultiAssetProvider


@pytest.fixture
def bench_client() -> Generator[TestClient, None, None]:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    service = BenchmarkService(provider=DeterministicMultiAssetProvider())

    def override_get_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    def override_get_bench_service() -> BenchmarkService:
        return service

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_benchmark_service] = override_get_bench_service
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=engine)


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
    assert bench.results[0].num_workers == 1
    assert bench.results[0].speedup == pytest.approx(1.0, rel=1e-3)
    assert bench.results[0].efficiency_pct == pytest.approx(100.0, rel=1e-2)
    assert bench.results[1].num_workers == 2
    assert bench.results[1].speedup > 0
    assert bench.results[1].throughput_per_sec > 0


def test_benchmarks_rest_endpoints(bench_client: TestClient) -> None:
    info_res = bench_client.get("/api/v1/benchmarks/system-info")
    assert info_res.status_code == 200
    info = info_res.json()
    assert info["cpu_count"] >= 1
    assert 1 in info["recommended_workers"]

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
    data = run_res.json()
    assert len(data["scaling_results"]) == 2
    assert len(data["algorithm_comparison"]) == 4
    assert data["max_speedup"] >= 1.0
