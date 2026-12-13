"""Almacenamiento local ligero en archivos JSON (sin SQL ni servidores externos).

Thread-safe entre múltiples instancias mediante locks compartidos por directorio,
escrituras atómicas con archivos temporales únicos y `allow_nan=False`.
"""

import json
import os
import tempfile
import threading
import time
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

_LOCKS_GUARD = threading.Lock()
_DIR_LOCKS: dict[Path, threading.RLock] = {}


def _get_dir_lock(data_dir: Path) -> threading.RLock:
    resolved = data_dir.resolve()
    with _LOCKS_GUARD:
        lock = _DIR_LOCKS.get(resolved)
        if lock is None:
            lock = threading.RLock()
            _DIR_LOCKS[resolved] = lock
        return lock


def _safe_filename(ticker: str) -> str:
    """Codificación determinista sin colisiones para nombres de archivo (BRK/B != BRK_B)."""
    cleaned = ticker.strip().upper()
    parts: list[str] = []
    for ch in cleaned:
        if ("A" <= ch <= "Z") or ("0" <= ch <= "9") or ch in ("-", "."):
            parts.append(ch)
        else:
            parts.append(f"_{ord(ch):02X}_")
    return "".join(parts) or "UNKNOWN"


class LocalJSONStore:
    """Almacén local thread-safe con escrituras atómicas en JSON."""

    def __init__(self, data_dir: Path) -> None:
        self.data_dir = Path(data_dir)
        self.prices_dir = self.data_dir / "prices"
        self.assets_file = self.data_dir / "assets.json"
        self.simulations_file = self.data_dir / "simulations.json"
        self._lock = _get_dir_lock(self.data_dir)
        self._ensure_dirs()

    def _ensure_dirs(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.prices_dir.mkdir(parents=True, exist_ok=True)

    def _read_json(self, path: Path, default: Any) -> Any:
        if not path.exists():
            return default
        try:
            with path.open("r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(default, list) and not isinstance(data, list):
                return default
            if isinstance(default, dict) and not isinstance(data, dict):
                return default
            return data
        except (OSError, json.JSONDecodeError):
            return default

    def _write_json(self, path: Path, payload: Any) -> None:
        self._ensure_dirs()
        fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.stem}.", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=2, allow_nan=False)
                f.flush()
            # Reintento breve para tolerar bloqueos transitorios de antivirus/FS en Windows
            for attempt in range(5):
                try:
                    os.replace(tmp_name, path)
                    return
                except PermissionError:
                    if attempt == 4:
                        raise
                    time.sleep(0.02 * (attempt + 1))
        except Exception:
            if os.path.exists(tmp_name):
                try:
                    os.unlink(tmp_name)
                except OSError:
                    pass
            raise

    def check_health(self) -> bool:
        try:
            self._ensure_dirs()
            return self.data_dir.is_dir()
        except OSError:
            return False

    # ------------------------------------------------------------------
    # Activos y precios históricos
    # ------------------------------------------------------------------

    def list_assets(self) -> list[dict[str, Any]]:
        with self._lock:
            assets: list[dict[str, Any]] = self._read_json(self.assets_file, [])
            result: list[dict[str, Any]] = []
            for asset in sorted(assets, key=lambda a: a["ticker"]):
                prices = self.get_prices(asset["ticker"])
                first_dt = prices[0]["price_date"] if prices else None
                last_dt = prices[-1]["price_date"] if prices else None
                result.append(
                    {
                        **asset,
                        "cached_records": len(prices),
                        "first_price_date": first_dt,
                        "last_price_date": last_dt,
                    }
                )
            return result

    def get_asset(self, ticker: str) -> dict[str, Any] | None:
        symbol = ticker.strip().upper()
        with self._lock:
            assets: list[dict[str, Any]] = self._read_json(self.assets_file, [])
            for asset in assets:
                if asset["ticker"] == symbol:
                    prices = self.get_prices(symbol)
                    return {
                        **asset,
                        "cached_records": len(prices),
                        "first_price_date": prices[0]["price_date"] if prices else None,
                        "last_price_date": prices[-1]["price_date"] if prices else None,
                    }
            return None

    def upsert_asset(self, asset_data: dict[str, Any]) -> dict[str, Any]:
        symbol = asset_data["ticker"].strip().upper()
        now_iso = datetime.now(UTC).replace(tzinfo=None).isoformat()
        with self._lock:
            assets: list[dict[str, Any]] = self._read_json(self.assets_file, [])
            for idx, existing in enumerate(assets):
                if existing["ticker"] == symbol:
                    updated = {
                        **existing,
                        **asset_data,
                        "ticker": symbol,
                        "last_synced_at": asset_data.get("last_synced_at", now_iso),
                    }
                    assets[idx] = updated
                    self._write_json(self.assets_file, assets)
                    return updated

            next_id = max((int(a["id"]) for a in assets), default=0) + 1
            created = {
                "id": next_id,
                "ticker": symbol,
                "name": asset_data["name"],
                "asset_type": asset_data.get("asset_type", "EQUITY"),
                "currency": asset_data.get("currency", "USD"),
                "sector": asset_data.get("sector"),
                "last_synced_at": asset_data.get("last_synced_at", now_iso),
                "created_at": now_iso,
            }
            assets.append(created)
            self._write_json(self.assets_file, assets)
            return created

    def delete_asset(self, ticker: str) -> bool:
        symbol = ticker.strip().upper()
        with self._lock:
            assets: list[dict[str, Any]] = self._read_json(self.assets_file, [])
            new_assets = [a for a in assets if a["ticker"] != symbol]
            if len(new_assets) == len(assets):
                return False
            self._write_json(self.assets_file, new_assets)
            price_file = self.prices_dir / f"{_safe_filename(symbol)}.json"
            if price_file.exists():
                price_file.unlink()
            return True

    def get_prices(
        self,
        ticker: str,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[dict[str, Any]]:
        price_file = self.prices_dir / f"{_safe_filename(ticker)}.json"
        with self._lock:
            rows: list[dict[str, Any]] = self._read_json(price_file, [])
            if start_date is not None:
                start_iso = start_date.isoformat()
                rows = [r for r in rows if r["price_date"] >= start_iso]
            if end_date is not None:
                end_iso = end_date.isoformat()
                rows = [r for r in rows if r["price_date"] <= end_iso]
            return rows

    def upsert_prices(self, ticker: str, bars: list[dict[str, Any]]) -> int:
        if not bars:
            return 0
        price_file = self.prices_dir / f"{_safe_filename(ticker)}.json"
        with self._lock:
            existing: list[dict[str, Any]] = self._read_json(price_file, [])
            by_date: dict[str, dict[str, Any]] = {r["price_date"]: r for r in existing}
            for bar in bars:
                by_date[bar["price_date"]] = bar
            merged = sorted(by_date.values(), key=lambda r: r["price_date"])
            self._write_json(price_file, merged)
            return len(bars)

    # ------------------------------------------------------------------
    # Historial de simulaciones
    # ------------------------------------------------------------------

    def add_simulation(self, record: dict[str, Any]) -> dict[str, Any]:
        now_iso = datetime.now(UTC).replace(tzinfo=None).isoformat()
        with self._lock:
            sims: list[dict[str, Any]] = self._read_json(self.simulations_file, [])
            next_id = max((int(s["id"]) for s in sims), default=0) + 1
            entry = {
                "id": next_id,
                "created_at": now_iso,
                **record,
            }
            sims.append(entry)
            if len(sims) > 200:
                sims = sims[-200:]
            self._write_json(self.simulations_file, sims)
            return entry

    def list_simulations(
        self,
        algorithm_type: str | None = None,
        limit: int = 30,
    ) -> list[dict[str, Any]]:
        with self._lock:
            sims: list[dict[str, Any]] = self._read_json(self.simulations_file, [])
            if algorithm_type:
                sims = [s for s in sims if s.get("algorithm_type") == algorithm_type]
            sims = sorted(sims, key=lambda s: int(s["id"]), reverse=True)
            return sims[:limit]

    def count_simulations(self) -> int:
        with self._lock:
            sims: list[dict[str, Any]] = self._read_json(self.simulations_file, [])
            return len(sims)

    def get_simulation(self, simulation_id: int) -> dict[str, Any] | None:
        with self._lock:
            sims: list[dict[str, Any]] = self._read_json(self.simulations_file, [])
            for s in sims:
                if int(s["id"]) == simulation_id:
                    return s
            return None

    def delete_simulation(self, simulation_id: int) -> bool:
        with self._lock:
            sims: list[dict[str, Any]] = self._read_json(self.simulations_file, [])
            new_sims = [s for s in sims if int(s["id"]) != simulation_id]
            if len(new_sims) == len(sims):
                return False
            self._write_json(self.simulations_file, new_sims)
            return True
