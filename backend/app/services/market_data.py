"""Adaptador de datos de mercado basado en Yahoo Finance (yfinance).

Define un contrato `MarketDataProvider` inyectable para desacoplar las pruebas
unitarias de la red, junto con la implementación real `YahooFinanceProvider`.
"""

from dataclasses import dataclass
from datetime import date, timedelta

import pandas as pd
import yfinance as yf


class TickerNotFoundError(Exception):
    """Se lanza cuando un ticker no existe o no tiene datos históricos en el proveedor."""


class MarketDataUpstreamError(Exception):
    """Se lanza cuando ocurre un fallo de conectividad o error inesperado del proveedor."""


@dataclass(frozen=True)
class AssetMetadata:
    ticker: str
    name: str
    asset_type: str
    currency: str
    sector: str | None


@dataclass(frozen=True)
class HistoricalBar:
    price_date: date
    open: float
    high: float
    low: float
    close: float
    adj_close: float
    volume: int


class MarketDataProvider:
    """Interfaz base para proveedores de datos financieros."""

    def fetch_asset_metadata(self, ticker: str) -> AssetMetadata:
        raise NotImplementedError

    def fetch_historical_prices(
        self,
        ticker: str,
        start_date: date,
        end_date: date,
    ) -> list[HistoricalBar]:
        raise NotImplementedError


class YahooFinanceProvider(MarketDataProvider):
    """Implementación real sobre la librería `yfinance`."""

    def fetch_asset_metadata(self, ticker: str) -> AssetMetadata:
        symbol = ticker.strip().upper()
        try:
            yf_ticker = yf.Ticker(symbol)
            info: dict = {}
            try:
                raw_info = yf_ticker.info
                if isinstance(raw_info, dict):
                    info = raw_info
            except Exception:
                # Yahoo puede omitir `.info` por rate-limit; usamos fallback seguro.
                info = {}

            name = (
                info.get("shortName")
                or info.get("longName")
                or info.get("displayName")
                or symbol
            )
            asset_type = str(info.get("quoteType") or "EQUITY").upper()[:40]
            currency = str(info.get("currency") or "USD").upper()[:10]
            sector = info.get("sector") or info.get("category")
            if sector is not None:
                sector = str(sector)[:100]

            return AssetMetadata(
                ticker=symbol,
                name=str(name)[:150],
                asset_type=asset_type,
                currency=currency,
                sector=sector,
            )
        except Exception as exc:
            raise MarketDataUpstreamError(
                f"Error consultando metadatos para '{symbol}' en Yahoo Finance: {exc}"
            ) from exc

    def fetch_historical_prices(
        self,
        ticker: str,
        start_date: date,
        end_date: date,
    ) -> list[HistoricalBar]:
        symbol = ticker.strip().upper()
        # `end` en yfinance es exclusivo; sumamos 1 día para incluir `end_date`.
        end_exclusive = end_date + timedelta(days=1)

        try:
            yf_ticker = yf.Ticker(symbol)
            df = yf_ticker.history(
                start=start_date.isoformat(),
                end=end_exclusive.isoformat(),
                auto_adjust=False,
                actions=False,
            )
        except Exception as exc:
            raise MarketDataUpstreamError(
                f"Error descargando precios históricos para '{symbol}': {exc}"
            ) from exc

        if df is None or df.empty:
            raise TickerNotFoundError(
                f"No se encontraron precios históricos para el ticker '{symbol}'."
            )

        # Normalizar columnas en caso de que yfinance devuelva MultiIndex
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        bars: list[HistoricalBar] = []
        for idx, row in df.iterrows():
            close_val = row.get("Close")
            open_val = row.get("Open")
            high_val = row.get("High")
            low_val = row.get("Low")
            if pd.isna(close_val) or pd.isna(open_val) or pd.isna(high_val) or pd.isna(low_val):
                continue

            adj_close_val = row.get("Adj Close", close_val)
            if pd.isna(adj_close_val):
                adj_close_val = close_val

            vol_val = row.get("Volume", 0)
            volume = 0 if pd.isna(vol_val) else int(vol_val)

            bar_date = idx.date() if hasattr(idx, "date") else pd.Timestamp(idx).date()
            bars.append(
                HistoricalBar(
                    price_date=bar_date,
                    open=float(open_val),
                    high=float(high_val),
                    low=float(low_val),
                    close=float(close_val),
                    adj_close=float(adj_close_val),
                    volume=volume,
                )
            )

        if not bars:
            raise TickerNotFoundError(
                f"El ticker '{symbol}' no devolvió registros válidos en el rango solicitado."
            )

        bars.sort(key=lambda b: b.price_date)
        return bars


default_market_data_provider = YahooFinanceProvider()
