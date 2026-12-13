import { type FormEvent, useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  AlertCircle,
  Database,
  Loader2,
  Plus,
  RefreshCw,
  Trash2,
  TrendingDown,
  TrendingUp,
} from "lucide-react";
import { apiClient } from "../api/client";
import { MultiAssetComparisonChart } from "../components/assets/MultiAssetComparisonChart";
import { PriceHistoryChart } from "../components/assets/PriceHistoryChart";
import type {
  Asset,
  AssetHistoryResponse,
  HistoryPeriod,
  PopularAsset,
} from "../types/api";

const PERIODS: { value: HistoryPeriod; label: string }[] = [
  { value: "6mo", label: "6M" },
  { value: "1y", label: "1A" },
  { value: "2y", label: "2A" },
  { value: "5y", label: "5A" },
];

const historyKey = (ticker: string, targetPeriod: HistoryPeriod) => `${ticker}:${targetPeriod}`;

export function AssetsPage() {
  const [assets, setAssets] = useState<Asset[]>([]);
  const [popular, setPopular] = useState<PopularAsset[]>([]);
  const [tickerInput, setTickerInput] = useState("");
  const [period, setPeriod] = useState<HistoryPeriod>("1y");
  const [selectedTicker, setSelectedTicker] = useState<string | null>(null);
  const [compareTickers, setCompareTickers] = useState<string[]>([]);
  const [histories, setHistories] = useState<Record<string, AssetHistoryResponse>>({});
  const [deletingTickers, setDeletingTickers] = useState<Record<string, boolean>>({});

  const [loadingList, setLoadingList] = useState(true);
  const [addingTicker, setAddingTicker] = useState<string | null>(null);
  const [inFlightCharts, setInFlightCharts] = useState(0);
  const [error, setError] = useState<string | null>(null);

  const mountedRef = useRef(true);
  const historiesRef = useRef<Record<string, AssetHistoryResponse>>({});
  const seqByKeyRef = useRef<Record<string, number>>({});

  useEffect(() => {
    historiesRef.current = histories;
  }, [histories]);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
    };
  }, []);

  const loadAssets = useCallback(async () => {
    setLoadingList(true);
    try {
      const [savedList, popularList] = await Promise.all([
        apiClient.listAssets(),
        apiClient.getPopularAssets(),
      ]);
      if (!mountedRef.current) return;
      setAssets(savedList);
      setPopular(popularList);
      if (savedList.length > 0) {
        setSelectedTicker((prev) =>
          prev && savedList.some((a) => a.ticker === prev) ? prev : savedList[0].ticker
        );
      } else {
        setSelectedTicker(null);
      }
    } catch (err) {
      if (!mountedRef.current) return;
      setError(err instanceof Error ? err.message : "Error cargando activos.");
    } finally {
      if (mountedRef.current) setLoadingList(false);
    }
  }, []);

  useEffect(() => {
    void loadAssets();
  }, [loadAssets]);

  const fetchHistory = useCallback(
    async (ticker: string, targetPeriod: HistoryPeriod, forceRefresh = false) => {
      const key = historyKey(ticker, targetPeriod);
      if (!forceRefresh && historiesRef.current[key]) {
        return;
      }
      const nextSeq = (seqByKeyRef.current[key] ?? 0) + 1;
      seqByKeyRef.current[key] = nextSeq;
      setInFlightCharts((c) => c + 1);
      setError(null);
      try {
        const data = await apiClient.getAssetPrices(ticker, targetPeriod, forceRefresh);
        if (!mountedRef.current || seqByKeyRef.current[key] !== nextSeq) return;
        setHistories((prev) => ({ ...prev, [key]: data }));
        setAssets((prev) =>
          prev.map((a) => (a.ticker === data.asset.ticker ? data.asset : a))
        );
      } catch (err) {
        if (!mountedRef.current || seqByKeyRef.current[key] !== nextSeq) return;
        setError(err instanceof Error ? err.message : "Error obteniendo precios históricos.");
      } finally {
        if (mountedRef.current) {
          setInFlightCharts((c) => Math.max(0, c - 1));
        }
      }
    },
    []
  );

  useEffect(() => {
    const toFetch = new Set<string>(compareTickers);
    if (selectedTicker) toFetch.add(selectedTicker);
    for (const ticker of toFetch) {
      void fetchHistory(ticker, period, false);
    }
  }, [selectedTicker, compareTickers, period, fetchHistory]);

  const handleAddTicker = async (symbol: string) => {
    const clean = symbol.trim().toUpperCase();
    if (!clean) return;
    setAddingTicker(clean);
    setError(null);
    try {
      const created = await apiClient.addAsset(clean, period);
      if (!mountedRef.current) return;
      setTickerInput("");
      setAssets((prev) => {
        const exists = prev.some((a) => a.ticker === created.ticker);
        return exists
          ? prev.map((a) => (a.ticker === created.ticker ? created : a))
          : [...prev, created].sort((a, b) => a.ticker.localeCompare(b.ticker));
      });
      setSelectedTicker(created.ticker);
    } catch (err) {
      if (!mountedRef.current) return;
      setError(err instanceof Error ? err.message : `No se pudo agregar ${clean}.`);
    } finally {
      if (mountedRef.current) setAddingTicker(null);
    }
  };

  const handleFormSubmit = (e: FormEvent) => {
    e.preventDefault();
    void handleAddTicker(tickerInput);
  };

  const handleDelete = async (ticker: string) => {
    if (deletingTickers[ticker]) return;
    setDeletingTickers((prev) => ({ ...prev, [ticker]: true }));
    setError(null);
    try {
      await apiClient.deleteAsset(ticker);
      if (!mountedRef.current) return;
      setAssets((prev) => {
        const remaining = prev.filter((a) => a.ticker !== ticker);
        setSelectedTicker((sel) => {
          if (sel !== ticker) return sel;
          return remaining.length > 0 ? remaining[0].ticker : null;
        });
        return remaining;
      });
      setCompareTickers((prev) => prev.filter((t) => t !== ticker));
      setHistories((prev) => {
        const next: Record<string, AssetHistoryResponse> = {};
        for (const [k, v] of Object.entries(prev)) {
          if (!k.startsWith(`${ticker}:`)) next[k] = v;
        }
        return next;
      });
    } catch (err) {
      if (!mountedRef.current) return;
      setError(err instanceof Error ? err.message : "Error eliminando activo.");
    } finally {
      if (mountedRef.current) {
        setDeletingTickers((prev) => {
          const next = { ...prev };
          delete next[ticker];
          return next;
        });
      }
    }
  };

  const toggleCompare = (ticker: string) => {
    setCompareTickers((prev) =>
      prev.includes(ticker) ? prev.filter((t) => t !== ticker) : [...prev, ticker]
    );
  };

  const loadingChart = inFlightCharts > 0;
  const activeHistory = selectedTicker ? histories[historyKey(selectedTicker, period)] ?? null : null;
  const periodHistories = useMemo(() => {
    const out: Record<string, AssetHistoryResponse> = {};
    for (const ticker of compareTickers) {
      const entry = histories[historyKey(ticker, period)];
      if (entry) out[ticker] = entry;
    }
    return out;
  }, [compareTickers, histories, period]);
  const savedSet = new Set(assets.map((a) => a.ticker));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <span className="inline-flex items-center rounded-full bg-emerald-500/10 px-2.5 py-0.5 text-xs font-medium text-emerald-400 ring-1 ring-emerald-500/30">
            Datos de Mercado · Caché Local
          </span>
          <h1 className="mt-2 font-mono text-2xl font-bold tracking-tight text-white">
            Activos y Precios Históricos
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Agrega activos financieros y consulta su historial. Los datos se almacenan localmente para evitar consultas redundantes.
          </p>
        </div>

        <div className="flex items-center gap-1 rounded-lg border border-slate-800 bg-slate-900 p-1">
          {PERIODS.map((p) => (
            <button
              key={p.value}
              type="button"
              onClick={() => setPeriod(p.value)}
              className={`rounded-md px-3 py-1.5 text-xs font-medium transition ${
                period === p.value
                  ? "bg-emerald-500/20 text-emerald-300 ring-1 ring-emerald-500/40"
                  : "text-slate-400 hover:text-white"
              }`}
            >
              {p.label}
            </button>
          ))}
        </div>
      </div>

      {/* Formulario para agregar ticker + chips populares */}
      <section className="oled-card rounded-2xl p-5">
        <form onSubmit={handleFormSubmit} className="flex flex-wrap gap-3">
          <input
            type="text"
            value={tickerInput}
            onChange={(e) => setTickerInput(e.target.value)}
            placeholder="Ingresa un ticker de Yahoo Finance (ej. AAPL, MSFT, SPY, BTC-USD)..."
            className="min-w-64 flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3.5 py-2 text-sm text-white placeholder-slate-500 focus:border-emerald-500 focus:outline-none"
          />
          <button
            type="submit"
            disabled={!tickerInput.trim() || addingTicker !== null}
            className="inline-flex items-center gap-2 rounded-lg bg-emerald-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-emerald-500 disabled:opacity-50"
          >
            {addingTicker ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Plus className="h-4 w-4" />
            )}
            Agregar Activo
          </button>
        </form>

        <div className="mt-4">
          <p className="mb-2 text-xs font-medium text-slate-400">
            Sugeridos (agregar con un clic):
          </p>
          <div className="flex flex-wrap gap-2">
            {popular.map((item) => {
              const alreadySaved = savedSet.has(item.ticker);
              const isAdding = addingTicker === item.ticker;
              return (
                <button
                  key={item.ticker}
                  type="button"
                  disabled={addingTicker !== null}
                  onClick={() =>
                    alreadySaved
                      ? setSelectedTicker(item.ticker)
                      : void handleAddTicker(item.ticker)
                  }
                  className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium transition ${
                    alreadySaved
                      ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-300"
                      : "border-slate-700 bg-slate-800/70 text-slate-300 hover:border-slate-600 hover:text-white"
                  }`}
                >
                  {isAdding && <Loader2 className="h-3 w-3 animate-spin" />}
                  <span>{item.ticker}</span>
                  <span className="text-[10px] text-slate-400">· {item.category}</span>
                </button>
              );
            })}
          </div>
        </div>
      </section>

      {error && (
        <div className="flex items-center gap-2 rounded-lg border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Catálogo en caché local */}
      <section className="oled-card rounded-2xl p-5">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-400">
            Catálogo en Caché Local ({assets.length})
          </h2>
          {compareTickers.length > 0 && (
            <span className="text-xs text-sky-300">
              Comparando: {compareTickers.join(", ")}
            </span>
          )}
        </div>

        {loadingList ? (
          <div className="flex items-center gap-2 py-6 text-sm text-slate-400">
            <Loader2 className="h-4 w-4 animate-spin" /> Cargando catálogo...
          </div>
        ) : assets.length === 0 ? (
          <p className="py-6 text-sm text-slate-400">
            Aún no hay activos guardados. Agrega uno arriba (por ejemplo{" "}
            <code className="font-mono text-emerald-400">AAPL</code> o{" "}
            <code className="font-mono text-emerald-400">SPY</code>) para sincronizar sus precios históricos.
          </p>
        ) : (
          <div
            tabIndex={0}
            role="region"
            aria-label="Catálogo de activos en caché local"
            className="table-wrapper"
          >
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-slate-800 text-xs uppercase text-slate-400">
                  <th className="py-2.5 pr-3">Comparar</th>
                  <th className="py-2.5 pr-3">Ticker</th>
                  <th className="py-2.5 pr-3">Nombre</th>
                  <th className="py-2.5 pr-3">Tipo</th>
                  <th className="py-2.5 pr-3">Sesiones</th>
                  <th className="py-2.5 pr-3">Rango en Caché</th>
                  <th className="py-2.5 text-right">Acciones</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {assets.map((asset) => {
                  const isSelected = selectedTicker === asset.ticker;
                  const isCompared = compareTickers.includes(asset.ticker);
                  return (
                    <tr
                      key={asset.id}
                      onClick={() => setSelectedTicker(asset.ticker)}
                      className={`cursor-pointer transition ${
                        isSelected ? "bg-emerald-500/10" : "hover:bg-slate-800/40"
                      }`}
                    >
                      <td
                        className="py-2.5 pr-3"
                        onClick={(e) => e.stopPropagation()}
                      >
                        <input
                          type="checkbox"
                          checked={isCompared}
                          onChange={() => void toggleCompare(asset.ticker)}
                          className="h-4 w-4 rounded border-slate-600 bg-slate-900 accent-emerald-500"
                        />
                      </td>
                      <td className="py-2.5 pr-3 font-mono font-semibold text-white">
                        {asset.ticker}
                      </td>
                      <td className="py-2.5 pr-3 text-slate-300">{asset.name}</td>
                      <td className="py-2.5 pr-3">
                        <span className="rounded bg-slate-800 px-2 py-0.5 text-xs text-slate-300">
                          {asset.asset_type}
                        </span>
                      </td>
                      <td className="py-2.5 pr-3 text-slate-300">
                        <span className="inline-flex items-center gap-1">
                          <Database className="h-3.5 w-3.5 text-emerald-400" />
                          {asset.cached_records}
                        </span>
                      </td>
                      <td className="py-2.5 pr-3 text-xs text-slate-400">
                        {asset.first_price_date && asset.last_price_date
                          ? `${asset.first_price_date} → ${asset.last_price_date}`
                          : "—"}
                      </td>
                      <td
                        className="py-2.5 text-right"
                        onClick={(e) => e.stopPropagation()}
                      >
                        <div className="inline-flex items-center gap-1.5">
                          <button
                            type="button"
                            title="Forzar actualización desde Yahoo Finance"
                            onClick={() => {
                              setSelectedTicker(asset.ticker);
                              void fetchHistory(asset.ticker, period, true);
                            }}
                            className="rounded-md border border-slate-700 p-1.5 text-slate-300 hover:bg-slate-800 hover:text-white"
                          >
                            <RefreshCw className="h-3.5 w-3.5" />
                          </button>
                          <button
                            type="button"
                            title="Eliminar activo y caché"
                            disabled={Boolean(deletingTickers[asset.ticker])}
                            onClick={() => void handleDelete(asset.ticker)}
                            className="rounded-md border border-slate-700 p-1.5 text-slate-400 hover:border-rose-500/40 hover:bg-rose-500/10 hover:text-rose-300 disabled:opacity-40"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* KPIs y gráfico del activo seleccionado */}
      {loadingChart && !activeHistory ? (
        <div className="flex items-center justify-center rounded-xl border border-slate-800 bg-slate-900/50 py-16 text-sm text-slate-400">
          <Loader2 className="mr-2 h-5 w-5 animate-spin text-emerald-400" />
          Consultando serie histórica...
        </div>
      ) : (
        activeHistory && (
          <div className="space-y-4">
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <div className="oled-card rounded-xl p-4">
                <p className="text-xs text-slate-400">Último Cierre Ajustado</p>
                <p className="mt-1 font-mono text-xl font-bold tabular-nums text-white">
                  ${activeHistory.stats.latest_close.toFixed(2)}
                </p>
              </div>
              <div className="oled-card rounded-xl p-4">
                <p className="text-xs text-slate-400">Retorno del Período ({period.toUpperCase()})</p>
                <p
                  className={`mt-1 flex items-center gap-1.5 font-mono text-xl font-bold tabular-nums ${
                    activeHistory.stats.period_return_pct >= 0
                      ? "text-emerald-400"
                      : "text-rose-400"
                  }`}
                >
                  {activeHistory.stats.period_return_pct >= 0 ? (
                    <TrendingUp className="h-5 w-5" />
                  ) : (
                    <TrendingDown className="h-5 w-5" />
                  )}
                  {activeHistory.stats.period_return_pct >= 0 ? "+" : ""}
                  {activeHistory.stats.period_return_pct.toFixed(2)}%
                </p>
              </div>
              <div className="oled-card rounded-xl p-4">
                <p className="text-xs text-slate-400">Volatilidad Anualizada</p>
                <p className="mt-1 font-mono text-xl font-bold tabular-nums text-amber-300">
                  {activeHistory.stats.annualized_volatility_pct.toFixed(2)}%
                </p>
              </div>
              <div className="oled-card rounded-xl p-4">
                <p className="text-xs text-slate-400">Rango Mín / Máx</p>
                <p className="mt-1 font-mono text-base font-semibold tabular-nums text-slate-200">
                  ${activeHistory.stats.min_close.toFixed(2)} — ${activeHistory.stats.max_close.toFixed(2)}
                </p>
              </div>
            </div>

            <PriceHistoryChart history={activeHistory} />
          </div>
        )
      )}

      {compareTickers.length >= 2 && (
        <MultiAssetComparisonChart histories={periodHistories} tickers={compareTickers} />
      )}
    </div>
  );
}
