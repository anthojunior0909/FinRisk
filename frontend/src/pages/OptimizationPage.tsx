import { type FormEvent, useEffect, useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  Clock,
  GitBranch,
  Loader2,
  Play,
  Shuffle,
  XCircle,
} from "lucide-react";
import { apiClient } from "../api/client";
import { EfficientFrontierChart } from "../components/optimization/EfficientFrontierChart";
import { WeightComparisonChart } from "../components/optimization/WeightComparisonChart";
import type {
  Asset,
  CompareOptimizationResponse,
  HistoryPeriod,
  OptimizationObjective,
} from "../types/api";

export function OptimizationPage() {
  const [assets, setAssets] = useState<Asset[]>([]);
  const [selectedTickers, setSelectedTickers] = useState<string[]>([]);
  const [period, setPeriod] = useState<HistoryPeriod>("1y");
  const [objective, setObjective] = useState<OptimizationObjective>("max_sharpe");
  const [stepSize, setStepSize] = useState(0.05);
  const [minWeightInput, setMinWeightInput] = useState("0");
  const [maxWeightInput, setMaxWeightInput] = useState("0.6");
  const [riskFreeRateInput, setRiskFreeRateInput] = useState("4");
  const [targetSharpeInput, setTargetSharpeInput] = useState("");
  const [maxIterationsInput, setMaxIterationsInput] = useState("25000");
  const [seedInput, setSeedInput] = useState("42");
  const [useShrinkage, setUseShrinkage] = useState(true);

  const [comparison, setComparison] = useState<CompareOptimizationResponse | null>(null);
  const [loadingInit, setLoadingInit] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoadingInit(true);
    void apiClient
      .listAssets()
      .then((list) => {
        if (cancelled) return;
        setAssets(list);
        if (list.length >= 2) {
          setSelectedTickers(list.slice(0, Math.min(4, list.length)).map((a) => a.ticker));
        }
      })
      .catch((err) => {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : "Error cargando activos.");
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

  const handleCompare = async (e: FormEvent) => {
    e.preventDefault();
    const n = selectedTickers.length;
    if (n < 2) {
      setError("Selecciona al menos 2 activos para optimizar.");
      return;
    }

    const minWeight = Number(minWeightInput);
    const maxWeight = Number(maxWeightInput);
    const riskFreeRate = Number(riskFreeRateInput);
    const maxIterations = Number(maxIterationsInput);

    if (!Number.isFinite(minWeight) || minWeight < 0 || minWeight > 1) {
      setError("El peso mínimo por activo debe estar entre 0 y 1.");
      return;
    }
    if (!Number.isFinite(maxWeight) || maxWeight <= 0 || maxWeight > 1) {
      setError("El peso máximo por activo debe estar entre 0 y 1.");
      return;
    }
    if (minWeight > maxWeight) {
      setError("El peso mínimo por activo no puede ser mayor que el peso máximo.");
      return;
    }
    if (minWeight * n > 1.0 + 1e-9) {
      setError(`Peso mínimo inviable: ${n} activos × ${minWeight} supera 1.0 (100%).`);
      return;
    }
    if (maxWeight * n < 1.0 - 1e-9) {
      setError(`Peso máximo inviable: ${n} activos × ${maxWeight} no alcanza 1.0 (100%).`);
      return;
    }
    if (!Number.isFinite(riskFreeRate) || riskFreeRate < -10 || riskFreeRate > 50) {
      setError("La tasa libre de riesgo debe estar entre -10% y 50%.");
      return;
    }
    if (!Number.isInteger(maxIterations) || maxIterations < 100 || maxIterations > 200_000) {
      setError("Las iteraciones de Las Vegas deben ser un entero entre 100 y 200,000.");
      return;
    }

    const parsedTarget = targetSharpeInput.trim() === "" ? null : Number(targetSharpeInput);
    if (parsedTarget !== null && (!Number.isFinite(parsedTarget) || parsedTarget < -5 || parsedTarget > 10)) {
      setError("El Target Sharpe debe estar entre -5 y 10.");
      return;
    }

    const parsedSeed = seedInput.trim() === "" ? null : Number(seedInput);
    if (
      parsedSeed !== null &&
      (!Number.isInteger(parsedSeed) || parsedSeed < 0 || parsedSeed > 2_147_483_647)
    ) {
      setError("La semilla debe ser un entero entre 0 y 2,147,483,647.");
      return;
    }

    setRunning(true);
    setError(null);
    try {
      const res = await apiClient.compareOptimization({
        tickers: selectedTickers,
        period,
        step_size: stepSize,
        min_weight_per_asset: minWeight,
        max_weight_per_asset: maxWeight,
        risk_free_rate: riskFreeRate / 100,
        objective,
        target_sharpe: parsedTarget,
        max_iterations: maxIterations,
        seed: parsedSeed,
        use_shrinkage: useShrinkage,
        return_shrinkage: 0.35,
        cov_shrinkage: 0.2,
      });
      setComparison(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error ejecutando optimización.");
    } finally {
      setRunning(false);
    }
  };

  if (loadingInit) {
    return (
      <div className="flex items-center gap-2 py-12 text-sm text-slate-400">
        <Loader2 className="h-4 w-4 animate-spin text-emerald-400" />
        Cargando catálogo de activos...
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <span className="inline-flex items-center rounded-full bg-emerald-500/10 px-2.5 py-0.5 text-xs font-medium text-emerald-400 ring-1 ring-emerald-500/30">
          Optimización de Carteras · Backtracking y Las Vegas
        </span>
        <h1 className="mt-2 font-mono text-2xl font-bold tracking-tight text-white">
          Optimización de Distribuciones de Cartera
        </h1>
        <p className="mt-1 text-sm text-slate-400">
          Compara búsqueda exacta con poda (Branch-and-Bound) frente a búsqueda probabilística Las Vegas con parada temprana verificada.
        </p>
      </div>

      {assets.length < 2 ? (
        <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-5 text-sm text-amber-200">
          Se necesitan al menos <strong>2 activos</strong> en tu catálogo. Agrega más activos en{" "}
          <strong>Activos y Cartera</strong>.
        </div>
      ) : (
        <form onSubmit={handleCompare} className="oled-card rounded-2xl p-5">
          <div className="mb-4">
            <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
              1. Selecciona Activos ({selectedTickers.length} seleccionados, mínimo 2)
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
              Objetivo (Backtracking)
              <select
                value={objective}
                onChange={(e) => setObjective(e.target.value as OptimizationObjective)}
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              >
                <option value="max_sharpe">Maximizar Sharpe</option>
                <option value="min_volatility">Minimizar Volatilidad</option>
                <option value="max_return">Maximizar Retorno</option>
              </select>
            </label>

            <label className="block text-xs text-slate-400">
              Paso discreto Backtracking
              <select
                value={stepSize}
                onChange={(e) => setStepSize(Number(e.target.value))}
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              >
                <option value={0.05}>5% (alta precisión)</option>
                <option value={0.1}>10% (balanceado)</option>
                <option value={0.2}>20% (rápido)</option>
              </select>
            </label>

            <label className="block text-xs text-slate-400">
              Peso mín / máx por activo
              <div className="mt-1 flex items-center gap-2">
                <input
                  type="number"
                  min={0}
                  max={0.5}
                  step="any"
                  value={minWeightInput}
                  onChange={(e) => setMinWeightInput(e.target.value)}
                  className="w-1/2 rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-sm text-white"
                />
                <input
                  type="number"
                  min={0.1}
                  max={1}
                  step="any"
                  value={maxWeightInput}
                  onChange={(e) => setMaxWeightInput(e.target.value)}
                  className="w-1/2 rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-sm text-white"
                />
              </div>
            </label>

            <label className="block text-xs text-slate-400">
              Ventana histórica
              <select
                value={period}
                onChange={(e) => setPeriod(e.target.value as HistoryPeriod)}
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              >
                <option value="6mo">6 Meses</option>
                <option value="1y">1 Año</option>
                <option value="2y">2 Años</option>
                <option value="5y">5 Años</option>
              </select>
            </label>

            <label className="block text-xs text-slate-400">
              Target Sharpe Las Vegas (auto si vacío)
              <input
                type="number"
                min={-5}
                max={10}
                step="any"
                value={targetSharpeInput}
                onChange={(e) => setTargetSharpeInput(e.target.value)}
                placeholder="Auto: 95% del óptimo BT"
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder-slate-500"
              />
            </label>

            <label className="block text-xs text-slate-400">
              Máx. iteraciones Las Vegas
              <input
                type="number"
                min={100}
                max={200000}
                step={100}
                value={maxIterationsInput}
                onChange={(e) => setMaxIterationsInput(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              />
            </label>

            <label className="block text-xs text-slate-400">
              Tasa libre de riesgo (% anual)
              <input
                type="number"
                min={-10}
                max={50}
                step="any"
                value={riskFreeRateInput}
                onChange={(e) => setRiskFreeRateInput(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              />
            </label>

            <label className="block text-xs text-slate-400">
              Semilla Las Vegas (opcional)
              <input
                type="number"
                min={0}
                max={2147483647}
                step={1}
                value={seedInput}
                onChange={(e) => setSeedInput(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              />
            </label>
            <label className="flex items-center gap-2 text-xs text-slate-300 sm:col-span-2 lg:col-span-4">
              <input
                type="checkbox"
                checked={useShrinkage}
                onChange={(e) => setUseShrinkage(e.target.checked)}
                className="h-4 w-4 rounded border-slate-600 bg-slate-900"
              />
              <span>
                Estabilizar Markowitz con <strong>Shrinkage (James–Stein + Ledoit–Wolf)</strong> para evitar sobreponderar rachas recientes
              </span>
            </label>
          </div>

          <button
            type="submit"
            disabled={running || selectedTickers.length < 2}
            className="mt-4 inline-flex items-center gap-2 rounded-lg bg-emerald-600 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-emerald-500 disabled:opacity-50"
          >
            {running ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Ejecutando Backtracking y Las Vegas...
              </>
            ) : (
              <>
                <Play className="h-4 w-4" />
                Comparar Backtracking vs. Las Vegas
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

      {comparison && (
        <div className="space-y-5">
          {/* Tarjetas comparativas ADA */}
          <div className="grid gap-4 lg:grid-cols-2">
            {/* Backtracking Card */}
            <article className="rounded-xl border border-emerald-500/30 bg-emerald-500/5 p-5">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <GitBranch className="h-5 w-5 text-emerald-400" />
                  <h2 className="text-base font-semibold text-white">Backtracking con Poda</h2>
                </div>
                <span className="inline-flex items-center gap-1 rounded bg-slate-900 px-2.5 py-1 font-mono text-xs text-emerald-300">
                  <Clock className="h-3.5 w-3.5" />
                  {comparison.backtracking.execution_time_ms.toFixed(2)} ms
                </span>
              </div>

              <div className="mt-4 grid grid-cols-3 gap-3 text-xs">
                <div className="rounded-lg bg-slate-950/70 p-3">
                  <p className="text-slate-400">Sharpe Óptimo</p>
                  <p className="mt-1 text-lg font-bold text-emerald-400">
                    {comparison.backtracking.best_portfolio.sharpe_ratio.toFixed(4)}
                  </p>
                </div>
                <div className="rounded-lg bg-slate-950/70 p-3">
                  <p className="text-slate-400">Retorno Anual</p>
                  <p className="mt-1 text-lg font-bold text-white">
                    {(comparison.backtracking.best_portfolio.expected_return * 100).toFixed(2)}%
                  </p>
                </div>
                <div className="rounded-lg bg-slate-950/70 p-3">
                  <p className="text-slate-400">Volatilidad</p>
                  <p className="mt-1 text-lg font-bold text-amber-300">
                    {(comparison.backtracking.best_portfolio.volatility * 100).toFixed(2)}%
                  </p>
                </div>
              </div>

              <div className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-300">
                <span>Nodos visitados: <strong>{comparison.backtracking.nodes_visited.toLocaleString()}</strong></span>
                <span>Carteras válidas: <strong>{comparison.backtracking.valid_portfolios_evaluated.toLocaleString()}</strong></span>
                <span>Ramas podadas: <strong className="text-emerald-300">{comparison.backtracking.pruned_branches.toLocaleString()}</strong></span>
                {!comparison.backtracking.search_exhausted && (
                  <span className="rounded bg-amber-500/15 px-1.5 py-0.5 text-[11px] text-amber-300">
                    Búsqueda parcial (tope de nodos)
                  </span>
                )}
              </div>
            </article>

            {/* Las Vegas Card */}
            <article className="rounded-xl border border-sky-500/30 bg-sky-500/5 p-5">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Shuffle className="h-5 w-5 text-sky-400" />
                  <h2 className="text-base font-semibold text-white">Algoritmo Las Vegas</h2>
                </div>
                <span className="inline-flex items-center gap-1 rounded bg-slate-900 px-2.5 py-1 font-mono text-xs text-sky-300">
                  <Clock className="h-3.5 w-3.5" />
                  {comparison.las_vegas.execution_time_ms.toFixed(2)} ms
                </span>
              </div>

              <div className="mt-4 grid grid-cols-3 gap-3 text-xs">
                <div className="rounded-lg bg-slate-950/70 p-3">
                  <p className="text-slate-400">Sharpe Hallado</p>
                  <p className="mt-1 text-lg font-bold text-sky-400">
                    {comparison.las_vegas.best_portfolio.sharpe_ratio.toFixed(4)}
                  </p>
                </div>
                <div className="rounded-lg bg-slate-950/70 p-3">
                  <p className="text-slate-400">Retorno Anual</p>
                  <p className="mt-1 text-lg font-bold text-white">
                    {(comparison.las_vegas.best_portfolio.expected_return * 100).toFixed(2)}%
                  </p>
                </div>
                <div className="rounded-lg bg-slate-950/70 p-3">
                  <p className="text-slate-400">Volatilidad</p>
                  <p className="mt-1 text-lg font-bold text-amber-300">
                    {(comparison.las_vegas.best_portfolio.volatility * 100).toFixed(2)}%
                  </p>
                </div>
              </div>

              <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-300">
                <span className="inline-flex items-center gap-1">
                  {comparison.las_vegas.success ? (
                    <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
                  ) : (
                    <XCircle className="h-3.5 w-3.5 text-rose-400" />
                  )}
                  {comparison.las_vegas.success ? "Criterio alcanzado" : "Tope alcanzado"}
                </span>
                <span>Objetivo Sharpe: <strong>{comparison.summary.effective_target_sharpe.toFixed(4)}</strong></span>
                <span>Iteraciones: <strong className="text-sky-300">{comparison.las_vegas.iterations_used.toLocaleString()}</strong></span>
              </div>
            </article>
          </div>

          <EfficientFrontierChart
            frontierPoints={[
              ...comparison.backtracking.frontier_sample,
              ...comparison.las_vegas.frontier_sample,
            ]}
            backtrackingBest={comparison.backtracking.best_portfolio}
            lasVegasBest={comparison.las_vegas.best_portfolio}
          />

          <WeightComparisonChart
            tickers={comparison.backtracking.tickers}
            backtrackingWeights={comparison.backtracking.best_portfolio.weights}
            lasVegasWeights={comparison.las_vegas.best_portfolio.weights}
          />
        </div>
      )}
    </div>
  );
}
