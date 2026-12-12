from collections.abc import Generator
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.api.v1.optimization import get_optimization_service
from app.engine.backtracking import BacktrackingConfig, run_backtracking_optimization
from app.engine.las_vegas import LasVegasConfig, run_las_vegas_optimization
from app.main import app
from app.services.optimization_service import OptimizationService
from app.storage.local_store import LocalJSONStore
from tests.test_monte_carlo import DeterministicMultiAssetProvider


@pytest.fixture
def opt_client(tmp_path: Path) -> Generator[TestClient, None, None]:
    service = OptimizationService(
        provider=DeterministicMultiAssetProvider(),
        store=LocalJSONStore(tmp_path),
    )
    app.dependency_overrides[get_optimization_service] = lambda: service
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def test_backtracking_exact_and_pruning() -> None:
    tickers = ["A", "B", "C"]
    mean_annual = np.array([0.18, 0.12, 0.08], dtype=np.float64)
    cov_annual = np.array(
        [
            [0.09, 0.015, 0.005],
            [0.015, 0.04, 0.008],
            [0.005, 0.008, 0.0225],
        ],
        dtype=np.float64,
    )

    cfg = BacktrackingConfig(
        step_size=0.05,
        min_weight_per_asset=0.05,
        max_weight_per_asset=0.60,
        risk_free_rate=0.04,
        objective="max_sharpe",
    )
    out = run_backtracking_optimization(mean_annual, cov_annual, tickers, cfg)

    assert out.search_exhausted is True
    assert out.pruned_branches > 0
    assert out.valid_portfolios_evaluated > 0
    assert sum(out.best_portfolio.weights.values()) == pytest.approx(1.0, abs=1e-3)
    for w in out.best_portfolio.weights.values():
        assert 0.05 - 1e-6 <= w <= 0.60 + 1e-6
    for sample in out.frontier_sample:
        assert out.best_portfolio.sharpe_ratio >= sample.sharpe_ratio - 1e-4


def test_las_vegas_early_stop_reproducibility_and_unreachable_target() -> None:
    tickers = ["A", "B", "C"]
    mean_annual = np.array([0.18, 0.12, 0.08], dtype=np.float64)
    cov_annual = np.array(
        [
            [0.09, 0.015, 0.005],
            [0.015, 0.04, 0.008],
            [0.005, 0.008, 0.0225],
        ],
        dtype=np.float64,
    )

    cfg_ok = LasVegasConfig(
        target_sharpe=0.50,
        max_iterations=5_000,
        min_weight_per_asset=0.05,
        max_weight_per_asset=0.60,
        risk_free_rate=0.04,
        seed=42,
    )
    out1 = run_las_vegas_optimization(mean_annual, cov_annual, tickers, cfg_ok)
    out2 = run_las_vegas_optimization(mean_annual, cov_annual, tickers, cfg_ok)

    assert out1.success is True
    assert out1.iterations_used < 5_000
    assert out1.best_portfolio.sharpe_ratio >= 0.50
    assert out1.best_portfolio == out2.best_portfolio
    assert out1.iterations_used == out2.iterations_used

    cfg_impossible = LasVegasConfig(
        target_sharpe=99.0,
        max_iterations=300,
        min_weight_per_asset=0.0,
        max_weight_per_asset=0.60,
        seed=7,
    )
    out_fail = run_las_vegas_optimization(mean_annual, cov_annual, tickers, cfg_impossible)
    assert out_fail.success is False
    assert out_fail.iterations_used == 300
    assert sum(out_fail.best_portfolio.weights.values()) == pytest.approx(1.0, abs=1e-3)


def test_optimization_rest_endpoints_and_compare(opt_client: TestClient) -> None:
    bt_res = opt_client.post(
        "/api/v1/optimization/backtracking",
        json={
            "tickers": ["AAPL", "MSFT", "GOOGL"],
            "period": "1y",
            "step_size": 0.10,
            "max_weight_per_asset": 0.60,
        },
    )
    assert bt_res.status_code == 201
    assert bt_res.json()["pruned_branches"] > 0

    lv_res = opt_client.post(
        "/api/v1/optimization/las-vegas",
        json={
            "tickers": ["AAPL", "MSFT", "GOOGL"],
            "period": "1y",
            "target_sharpe": -1.0,
            "max_iterations": 1000,
            "seed": 11,
        },
    )
    assert lv_res.status_code == 201
    assert lv_res.json()["success"] is True

    cmp_res = opt_client.post(
        "/api/v1/optimization/compare",
        json={
            "tickers": ["AAPL", "MSFT", "GOOGL"],
            "period": "1y",
            "step_size": 0.10,
            "max_iterations": 2000,
            "seed": 42,
        },
    )
    assert cmp_res.status_code == 200
    assert cmp_res.json()["summary"]["speed_ratio"] >= 1.0
