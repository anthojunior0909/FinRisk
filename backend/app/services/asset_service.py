"""Servicio de gestión de activos y caché local de precios históricos en JSON."""

from datetime import UTC, date, datetime, timedelta

import numpy as np

from app.core.config import settings
from app.schemas.asset import (
    AssetHistoryResponse,
    AssetResponse,
    AssetStats,
    HistoricalPricePoint,
    HistoryPeriod,
    PopularAssetResponse,
)
from app.services.market_data import (
    HistoricalBar,
    MarketDataProvider,
    TickerNotFoundError,
    default_market_data_provider,
)
from app.storage.local_store import LocalJSONStore

PERIOD_TO_DAYS: dict[HistoryPeriod, int] = {
    "6mo": 182,
    "1y": 365,
    "2y": 730,
    "5y": 1825,
}

POPULAR_ASSETS: list[PopularAssetResponse] = [
    PopularAssetResponse(
        ticker="AAPL", name="Apple Inc.", asset_type="EQUITY", category="Tecnología"
    ),
    PopularAssetResponse(
        ticker="MSFT", name="Microsoft Corp.", asset_type="EQUITY", category="Tecnología"
    ),
    PopularAssetResponse(
        ticker="GOOGL", name="Alphabet Inc.", asset_type="EQUITY", category="Tecnología"
    ),
    PopularAssetResponse(
        ticker="NVDA", name="NVIDIA Corp.", asset_type="EQUITY", category="Tecnología"
    ),
    PopularAssetResponse(
        ticker="AMZN", name="Amazon.com Inc.", asset_type="EQUITY", category="Consumo / Cloud"
    ),
    PopularAssetResponse(
        ticker="SPY", name="SPDR S&P 500 ETF", asset_type="ETF", category="Índice EE.UU."
    ),
    PopularAssetResponse(
        ticker="QQQ", name="Invesco QQQ Trust", asset_type="ETF", category="Índice Nasdaq"
    ),
    PopularAssetResponse(
        ticker="GLD", name="SPDR Gold Shares", asset_type="ETF", category="Materias Primas"
    ),
    PopularAssetResponse(
        ticker="BTC-USD", name="Bitcoin USD", asset_type="CRYPTOCURRENCY", category="Cripto"
    ),
    PopularAssetResponse(
        ticker="ETH-USD", name="Ethereum USD", asset_type="CRYPTOCURRENCY", category="Cripto"
    ),
]


def resolve_date_range(
    period: HistoryPeriod,
    start_date: date | None,
    end_date: date | None,
) -> tuple[date, date]:
    resolved_end = end_date or date.today()
    if start_date is not None:
        resolved_start = start_date
    else:
        resolved_start = resolved_end - timedelta(days=PERIOD_TO_DAYS[period])
    if resolved_start > resolved_end:
        raise ValueError("start_date no puede ser posterior a end_date.")
    return resolved_start, resolved_end


def _to_asset_response(raw: dict) -> AssetResponse:
    return AssetResponse(
        id=int(raw["id"]),
        ticker=raw["ticker"],
        name=raw["name"],
        asset_type=raw.get("asset_type", "EQUITY"),
        currency=raw.get("currency", "USD"),
        sector=raw.get("sector"),
        last_synced_at=(
            datetime.fromisoformat(raw["last_synced_at"]) if raw.get("last_synced_at") else None
        ),
        created_at=datetime.fromisoformat(raw["created_at"]),
        cached_records=int(raw.get("cached_records", 0)),
        first_price_date=(
            date.fromisoformat(raw["first_price_date"]) if raw.get("first_price_date") else None
        ),
        last_price_date=(
            date.fromisoformat(raw["last_price_date"]) if raw.get("last_price_date") else None
        ),
    )


def _bars_to_dicts(bars: list[HistoricalBar]) -> list[dict]:
    return [
        {
            "price_date": bar.price_date.isoformat(),
            "open": round(bar.open, 6),
            "high": round(bar.high, 6),
            "low": round(bar.low, 6),
            "close": round(bar.close, 6),
            "adj_close": round(bar.adj_close, 6),
            "volume": int(bar.volume),
        }
        for bar in bars
    ]


def _compute_stats(prices: list[HistoricalPricePoint]) -> AssetStats:
    closes = np.array([p.adj_close for p in prices], dtype=np.float64)
    latest_close = float(closes[-1])
    min_close = float(np.min(closes))
    max_close = float(np.max(closes))

    if len(closes) >= 2 and closes[0] > 0:
        period_return_pct = float(((closes[-1] / closes[0]) - 1.0) * 100.0)
        valid_mask = (closes[:-1] > 0) & (closes[1:] > 0)
        if np.any(valid_mask):
            log_returns = np.log(closes[1:][valid_mask] / closes[:-1][valid_mask])
            annualized_vol_pct = (
                float(np.std(log_returns, ddof=1) * np.sqrt(252) * 100.0)
                if len(log_returns) > 1
                else 0.0
            )
        else:
            annualized_vol_pct = 0.0
    else:
        period_return_pct = 0.0
        annualized_vol_pct = 0.0

    return AssetStats(
        latest_close=round(latest_close, 4),
        period_return_pct=round(period_return_pct, 2),
        annualized_volatility_pct=round(annualized_vol_pct, 2),
        min_close=round(min_close, 4),
        max_close=round(max_close, 4),
        trading_days=len(prices),
    )


