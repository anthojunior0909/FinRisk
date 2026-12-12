from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

HistoryPeriod = Literal["6mo", "1y", "2y", "5y"]


class AssetCreate(BaseModel):
    ticker: str = Field(..., min_length=1, max_length=20, examples=["AAPL"])
    period: HistoryPeriod = Field(default="1y")

    @field_validator("ticker")
    @classmethod
    def normalize_ticker(cls, value: str) -> str:
        cleaned = value.strip().upper()
        if not cleaned:
            raise ValueError("El ticker no puede estar vacío.")
        return cleaned


class AssetResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ticker: str
    name: str
    asset_type: str
    currency: str
    sector: str | None
    last_synced_at: datetime | None
    created_at: datetime
    cached_records: int = 0
    first_price_date: date | None = None
    last_price_date: date | None = None


class PopularAssetResponse(BaseModel):
    ticker: str
    name: str
    asset_type: str
    category: str


class HistoricalPricePoint(BaseModel):
    price_date: date
    open: float
    high: float
    low: float
    close: float
    adj_close: float
    volume: int


class AssetStats(BaseModel):
    latest_close: float
    period_return_pct: float
    annualized_volatility_pct: float
    min_close: float
    max_close: float
    trading_days: int


class AssetHistoryResponse(BaseModel):
    asset: AssetResponse
    cache_hit: bool
    synced_rows: int
    period: str
    start_date: date
    end_date: date
    stats: AssetStats
    prices: list[HistoricalPricePoint]
