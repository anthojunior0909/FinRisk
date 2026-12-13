import { type FormEvent, useEffect, useState } from "react";
import {
  AlertCircle,
  Cpu,
  Gauge,
  Loader2,
  Play,
  Timer,
  Zap,
} from "lucide-react";
import { apiClient } from "../api/client";
import { AlgorithmTimesChart } from "../components/benchmarks/AlgorithmTimesChart";
import { SpeedupChart } from "../components/benchmarks/SpeedupChart";
import type {
  Asset,
  BenchmarkResponse,
  ExecutionBackend,
  HistoryPeriod,
  SystemInfoResponse,
} from "../types/api";

export function BenchmarksPage() {
  const [assets, setAssets] = useState<Asset[]>([]);
  const [sysInfo, setSysInfo] = useState<SystemInfoResponse | null>(null);
  const [selectedTickers, setSelectedTickers] = useState<string[]>([]);
  const [period, setPeriod] = useState<HistoryPeriod>("1y");
  const [numSimulations, setNumSimulations] = useState(25_000);
  const [horizonDays, setHorizonDays] = useState(252);
  const [backend, setBackend] = useState<ExecutionBackend>("threads");
  const [stepSize, setStepSize] = useState(0.05);

  const [result, setResult] = useState<BenchmarkResponse | null>(null);
  const [loadingInit, setLoadingInit] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoadingInit(true);
    void Promise.all([apiClient.listAssets(), apiClient.getSystemInfo()])
      .then(([assetList, info]) => {
        if (cancelled) return;
        setAssets(assetList);
        setSysInfo(info);
        if (assetList.length >= 2) {
          setSelectedTickers(assetList.slice(0, Math.min(3, assetList.length)).map((a) => a.ticker));
        }
      })
      .catch((err) => {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : "Error cargando información del sistema.");
      })
      .finally(() => {
        if (!cancelled) setLoadingInit(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const toggleTicker = (ticker: string) => {
    setSelectedTickers((prev) =>
      prev.includes(ticker) ? prev.filter((t) => t !== ticker) : [...prev, ticker]
    );
  };

  const handleRun = async (e: FormEvent) => {
    e.preventDefault();
    if (selectedTickers.length < 2) {
      setError("Selecciona al menos 2 activos para ejecutar el benchmark.");
      return;
    }
    setRunning(true);
    setError(null);
    try {
      const res = await apiClient.runBenchmark({
        tickers: selectedTickers,
        period,
        num_simulations: numSimulations,
        horizon_days: horizonDays,
        worker_counts: sysInfo?.recommended_workers ?? [1, 2, 4],
        backend,
        step_size: stepSize,
        max_iterations: 20_000,
        seed: 42,
      });
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error ejecutando benchmark.");
    } finally {
      setRunning(false);
    }
  };

  if (loadingInit) {
    return (
      <div className="flex items-center gap-2 py-12 text-sm text-slate-400">
        <Loader2 className="h-4 w-4 animate-spin text-emerald-400" />
        Detectando hardware y activos...
      </div>
    );
  }

  const seqPoint = result?.scaling_results[0];
  const bestPoint =
    result && result.scaling_results.length > 0
      ? result.scaling_results.reduce((best, cur) =>
          cur.execution_time_ms < best.execution_time_ms ? cur : best
        )
      : undefined;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <span className="inline-flex items-center rounded-full bg-sky-500/10 px-2.5 py-0.5 text-xs font-medium text-sky-300 ring-1 ring-sky-500/30">
            Análisis de Rendimiento · Paralelismo
          </span>
          <h1 className="mt-2 font-mono text-2xl font-bold tracking-tight text-white">
            Benchmarks de Paralelismo y Tiempos de Ejecución
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Evalúa Speedup, Eficiencia (Ley de Amdahl) y compara el rendimiento real de Monte Carlo, Backtracking y Las Vegas.
          </p>
        </div>

        {sysInfo && (
          <div className="inline-flex items-center gap-3 rounded-xl border border-slate-800 bg-slate-900/70 px-4 py-2 text-xs text-slate-300">
            <Cpu className="h-4 w-4 text-sky-400" />
            <span>
              <strong>{sysInfo.cpu_count}</strong> núcleos CPU · Python {sysInfo.python_version} · NumPy{" "}
              {sysInfo.numpy_version}
            </span>
          </div>
        )}
      </div>

      {assets.length < 2 ? (
        <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-5 text-sm text-amber-200">
          Se necesitan al menos <strong>2 activos</strong> en tu catálogo. Agrégalos en{" "}
          <strong>Activos y Cartera</strong>.
        </div>
      ) : (
        <form onSubmit={handleRun} className="oled-card rounded-2xl p-5">
          <div className="mb-4">
            <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
              1. Activos de Prueba ({selectedTickers.length} seleccionados)
            </p>
            <div className="flex flex-wrap gap-2">
              {assets.map((asset) => {
                const active = selectedTickers.includes(asset.ticker);
                return (
                  <button
                    key={asset.id}
                    type="button"
                    onClick={() => toggleTicker(asset.ticker)}
                    className={`rounded-full border px-3 py-1 text-xs font-medium transition ${
                      active
                        ? "border-emerald-500/50 bg-emerald-500/15 text-emerald-300"
                        : "border-slate-700 bg-slate-800/60 text-slate-400 hover:text-white"
                    }`}
                  >
                    {asset.ticker}
                  </button>
                );
              })}
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <label className="block text-xs text-slate-400">
              Carga Monte Carlo
              <select
                value={numSimulations}
                onChange={(e) => setNumSimulations(Number(e.target.value))}
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              >
                <option value={10000}>10,000 simulaciones</option>
                <option value={25000}>25,000 simulaciones</option>
                <option value={50000}>50,000 simulaciones</option>
                <option value={100000}>100,000 simulaciones</option>
              </select>
            </label>

            <label className="block text-xs text-slate-400">
              Motor de Paralelismo
              <select
                value={backend}
                onChange={(e) => setBackend(e.target.value as ExecutionBackend)}
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              >
                <option value="threads">ThreadPool (NumPy sin GIL)</option>
                <option value="processes">ProcessPool (Multiprocesos)</option>
              </select>
            </label>

            <label className="block text-xs text-slate-400">
              Horizonte / Ventana
              <div className="mt-1 flex gap-2">
                <select
                  value={horizonDays}
                  onChange={(e) => setHorizonDays(Number(e.target.value))}
                  className="w-1/2 rounded-lg border border-slate-700 bg-slate-950 px-2 py-2 text-sm text-white"
                >
                  <option value={126}>126d</option>
                  <option value={252}>252d</option>
                </select>
                <select
                  value={period}
                  onChange={(e) => setPeriod(e.target.value as HistoryPeriod)}
                  className="w-1/2 rounded-lg border border-slate-700 bg-slate-950 px-2 py-2 text-sm text-white"
                >
                  <option value="1y">1A</option>
                  <option value="2y">2A</option>
                </select>
              </div>
            </label>

            <label className="block text-xs text-slate-400">
              Paso Backtracking
              <select
                value={stepSize}
                onChange={(e) => setStepSize(Number(e.target.value))}
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              >
                <option value={0.05}>5% (fino)</option>
                <option value={0.1}>10% (rápido)</option>
              </select>
            </label>
          </div>

          <button
            type="submit"
            disabled={running || selectedTickers.length < 2}
            className="mt-4 inline-flex items-center gap-2 rounded-lg bg-sky-600 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-sky-500 disabled:opacity-50"
          >
            {running ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Midiendo escalabilidad y algoritmos...
              </>
            ) : (
              <>
                <Play className="h-4 w-4" />
                Ejecutar Benchmark Completo
              </>
            )}
          </button>
        </form>
      )}

      {error && (
        <div className="flex items-center gap-2 rounded-lg border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {result && seqPoint && bestPoint && (
        <div className="space-y-5">
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-xl border border-emerald-500/25 bg-emerald-500/5 p-4">
              <p className="text-xs text-emerald-300">Mejor Speedup</p>
              <p className="mt-1 flex items-center gap-1.5 text-2xl font-bold text-emerald-400">
                <Zap className="h-5 w-5" />
                {result.max_speedup.toFixed(2)}×
              </p>
              <p className="mt-0.5 text-[11px] text-slate-400">
                Con {result.best_num_workers} worker(s) ({result.backend})
              </p>
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
              <p className="text-xs text-slate-400">Tiempo Secuencial (1w)</p>
              <p className="mt-1 flex items-center gap-1.5 text-2xl font-bold text-white">
                <Timer className="h-5 w-5 text-slate-400" />
                {seqPoint.execution_time_ms.toFixed(1)} ms
              </p>
              <p className="mt-0.5 text-[11px] text-slate-400">
                Paralelo óptimo: {bestPoint.execution_time_ms.toFixed(1)} ms
              </p>
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
              <p className="text-xs text-slate-400">Eficiencia Paralela</p>
              <p className="mt-1 text-2xl font-bold text-amber-300">
                {bestPoint.efficiency_pct.toFixed(1)}%
              </p>
              <p className="mt-0.5 text-[11px] text-slate-400">
                Eficiencia = Speedup / Workers
              </p>
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
              <p className="text-xs text-slate-400">Throughput Máximo</p>
              <p className="mt-1 flex items-center gap-1.5 text-2xl font-bold text-sky-400">
                <Gauge className="h-5 w-5" />
                {Math.round(bestPoint.throughput_per_sec).toLocaleString()}
              </p>
              <p className="mt-0.5 text-[11px] text-slate-400">simulaciones / segundo</p>
            </div>
          </div>

          <div className="grid gap-5 lg:grid-cols-2">
            <SpeedupChart scaling={result.scaling_results} />
            <AlgorithmTimesChart items={result.algorithm_comparison} />
          </div>

          {/* Tabla detallada de escalabilidad */}
          <section className="oled-card rounded-2xl p-5">
            <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-slate-400">
              Detalle de Escalabilidad Paralela y Algoritmos
            </h2>
            <div
              tabIndex={0}
              role="region"
              aria-label="Comparativa de tiempos y algoritmos"
              className="table-wrapper"
            >
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-800 uppercase text-slate-400">
                    <th className="py-2 pr-3">Algoritmo</th>
                    <th className="py-2 pr-3">Workers</th>
                    <th className="py-2 pr-3">Tiempo (ms)</th>
                    <th className="py-2 pr-3">Operaciones / Detalle</th>
                    <th className="py-2 text-right">Sharpe</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {result.algorithm_comparison.map((row) => (
                    <tr key={row.algorithm} className="hover:bg-slate-800/40">
                      <td className="py-2.5 pr-3 font-medium text-white">{row.label}</td>
                      <td className="py-2.5 pr-3 font-mono text-slate-300">{row.num_workers}</td>
                      <td className="py-2.5 pr-3 font-mono text-emerald-300">
                        {row.execution_time_ms.toFixed(2)} ms
                      </td>
                      <td className="py-2.5 pr-3 text-slate-300">{row.operations_summary}</td>
                      <td className="py-2.5 text-right font-mono text-sky-300">
                        {row.sharpe_or_metric.toFixed(4)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </div>
      )}
    </div>
  );
}