def _cache_covers_range(
    asset: dict,
    start_date: date,
    end_date: date,
    in_range_rows: list[dict] | None = None,
) -> bool:
    count = int(asset.get("cached_records", 0))
    first_str = asset.get("first_price_date")
    last_str = asset.get("last_price_date")
    if count == 0 or not first_str or not last_str:
        return False

    min_cached = date.fromisoformat(first_str)
    max_cached = date.fromisoformat(last_str)
    covers_start = min_cached <= (start_date + timedelta(days=7))

    today_utc = datetime.now(UTC).date()
    last_sync_str = asset.get("last_synced_at")
    synced_today = False
    if last_sync_str:
        synced_today = datetime.fromisoformat(last_sync_str).date() >= today_utc

    covers_end = (max_cached >= (end_date - timedelta(days=4))) or (
        synced_today and end_date >= today_utc
    )
    if not (covers_start and covers_end):
        return False

    if in_range_rows is not None:
        if not in_range_rows:
            return False
        range_first = date.fromisoformat(in_range_rows[0]["price_date"])
        range_last = date.fromisoformat(in_range_rows[-1]["price_date"])
        if range_first > (start_date + timedelta(days=7)):
            return False
        if not (
            range_last >= (end_date - timedelta(days=7))
            or (synced_today and end_date >= today_utc)
        ):
            return False

    return True


class AssetService:
    """Orquestador CRUD y cache-aside sobre almacenamiento local JSON."""

    def __init__(
        self,
        provider: MarketDataProvider = default_market_data_provider,
        store: LocalJSONStore | None = None,
    ) -> None:
        self.provider = provider
        self.store = store or LocalJSONStore(settings.data_path)

    def list_assets(self) -> list[AssetResponse]:
        return [_to_asset_response(item) for item in self.store.list_assets()]

    def get_popular_assets(self) -> list[PopularAssetResponse]:
        return POPULAR_ASSETS

    def create_or_get_asset(
        self,
        ticker: str,
        initial_period: HistoryPeriod = "1y",
    ) -> tuple[AssetResponse, bool]:
        symbol = ticker.strip().upper()
        existing = self.store.get_asset(symbol)
        if existing is not None:
            return _to_asset_response(existing), False

        start_dt, end_dt = resolve_date_range(initial_period, None, None)
        bars = self.provider.fetch_historical_prices(symbol, start_dt, end_dt)
        metadata = self.provider.fetch_asset_metadata(symbol)

        self.store.upsert_asset(
            {
                "ticker": metadata.ticker,
                "name": metadata.name,
                "asset_type": metadata.asset_type,
                "currency": metadata.currency,
                "sector": metadata.sector,
                "last_synced_at": datetime.now(UTC).replace(tzinfo=None).isoformat(),
            }
        )
        self.store.upsert_prices(metadata.ticker, _bars_to_dicts(bars))
        saved = self.store.get_asset(metadata.ticker)
        assert saved is not None
        return _to_asset_response(saved), True

    def get_asset_history(
        self,
        ticker: str,
        period: HistoryPeriod = "1y",
        start_date: date | None = None,
        end_date: date | None = None,
        force_refresh: bool = False,
    ) -> AssetHistoryResponse:
        symbol = ticker.strip().upper()
        resolved_start, resolved_end = resolve_date_range(period, start_date, end_date)

        asset = self.store.get_asset(symbol)
        cache_hit = False
        synced_rows = 0

        if asset is None:
            bars = self.provider.fetch_historical_prices(symbol, resolved_start, resolved_end)
            metadata = self.provider.fetch_asset_metadata(symbol)
            self.store.upsert_asset(
                {
                    "ticker": metadata.ticker,
                    "name": metadata.name,
                    "asset_type": metadata.asset_type,
                    "currency": metadata.currency,
                    "sector": metadata.sector,
                    "last_synced_at": datetime.now(UTC).replace(tzinfo=None).isoformat(),
                }
            )
            synced_rows = self.store.upsert_prices(metadata.ticker, _bars_to_dicts(bars))
            asset = self.store.get_asset(metadata.ticker)
        else:
            cached_slice = (
                self.store.get_prices(symbol, start_date=resolved_start, end_date=resolved_end)
                if not force_refresh
                else None
            )
            if not force_refresh and _cache_covers_range(
                asset, resolved_start, resolved_end, in_range_rows=cached_slice
            ):
                cache_hit = True
            else:
                bars = self.provider.fetch_historical_prices(symbol, resolved_start, resolved_end)
                synced_rows = self.store.upsert_prices(symbol, _bars_to_dicts(bars))
                self.store.upsert_asset(
                    {
                        "ticker": symbol,
                        "name": asset["name"],
                        "last_synced_at": datetime.now(UTC).replace(tzinfo=None).isoformat(),
                    }
                )
                asset = self.store.get_asset(symbol)

        assert asset is not None
        price_rows = self.store.get_prices(symbol, start_date=resolved_start, end_date=resolved_end)
        if not price_rows:
            raise TickerNotFoundError(
                f"No existen registros históricos para '{symbol}' "
                f"entre {resolved_start} y {resolved_end}."
            )

        points = [
            HistoricalPricePoint(
                price_date=date.fromisoformat(row["price_date"]),
                open=float(row["open"]),
                high=float(row["high"]),
                low=float(row["low"]),
                close=float(row["close"]),
                adj_close=float(row["adj_close"]),
                volume=int(row["volume"]),
            )
            for row in price_rows
        ]

        return AssetHistoryResponse(
            asset=_to_asset_response(asset),
            cache_hit=cache_hit,
            synced_rows=synced_rows,
            period=period,
            start_date=resolved_start,
            end_date=resolved_end,
            stats=_compute_stats(points),
            prices=points,
        )

    def delete_asset(self, ticker: str) -> bool:
        return self.store.delete_asset(ticker)
