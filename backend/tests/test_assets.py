from collections.abc import Generator
from datetime import date, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.api.v1.assets import get_asset_service
from app.main import app
from app.services.asset_service import AssetService
from app.services.market_data import (
    AssetMetadata,
    HistoricalBar,
    MarketDataProvider,
    TickerNotFoundError,
)
from app.storage.local_store import LocalJSONStore


class FakeMarketDataProvider(MarketDataProvider):
    """Proveedor determinista en memoria para probar cache-aside sin depender de red."""

    def __init__(self) -> None:
        self.history_calls: int = 0
        self.metadata_calls: int = 0

    def fetch_asset_metadata(self, ticker: str) -> AssetMetadata:
        self.metadata_calls += 1
        symbol = ticker.upper()
        if symbol == "INVALID":
            raise TickerNotFoundError(f"Ticker '{symbol}' no encontrado.")
        return AssetMetadata(
            ticker=symbol,
            name=f"{symbol} Corp.",
            asset_type="EQUITY",
            currency="USD",
            sector="Technology",
        )

    def fetch_historical_prices(
        self,
        ticker: str,
        start_date: date,
        end_date: date,
    ) -> list[HistoricalBar]:
        self.history_calls += 1
        symbol = ticker.upper()
        if symbol == "INVALID":
            raise TickerNotFoundError(f"Ticker '{symbol}' no encontrado.")

        bars: list[HistoricalBar] = []
        current = start_date
        price = 100.0
        step = 0
        while current <= end_date:
            if current.weekday() < 5:
                price = round(100.0 + step * 0.25 + (step % 5) * 0.4, 4)
                bars.append(
                    HistoricalBar(
                        price_date=current,
                        open=price - 0.5,
                        high=price + 1.0,
                        low=price - 1.0,
                        close=price,
                        adj_close=price,
                        volume=1_000_000 + step * 100,
                    )
                )
                step += 1
            current += timedelta(days=1)
        return bars


@pytest.fixture
def assets_test_env(
    tmp_path: Path,
) -> Generator[tuple[TestClient, FakeMarketDataProvider], None, None]:
    provider = FakeMarketDataProvider()
    service = AssetService(provider=provider, store=LocalJSONStore(tmp_path))

    app.dependency_overrides[get_asset_service] = lambda: service
    try:
        yield TestClient(app), provider
    finally:
        app.dependency_overrides.clear()


def test_popular_assets_endpoint(
    assets_test_env: tuple[TestClient, FakeMarketDataProvider],
) -> None:
    client, _ = assets_test_env
    res = client.get("/api/v1/assets/popular")
    assert res.status_code == 200
    items = res.json()
    assert len(items) >= 5
    assert any(item["ticker"] == "AAPL" for item in items)


def test_add_asset_and_cache_hit_behavior(
    assets_test_env: tuple[TestClient, FakeMarketDataProvider],
) -> None:
    client, provider = assets_test_env

    create_res = client.post("/api/v1/assets", json={"ticker": "aapl", "period": "1y"})
    assert create_res.status_code == 201
    created = create_res.json()
    assert created["ticker"] == "AAPL"
    assert created["cached_records"] > 200
    assert provider.history_calls == 1

    dup_res = client.post("/api/v1/assets", json={"ticker": "AAPL", "period": "1y"})
    assert dup_res.status_code == 200
    assert provider.history_calls == 1

    prices_res = client.get("/api/v1/assets/AAPL/prices?period=1y")
    assert prices_res.status_code == 200
    body = prices_res.json()
    assert body["cache_hit"] is True
    assert body["synced_rows"] == 0
    assert len(body["prices"]) > 200
    assert body["stats"]["trading_days"] == len(body["prices"])
    assert provider.history_calls == 1

    sub_res = client.get("/api/v1/assets/AAPL/prices?period=6mo")
    assert sub_res.status_code == 200
    assert sub_res.json()["cache_hit"] is True
    assert provider.history_calls == 1

    refresh_res = client.get("/api/v1/assets/AAPL/prices?period=1y&force_refresh=true")
    assert refresh_res.status_code == 200
    assert refresh_res.json()["cache_hit"] is False
    assert refresh_res.json()["synced_rows"] > 200
    assert provider.history_calls == 2

    expand_res = client.get("/api/v1/assets/AAPL/prices?period=2y")
    assert expand_res.status_code == 200
    assert expand_res.json()["cache_hit"] is False
    assert provider.history_calls == 3

    list_res = client.get("/api/v1/assets")
    assert list_res.status_code == 200
    assert len(list_res.json()) == 1

    del_res = client.delete("/api/v1/assets/AAPL")
    assert del_res.status_code == 204
    assert client.get("/api/v1/assets").json() == []


def test_invalid_ticker_returns_404(
    assets_test_env: tuple[TestClient, FakeMarketDataProvider],
) -> None:
    client, _ = assets_test_env
    res = client.post("/api/v1/assets", json={"ticker": "INVALID", "period": "1y"})
    assert res.status_code == 404
