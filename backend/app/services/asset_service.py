"""Servicio de gestión de activos y caché local de precios históricos en MySQL."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import numpy as np
from sqlalchemy import func, select
from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.models.asset import Asset, HistoricalPrice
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


def _to_asset_response(
    asset: Asset,
    cached_records: int,
    first_price_date: date | None,
    last_price_date: date | None,
) -> AssetResponse:
    return AssetResponse(
        id=asset.id,
        ticker=asset.ticker,
        name=asset.name,
        asset_type=asset.asset_type,
        currency=asset.currency,
        sector=asset.sector,
        last_synced_at=asset.last_synced_at,
        created_at=asset.created_at,
        cached_records=cached_records,
        first_price_date=first_price_date,
        last_price_date=last_price_date,
    )


def _get_cache_bounds(db: Session, asset_id: int) -> tuple[int, date | None, date | None]:
    row = db.execute(
        select(
            func.count(HistoricalPrice.id),
            func.min(HistoricalPrice.price_date),
            func.max(HistoricalPrice.price_date),
        ).where(HistoricalPrice.asset_id == asset_id)
    ).one()
    return int(row[0] or 0), row[1], row[2]


def _upsert_historical_bars(db: Session, asset_id: int, bars: list[HistoricalBar]) -> int:
    if not bars:
        return 0

    rows = [
        {
            "asset_id": asset_id,
            "price_date": bar.price_date,
            "open": Decimal(f"{bar.open:.6f}"),
            "high": Decimal(f"{bar.high:.6f}"),
            "low": Decimal(f"{bar.low:.6f}"),
            "close": Decimal(f"{bar.close:.6f}"),
            "adj_close": Decimal(f"{bar.adj_close:.6f}"),
            "volume": bar.volume,
        }
        for bar in bars
    ]

    dialect_name = db.bind.dialect.name if db.bind is not None else "mysql"

    if dialect_name == "mysql":
        stmt = mysql_insert(HistoricalPrice).values(rows)
        stmt = stmt.on_duplicate_key_update(
            open=stmt.inserted.open,
            high=stmt.inserted.high,
            low=stmt.inserted.low,
            close=stmt.inserted.close,
            adj_close=stmt.inserted.adj_close,
            volume=stmt.inserted.volume,
        )
        db.execute(stmt)
    elif dialect_name == "sqlite":
        stmt = sqlite_insert(HistoricalPrice).values(rows)
        stmt = stmt.on_conflict_do_update(
            index_elements=["asset_id", "price_date"],
            set_={
                "open": stmt.excluded.open,
                "high": stmt.excluded.high,
                "low": stmt.excluded.low,
                "close": stmt.excluded.close,
                "adj_close": stmt.excluded.adj_close,
                "volume": stmt.excluded.volume,
            },
        )
        db.execute(stmt)
    else:
        for item in rows:
            existing = db.execute(
                select(HistoricalPrice).where(
                    HistoricalPrice.asset_id == asset_id,
                    HistoricalPrice.price_date == item["price_date"],
                )
            ).scalar_one_or_none()
            if existing is None:
                db.add(HistoricalPrice(**item))
            else:
                for key in ("open", "high", "low", "close", "adj_close", "volume"):
                    setattr(existing, key, item[key])

    return len(rows)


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
    asset: Asset,
    count: int,
    min_cached: date | None,
    max_cached: date | None,
    start_date: date,
    end_date: date,
) -> bool:
    if count == 0 or min_cached is None or max_cached is None:
        return False

    covers_start = min_cached <= (start_date + timedelta(days=7))
    synced_today = (
        asset.last_synced_at is not None and asset.last_synced_at.date() >= date.today()
    )
    covers_end = (max_cached >= (end_date - timedelta(days=4))) or (
        synced_today and end_date >= date.today()
    )
    return covers_start and covers_end


class AssetService:
    """Orquestador CRUD y cache-aside para activos y precios históricos."""

    def __init__(self, provider: MarketDataProvider = default_market_data_provider) -> None:
        self.provider = provider

    def list_assets(self, db: Session) -> list[AssetResponse]:
        stmt = (
            select(
                Asset,
                func.count(HistoricalPrice.id).label("cached_records"),
                func.min(HistoricalPrice.price_date).label("first_price_date"),
                func.max(HistoricalPrice.price_date).label("last_price_date"),
            )
            .outerjoin(HistoricalPrice, HistoricalPrice.asset_id == Asset.id)
            .group_by(Asset.id)
            .order_by(Asset.ticker.asc())
        )
        rows = db.execute(stmt).all()
        return [
            _to_asset_response(asset, int(count or 0), first_dt, last_dt)
            for asset, count, first_dt, last_dt in rows
        ]

    def get_popular_assets(self) -> list[PopularAssetResponse]:
        return POPULAR_ASSETS

    def create_or_get_asset(
        self,
        db: Session,
        ticker: str,
        initial_period: HistoryPeriod = "1y",
    ) -> tuple[AssetResponse, bool]:
        symbol = ticker.strip().upper()
        existing = db.execute(select(Asset).where(Asset.ticker == symbol)).scalar_one_or_none()
        if existing is not None:
            count, first_dt, last_dt = _get_cache_bounds(db, existing.id)
            return _to_asset_response(existing, count, first_dt, last_dt), False

        start_dt, end_dt = resolve_date_range(initial_period, None, None)
        # Validamos que el ticker tenga precios históricos antes de insertarlo en MySQL
        bars = self.provider.fetch_historical_prices(symbol, start_dt, end_dt)
        metadata = self.provider.fetch_asset_metadata(symbol)

        asset = Asset(
            ticker=metadata.ticker,
            name=metadata.name,
            asset_type=metadata.asset_type,
            currency=metadata.currency,
            sector=metadata.sector,
            last_synced_at=datetime.now(UTC).replace(tzinfo=None),
        )
        db.add(asset)
        db.flush()

        _upsert_historical_bars(db, asset.id, bars)
        db.commit()
        db.refresh(asset)

        count, first_dt, last_dt = _get_cache_bounds(db, asset.id)
        return _to_asset_response(asset, count, first_dt, last_dt), True

    def get_asset_history(
        self,
        db: Session,
        ticker: str,
        period: HistoryPeriod = "1y",
        start_date: date | None = None,
        end_date: date | None = None,
        force_refresh: bool = False,
    ) -> AssetHistoryResponse:
        symbol = ticker.strip().upper()
        resolved_start, resolved_end = resolve_date_range(period, start_date, end_date)

        asset = db.execute(select(Asset).where(Asset.ticker == symbol)).scalar_one_or_none()
        cache_hit = False
        synced_rows = 0

        if asset is None:
            bars = self.provider.fetch_historical_prices(symbol, resolved_start, resolved_end)
            metadata = self.provider.fetch_asset_metadata(symbol)
            asset = Asset(
                ticker=metadata.ticker,
                name=metadata.name,
                asset_type=metadata.asset_type,
                currency=metadata.currency,
                sector=metadata.sector,
                last_synced_at=datetime.now(UTC).replace(tzinfo=None),
            )
            db.add(asset)
            db.flush()
            synced_rows = _upsert_historical_bars(db, asset.id, bars)
            db.commit()
            db.refresh(asset)
        else:
            count, min_cached, max_cached = _get_cache_bounds(db, asset.id)
            if not force_refresh and _cache_covers_range(
                asset, count, min_cached, max_cached, resolved_start, resolved_end
            ):
                cache_hit = True
            else:
                bars = self.provider.fetch_historical_prices(
                    symbol, resolved_start, resolved_end
                )
                synced_rows = _upsert_historical_bars(db, asset.id, bars)
                asset.last_synced_at = datetime.now(UTC).replace(tzinfo=None)
                db.commit()
                db.refresh(asset)

        price_rows = (
            db.execute(
                select(HistoricalPrice)
                .where(
                    HistoricalPrice.asset_id == asset.id,
                    HistoricalPrice.price_date >= resolved_start,
                    HistoricalPrice.price_date <= resolved_end,
                )
                .order_by(HistoricalPrice.price_date.asc())
            )
            .scalars()
            .all()
        )

        if not price_rows:
            raise TickerNotFoundError(
                f"No existen registros históricos para '{symbol}' "
                f"entre {resolved_start} y {resolved_end}."
            )

        points = [
            HistoricalPricePoint(
                price_date=row.price_date,
                open=float(row.open),
                high=float(row.high),
                low=float(row.low),
                close=float(row.close),
                adj_close=float(row.adj_close),
                volume=int(row.volume),
            )
            for row in price_rows
        ]

        count, first_dt, last_dt = _get_cache_bounds(db, asset.id)
        return AssetHistoryResponse(
            asset=_to_asset_response(asset, count, first_dt, last_dt),
            cache_hit=cache_hit,
            synced_rows=synced_rows,
            period=period,
            start_date=resolved_start,
            end_date=resolved_end,
            stats=_compute_stats(points),
            prices=points,
        )

    def delete_asset(self, db: Session, ticker: str) -> bool:
        symbol = ticker.strip().upper()
        asset = db.execute(select(Asset).where(Asset.ticker == symbol)).scalar_one_or_none()
        if asset is None:
            return False
        db.delete(asset)
        db.commit()
        return True
