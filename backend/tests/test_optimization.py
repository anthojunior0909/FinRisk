from collections.abc import Generator

import numpy as np
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.v1.optimization import get_optimization_service
from app.db.base import Base
from app.db.session import get_db
from app.engine.backtracking import BacktrackingConfig, run_backtracking_optimization
from app.engine.las_vegas import LasVegasConfig, run_las_vegas_optimization
from app.main import app
from app.services.optimization_service import OptimizationService
from tests.test_monte_carlo import DeterministicMultiAssetProvider


@pytest.fixture
def opt_client() -> Generator[TestClient, None, None]:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    service = OptimizationService(provider=DeterministicMultiAssetProvider())

    def override_get_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    def override_get_opt_service() -> OptimizationService:
        return service

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_optimization_service] = override_get_opt_service
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=engine)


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

    # Objetivo inalcanzable -> agota max_iterations y retorna success=False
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
    bt_data = bt_res.json()
    assert bt_data["algorithm_type"] == "backtracking"
    assert bt_data["pruned_branches"] > 0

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
    lv_data = lv_res.json()
    assert lv_data["success"] is True
    assert lv_data["iterations_used"] <= 1000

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
    cmp_data = cmp_res.json()
    assert cmp_data["summary"]["faster_algorithm"] in ("backtracking", "las_vegas")
    assert cmp_data["summary"]["speed_ratio"] >= 1.0
