import { type FormEvent, useCallback, useEffect, useRef, useState } from "react";
import {
  Activity,
  AlertCircle,
  CheckSquare,
  Clock,
  Equal,
  History,
  Layers,
  Loader2,
  Play,
  ShieldAlert,
  Trash2,
  TrendingUp,
} from "lucide-react";
import { apiClient } from "../api/client";
import { BacktestVarChart } from "../components/simulation/BacktestVarChart";
import { FanChart } from "../components/simulation/FanChart";
import { ModelComparisonChart } from "../components/simulation/ModelComparisonChart";
import { ReturnDistributionChart } from "../components/simulation/ReturnDistributionChart";
import type {
  Asset,
  BacktestResponse,
  CompareModelsResponse,
  HistoryPeriod,
  MonteCarloResponse,
  RebalanceFrequency,
  SimulationModelType,
  SimulationRunSummary,
} from "../types/api";

const HORIZON_OPTIONS = [
  { days: 63, label: "3 Meses (63d)" },
  { days: 126, label: "6 Meses (126d)" },
  { days: 252, label: "1 Año (252d)" },
  { days: 504, label: "2 Años (504d)" },
];

const SIM_COUNTS = [1_000, 5_000, 10_000, 25_000, 50_000];

export function MonteCarloPage() {
  const [assets, setAssets] = useState<Asset[]>([]);
  const [selectedWeights, setSelectedWeights] = useState<Record<string, number>>({});
  const [simName, setSimName] = useState("");
  const [initialCapitalInput, setInitialCapitalInput] = useState("10000");
  const [numSimulations, setNumSimulations] = useState(10_000);
  const [horizonDays, setHorizonDays] = useState(252);
  const [period, setPeriod] = useState<HistoryPeriod>("1y");
  const [riskFreeRateInput, setRiskFreeRateInput] = useState("4");
  const [seedInput, setSeedInput] = useState("");
  const [useAntithetic, setUseAntithetic] = useState(true);
  const [modelType, setModelType] = useState<SimulationModelType>("gbm");
  const [studentTDfInput, setStudentTDfInput] = useState("");
  const [commissionBpsInput, setCommissionBpsInput] = useState("0");
  const [rebalanceFreq, setRebalanceFreq] = useState<RebalanceFrequency>("none");
  const [taxRatePctInput, setTaxRatePctInput] = useState("0");
  const formRef = useRef<HTMLFormElement | null>(null);
  const mountedRef = useRef(true);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
    };
  }, []);

  const [result, setResult] = useState<MonteCarloResponse | null>(null);
  const [comparison, setComparison] = useState<CompareModelsResponse | null>(null);
  const [backtest, setBacktest] = useState<BacktestResponse | null>(null);
  const [historyList, setHistoryList] = useState<SimulationRunSummary[]>([]);
  const [loadingInit, setLoadingInit] = useState(true);
  const [running, setRunning] = useState(false);
  const [comparing, setComparing] = useState(false);
  const [backtesting, setBacktesting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadInitialData = useCallback(async () => {
    setLoadingInit(true);
    try {
      const [assetList, simList] = await Promise.all([
        apiClient.listAssets(),
        apiClient.listSimulations("monte_carlo"),
      ]);
      setAssets(assetList);
      setHistoryList(simList);

      if (assetList.length > 0) {
        const defaultPick = assetList.slice(0, Math.min(3, assetList.length));
        const equalPct = Number((100 / defaultPick.length).toFixed(2));
        const initWeights: Record<string, number> = {};
        defaultPick.forEach((a, i) => {
          initWeights[a.ticker] =
            i === defaultPick.length - 1
              ? Number((100 - equalPct * (defaultPick.length - 1)).toFixed(2))
              : equalPct;
        });
        setSelectedWeights(initWeights);
      }

      if (simList.length > 0) {
        const latest = await apiClient.getSimulation(simList[0].id);
        if (!mountedRef.current) return;
        setResult(latest);
      }
    } catch (err) {
      if (!mountedRef.current) return;
      setError(err instanceof Error ? err.message : "Error cargando datos iniciales.");
    } finally {
      if (mountedRef.current) setLoadingInit(false);
    }
  }, []);

  useEffect(() => {
    void loadInitialData();
  }, [loadInitialData]);

  const activeTickers = Object.keys(selectedWeights);
  const totalPct = activeTickers.reduce((acc, t) => acc + (selectedWeights[t] || 0), 0);
  const weightsValid = activeTickers.length > 0 && Math.abs(totalPct - 100) <= 0.5;

  const toggleAssetInPortfolio = (ticker: string) => {
    setSelectedWeights((prev) => {
      const next = { ...prev };
      if (ticker in next) {
        delete next[ticker];
      } else {
        next[ticker] = 0;
      }
      const keys = Object.keys(next);
      if (keys.length > 0) {
        const eq = Number((100 / keys.length).toFixed(2));
        keys.forEach((k, idx) => {
          next[k] =
            idx === keys.length - 1
              ? Number((100 - eq * (keys.length - 1)).toFixed(2))
              : eq;
        });
      }
      return next;
    });
  };

  const distributeEqually = () => {
    if (activeTickers.length === 0) return;
    const eq = Number((100 / activeTickers.length).toFixed(2));
    const next: Record<string, number> = {};
    activeTickers.forEach((k, idx) => {
      next[k] =
        idx === activeTickers.length - 1
          ? Number((100 - eq * (activeTickers.length - 1)).toFixed(2))
          : eq;
    });
    setSelectedWeights(next);
  };

  const parseNumericParams = ():
    | { error: string }
    | {
        error: null;
        initialCapital: number;
        riskFreeRate: number;
        commissionBps: number;
        taxRatePct: number;
        parsedSeed: number | null;
        parsedDf: number | null;
      } => {
    const initialCapital = Number(initialCapitalInput);
    const riskFreeRate = Number(riskFreeRateInput);
    const commissionBps = commissionBpsInput.trim() === "" ? 0 : Number(commissionBpsInput);
    const taxRatePct = taxRatePctInput.trim() === "" ? 0 : Number(taxRatePctInput);
    const parsedSeed = seedInput.trim() === "" ? null : Number(seedInput);
    const parsedDf = studentTDfInput.trim() === "" ? null : Number(studentTDfInput);

    if (!Number.isFinite(initialCapital) || initialCapital < 100) {
      return { error: "El capital inicial debe ser al menos $100 USD." };
    }
    if (!Number.isFinite(riskFreeRate) || riskFreeRate < -10 || riskFreeRate > 50) {
      return { error: "La tasa libre de riesgo debe estar entre -10% y 50%." };
    }
    if (!Number.isFinite(commissionBps) || commissionBps < 0 || commissionBps > 500) {
      return { error: "La comisión debe estar entre 0 y 500 bps." };
    }
    if (!Number.isFinite(taxRatePct) || taxRatePct < 0 || taxRatePct > 60) {
      return { error: "El impuesto sobre ganancias debe estar entre 0% y 60%." };
    }
    if (
      parsedSeed !== null &&
      (!Number.isInteger(parsedSeed) || parsedSeed < 0 || parsedSeed > 2_147_483_647)
    ) {
      return { error: "La semilla debe ser un entero entre 0 y 2,147,483,647." };
    }
    if (parsedDf !== null && (!Number.isFinite(parsedDf) || parsedDf < 2.5 || parsedDf > 100)) {
      return { error: "Los grados de libertad (ν) deben estar entre 2.5 y 100." };
    }
    return {
      error: null,
      initialCapital,
      riskFreeRate,
      commissionBps,
      taxRatePct,
      parsedSeed,
      parsedDf,
    };
  };

  const handleRunSimulation = async (e: FormEvent) => {
    e.preventDefault();
    if (!weightsValid) {
      setError("Los pesos de la cartera deben sumar 100%.");
      return;
    }
    const parsed = parseNumericParams();
    if (parsed.error !== null) {
      setError(parsed.error);
      return;
    }

    setRunning(true);
    setError(null);
    try {
      const decimalWeights: Record<string, number> = {};
      for (const [ticker, pct] of Object.entries(selectedWeights)) {
        if (pct > 0) {
          decimalWeights[ticker] = pct / 100;
        }
      }

      const response = await apiClient.runMonteCarlo({
        name: simName.trim() || undefined,
        weights: decimalWeights,
        period,
        initial_capital: parsed.initialCapital,
        num_simulations: numSimulations,
        horizon_days: horizonDays,
        risk_free_rate: parsed.riskFreeRate / 100,
        seed: parsed.parsedSeed,
        use_antithetic: useAntithetic,
        model_type: modelType,
        student_t_df: modelType === "student_t" ? parsed.parsedDf : null,
        commission_bps: parsed.commissionBps,
        rebalance_frequency: rebalanceFreq,
        capital_gains_tax_rate: parsed.taxRatePct / 100,
      });

      setResult(response);
      const updatedList = await apiClient.listSimulations("monte_carlo");
      setHistoryList(updatedList);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error ejecutando simulación.");
    } finally {
      setRunning(false);
    }
  };

  const handleCompareModels = async () => {
    if (formRef.current && !formRef.current.reportValidity()) return;
    if (!weightsValid) {
      setError("Los pesos de la cartera deben sumar 100%.");
      return;
    }
    const parsed = parseNumericParams();
    if (parsed.error !== null) {
      setError(parsed.error);
      return;
    }
    setComparing(true);
    setError(null);
    try {
      const decimalWeights: Record<string, number> = {};
      for (const [ticker, pct] of Object.entries(selectedWeights)) {
        if (pct > 0) decimalWeights[ticker] = pct / 100;
      }
      const res = await apiClient.compareSimulationModels({
        weights: decimalWeights,
        period,
        initial_capital: parsed.initialCapital,
        num_simulations: Math.min(numSimulations, 15_000),
        horizon_days: horizonDays,
        risk_free_rate: parsed.riskFreeRate / 100,
        seed: parsed.parsedSeed ?? 42,
        use_antithetic: useAntithetic,
        student_t_df: parsed.parsedDf,
      });
      setComparison(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error comparando modelos.");
    } finally {
      setComparing(false);
    }
  };

  const handleRunBacktest = async () => {
    if (formRef.current && !formRef.current.reportValidity()) return;
    if (!weightsValid) {
      setError("Los pesos de la cartera deben sumar 100%.");
      return;
    }
    setBacktesting(true);
    setError(null);
    try {
      const decimalWeights: Record<string, number> = {};
      for (const [ticker, pct] of Object.entries(selectedWeights)) {
        if (pct > 0) decimalWeights[ticker] = pct / 100;
      }
      const btModel =
        modelType === "student_t" ? "student_t" : modelType === "garch" ? "ewma" : "normal";
      const res = await apiClient.runVarBacktest({
        weights: decimalWeights,
        period: period === "6mo" ? "1y" : period,
        model: btModel,
        estimation_window: 60,
        confidence_level: 0.95,
      });
      setBacktest(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error ejecutando backtesting de VaR.");
    } finally {
      setBacktesting(false);
    }
  };

  const handleLoadSaved = async (id: number) => {
    setError(null);
    try {
      const sim = await apiClient.getSimulation(id);
      setResult(sim);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error cargando simulación.");
    }
  };

  const handleDeleteSaved = async (id: number) => {
    try {
      await apiClient.deleteSimulation(id);
      setHistoryList((prev) => prev.filter((item) => item.id !== id));
      if (result?.simulation_id === id) {
        setResult(null);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error eliminando simulación.");
    }
  };

  if (loadingInit) {
    return (
      <div className="flex items-center gap-2 py-12 text-sm text-slate-400">
        <Loader2 className="h-4 w-4 animate-spin text-emerald-400" />
        Cargando módulo Monte Carlo...
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <span className="inline-flex items-center rounded-full bg-emerald-500/10 px-2.5 py-0.5 text-xs font-medium text-emerald-400 ring-1 ring-emerald-500/30">
          Simulación Probabilística · Cholesky + GBM
        </span>
        <h1 className="mt-2 font-mono text-2xl font-bold tracking-tight text-white">
          Simulación Monte Carlo y Análisis de Riesgo
        </h1>
        <p className="mt-1 text-sm text-slate-400">
          Proyecta miles de trayectorias correlacionadas y evalúa VaR, CVaR, volatilidad anualizada y ratio de Sharpe.
        </p>
      </div>

      {assets.length === 0 ? (
        <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-5 text-sm text-amber-200">
          No hay activos guardados todavía. Dirígete primero a{" "}
          <strong>Activos y Cartera</strong> para agregar al menos un activo (ej.{" "}
          <code className="font-mono">AAPL</code>, <code className="font-mono">MSFT</code>,{" "}
          <code className="font-mono">SPY</code>).
        </div>
      ) : (
        <form ref={formRef} onSubmit={handleRunSimulation} className="grid gap-5 lg:grid-cols-12">
          {/* Panel izquierdo: Cartera y pesos */}
          <section className="oled-card rounded-2xl p-5 lg:col-span-6">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300">
                1. Composición de la Cartera
              </h2>
              <button
                type="button"
                onClick={distributeEqually}
                disabled={activeTickers.length === 0}
                className="inline-flex items-center gap-1 rounded-md border border-slate-700 bg-slate-800 px-2.5 py-1 text-xs text-slate-200 hover:bg-slate-700 disabled:opacity-40"
              >
                <Equal className="h-3.5 w-3.5" />
                Pesos Iguales
              </button>
            </div>

            <div className="mb-4 flex flex-wrap gap-2">
              {assets.map((asset) => {
                const selected = asset.ticker in selectedWeights;
                return (
                  <button
                    key={asset.id}
                    type="button"
                    onClick={() => toggleAssetInPortfolio(asset.ticker)}
                    className={`rounded-full border px-3 py-1 text-xs font-medium transition ${
                      selected
                        ? "border-emerald-500/50 bg-emerald-500/15 text-emerald-300"
                        : "border-slate-700 bg-slate-800/60 text-slate-400 hover:text-white"
                    }`}
                  >
                    {asset.ticker}
                  </button>
                );
              })}
            </div>

            <div className="space-y-3">
              {activeTickers.map((ticker) => {
                const pct = selectedWeights[ticker] ?? 0;
                return (
                  <div key={ticker} className="space-y-1">
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-mono font-semibold text-white">{ticker}</span>
                      <div className="flex items-center gap-1.5">
                        <input
                          type="number"
                          min={0}
                          max={100}
                          step="any"
                          value={pct}
                          onChange={(e) =>
                            setSelectedWeights((prev) => ({
                              ...prev,
                              [ticker]: Math.max(0, Math.min(100, Number(e.target.value) || 0)),
                            }))
                          }
                          className="w-20 rounded border border-slate-700 bg-slate-950 px-2 py-0.5 text-right font-mono text-xs text-white"
                        />
                        <span className="text-slate-400">%</span>
                      </div>
                    </div>
                    <input
                      type="range"
                      min={0}
                      max={100}
                      step={1}
                      value={pct}
                      onChange={(e) =>
                        setSelectedWeights((prev) => ({
                          ...prev,
                          [ticker]: Number(e.target.value),
                        }))
                      }
                      className="w-full accent-emerald-500"
                    />
                  </div>
                );
              })}
            </div>

            <div className="mt-4 flex items-center justify-between rounded-lg border border-slate-800 bg-slate-950/70 px-3 py-2 text-xs">
              <span className="text-slate-400">Suma total de pesos</span>
              <span
                className={`font-mono font-semibold ${
                  weightsValid ? "text-emerald-400" : "text-rose-400"
                }`}
              >
                {totalPct.toFixed(1)}% {weightsValid ? "✓" : "(debe ser 100%)"}
              </span>
            </div>
          </section>

          {/* Panel derecho: Parámetros de simulación */}
          <section className="oled-card rounded-2xl p-5 lg:col-span-6">
            <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-slate-300">
              2. Parámetros de Simulación
            </h2>

            <div className="grid gap-3 sm:grid-cols-2">
              <label className="block text-xs text-slate-400 sm:col-span-2">
                Modelo Estocástico
                <select
                  value={modelType}
                  onChange={(e) => setModelType(e.target.value as SimulationModelType)}
                  className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
                >
                  <option value="gbm">GBM Clásico (Normal Correlacionado)</option>
                  <option value="student_t">Distribución t de Student (Colas Pesadas)</option>
                  <option value="markov_regime">Regímenes de Mercado (Markov: Normal / Crisis / Recup.)</option>
                  <option value="garch">Volatilidad Dinámica GARCH(1,1)</option>
                </select>
              </label>

              {modelType === "student_t" && (
                <label className="block text-xs text-slate-400 sm:col-span-2">
                  Grados de libertad ν (auto-estimado por curtosis si se deja vacío)
                  <input
                    type="number"
                    min={3}
                    max={50}
                    step="any"
                    value={studentTDfInput}
                    onChange={(e) => setStudentTDfInput(e.target.value)}
                    placeholder="Auto (ej. 4 a 8 para colas pesadas)"
                    className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder-slate-500 focus:border-emerald-500 focus:outline-none"
                  />
                </label>
              )}

              <label className="block text-xs text-slate-400 sm:col-span-2">
                Nombre de la simulación (opcional)
                <input
                  type="text"
                  value={simName}
                  onChange={(e) => setSimName(e.target.value)}
                  placeholder="Ej. Cartera Tech Conservadora"
                  className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder-slate-500 focus:border-emerald-500 focus:outline-none"
                />
              </label>

              <label className="block text-xs text-slate-400">
                Capital inicial (USD)
                <input
                  type="number"
                  min={100}
                  step="any"
                  value={initialCapitalInput}
                  onChange={(e) => setInitialCapitalInput(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
                />
              </label>

              <label className="block text-xs text-slate-400">
                Escenarios Monte Carlo
                <select
                  value={numSimulations}
                  onChange={(e) => setNumSimulations(Number(e.target.value))}
                  className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
                >
                  {SIM_COUNTS.map((n) => (
                    <option key={n} value={n}>
                      {n.toLocaleString()} simulaciones
                    </option>
                  ))}
                </select>
              </label>

              <label className="block text-xs text-slate-400">
                Horizonte de proyección
                <select
                  value={horizonDays}
                  onChange={(e) => setHorizonDays(Number(e.target.value))}
                  className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
                >
                  {HORIZON_OPTIONS.map((opt) => (
                    <option key={opt.days} value={opt.days}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </label>

              <label className="block text-xs text-slate-400">
                Ventana histórica base
                <select
                  value={period}
                  onChange={(e) => setPeriod(e.target.value as HistoryPeriod)}
                  className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
                >
                  <option value="6mo">6 Meses</option>
                  <option value="1y">1 Año</option>
                  <option value="2y">2 Años</option>
                  <option value="5y">5 Años</option>
                </select>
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
                  className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
                />
              </label>

              <label className="block text-xs text-slate-400">
                Semilla aleatoria (opcional)
                <input
                  type="number"
                  min={0}
                  max={2147483647}
                  step={1}
                  value={seedInput}
                  onChange={(e) => setSeedInput(e.target.value)}
                  placeholder="Ej. 42"
                  className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder-slate-500 focus:border-emerald-500 focus:outline-none"
                />
              </label>
              <label className="flex items-center gap-2 text-xs text-slate-300 sm:col-span-2">
                <input
                  type="checkbox"
                  checked={useAntithetic}
                  onChange={(e) => setUseAntithetic(e.target.checked)}
                  className="h-4 w-4 rounded border-slate-600 bg-slate-900"
                />
                <span>
                  Reducción de varianza con <strong>Antithetic Variates</strong> (Z y −Z emparejados)
                </span>
              </label>

              {/* Fricciones reales de mercado */}
              <div className="grid gap-2.5 rounded-xl border border-slate-800 bg-[#080c1a] p-3 sm:col-span-2 sm:grid-cols-3">
                <label className="block text-[11px] text-slate-400">
                  Comisión (bps)
                  <input
                    type="number"
                    min={0}
                    max={500}
                    step="any"
                    value={commissionBpsInput}
                    onChange={(e) => setCommissionBpsInput(e.target.value)}
                    className="mt-1 w-full rounded-md border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-white"
                  />
                </label>
                <label className="block text-[11px] text-slate-400">
                  Rebalanceo
                  <select
                    value={rebalanceFreq}
                    onChange={(e) => setRebalanceFreq(e.target.value as RebalanceFrequency)}
                    className="mt-1 w-full rounded-md border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-white"
                  >
                    <option value="none">Sin rebalanceo</option>
                    <option value="monthly">Mensual (21d)</option>
                    <option value="quarterly">Trimestral (63d)</option>
                  </select>
                </label>
                <label className="block text-[11px] text-slate-400">
                  Impuesto ganancias (%)
                  <input
                    type="number"
                    min={0}
                    max={60}
                    step="any"
                    value={taxRatePctInput}
                    onChange={(e) => setTaxRatePctInput(e.target.value)}
                    className="mt-1 w-full rounded-md border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-white"
                  />
                </label>
              </div>
            </div>

            <div className="mt-4 flex flex-wrap gap-2">
              <button
                type="submit"
                disabled={running || comparing || backtesting || !weightsValid}
                className="flex flex-1 items-center justify-center gap-2 rounded-lg bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-emerald-500 disabled:opacity-50"
              >
                {running ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Simulando...
                  </>
                ) : (
                  <>
                    <Play className="h-4 w-4" />
                    Ejecutar Simulación
                  </>
                )}
              </button>

              <button
                type="button"
                onClick={() => void handleCompareModels()}
                disabled={running || comparing || backtesting || !weightsValid}
                className="inline-flex items-center justify-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800 px-3.5 py-2.5 text-xs font-semibold text-slate-100 transition hover:bg-slate-700 disabled:opacity-50"
              >
                {comparing ? <Loader2 className="h-4 w-4 animate-spin" /> : <Layers className="h-4 w-4" />}
                Comparar 4 Modelos
              </button>

              <button
                type="button"
                onClick={() => void handleRunBacktest()}
                disabled={running || comparing || backtesting || !weightsValid}
                className="inline-flex items-center justify-center gap-1.5 rounded-lg border border-amber-500/40 bg-amber-500/10 px-3.5 py-2.5 text-xs font-semibold text-amber-200 transition hover:bg-amber-500/20 disabled:opacity-50"
              >
                {backtesting ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <CheckSquare className="h-4 w-4" />
                )}
                Validar VaR (Kupiec)
              </button>
            </div>
          </section>
        </form>
      )}

      {error && (
        <div className="flex items-center gap-2 rounded-lg border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Resultados de la simulación */}
      {result && (
        <div className="space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-800 bg-slate-900/40 px-4 py-3 text-xs text-slate-300">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-semibold text-white">{result.name}</span>
              <span className="text-slate-500">·</span>
              <span>
                Pesos:{" "}
                {Object.entries(result.weights)
                  .map(([t, w]) => `${t} ${(w * 100).toFixed(0)}%`)
                  .join(", ")}
              </span>
              <span className="text-slate-500">·</span>
              <span>{result.historical_days_used} sesiones históricas</span>
            </div>
            <span className="inline-flex items-center gap-1 rounded bg-slate-800 px-2 py-0.5 font-mono text-emerald-300">
              <Clock className="h-3.5 w-3.5" />
              {result.execution_time_ms.toFixed(1)} ms
            </span>
          </div>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
              <p className="text-xs text-slate-400">Mediana Final (P50)</p>
              <p className="mt-1 text-lg font-bold text-white">
                ${result.risk.median_final_value.toLocaleString()}
              </p>
              <p className="mt-0.5 text-[11px] text-slate-400">
                P95: ${result.risk.p95_final_value.toLocaleString()}
              </p>
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
              <p className="text-xs text-slate-400">Retorno Esperado</p>
              <p
                className={`mt-1 flex items-center gap-1 text-lg font-bold ${
                  result.risk.expected_return >= 0 ? "text-emerald-400" : "text-rose-400"
                }`}
              >
                <TrendingUp className="h-4 w-4" />
                {(result.risk.expected_return * 100).toFixed(2)}%
              </p>
              <p className="mt-0.5 text-[11px] text-slate-400">
                Anual: {(result.risk.annualized_return * 100).toFixed(2)}%
                {result.risk.mcse_expected_return !== undefined &&
                  ` · ±${(result.risk.mcse_expected_return * 196).toFixed(2)}% (IC95)`}
              </p>
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
              <p className="text-xs text-slate-400">Volatilidad Anual</p>
              <p className="mt-1 flex items-center gap-1 text-lg font-bold text-amber-300">
                <Activity className="h-4 w-4" />
                {(result.risk.volatility * 100).toFixed(2)}%
              </p>
              <p className="mt-0.5 text-[11px] text-slate-400">
                Prob. pérdida: {(result.risk.loss_probability * 100).toFixed(1)}%
              </p>
            </div>

            <div className="rounded-xl border border-rose-500/20 bg-rose-500/5 p-4">
              <p className="text-xs text-rose-300">VaR 95%</p>
              <p className="mt-1 flex items-center gap-1 text-lg font-bold text-rose-400">
                <ShieldAlert className="h-4 w-4" />
                {(result.risk.var_95 * 100).toFixed(2)}%
              </p>
              <p className="mt-0.5 text-[11px] text-slate-400">
                ${result.risk.var_95_amount.toLocaleString()} en riesgo
              </p>
            </div>

            <div className="rounded-xl border border-rose-500/20 bg-rose-500/5 p-4">
              <p className="text-xs text-rose-300">CVaR 95% (ES)</p>
              <p className="mt-1 text-lg font-bold text-rose-400">
                {(result.risk.cvar_95 * 100).toFixed(2)}%
              </p>
              <p className="mt-0.5 text-[11px] text-slate-400">
                ${result.risk.cvar_95_amount.toLocaleString()} pérdida cola
              </p>
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
              <p className="text-xs text-slate-400">Ratio de Sharpe</p>
              <p className="mt-1 text-lg font-bold text-sky-400">
                {result.risk.sharpe_ratio.toFixed(2)}
              </p>
              <p className="mt-0.5 text-[11px] text-slate-400">
                VaR 99%: {(result.risk.var_99 * 100).toFixed(1)}%
              </p>
            </div>
          </div>

          <FanChart
            percentilePaths={result.percentile_paths}
            initialCapital={result.initial_capital}
            numSimulations={result.num_simulations}
          />

          <ReturnDistributionChart
            histogram={result.histogram}
            initialCapital={result.initial_capital}
            p5FinalValue={result.risk.p5_final_value}
          />

          {result.friction_summary && (
            <div className="oled-card rounded-2xl p-4 text-xs text-slate-300">
              <p className="font-semibold uppercase tracking-wider text-amber-300">
                Impacto de Fricciones Reales (Comisiones · Rebalanceo · Impuestos)
              </p>
              <div className="mt-2 grid gap-2.5 sm:grid-cols-4 font-mono tabular-nums">
                <div className="rounded-lg bg-[#080c1a] p-2.5">
                  <span className="font-sans text-[11px] text-slate-400">Mediana Bruta</span>
                  <p className="mt-0.5 text-sm font-bold text-slate-200">
                    ${result.friction_summary.gross_median_final.toLocaleString()}
                  </p>
                </div>
                <div className="rounded-lg bg-[#080c1a] p-2.5">
                  <span className="font-sans text-[11px] text-slate-400">Mediana Neta</span>
                  <p className="mt-0.5 text-sm font-bold text-emerald-300">
                    ${result.friction_summary.net_median_final.toLocaleString()}
                  </p>
                </div>
                <div className="rounded-lg bg-[#080c1a] p-2.5">
                  <span className="font-sans text-[11px] text-slate-400">Comisiones / Imp. Prom.</span>
                  <p className="mt-0.5 text-sm font-bold text-amber-300">
                    ${result.friction_summary.avg_commission_cost.toFixed(0)} / $
                    {result.friction_summary.avg_tax_cost.toFixed(0)}
                  </p>
                </div>
                <div className="rounded-lg bg-[#080c1a] p-2.5">
                  <span className="font-sans text-[11px] text-slate-400">Arrastre Total</span>
                  <p
                    className={`mt-0.5 text-sm font-bold ${
                      result.friction_summary.total_friction_drag_pct > 0
                        ? "text-rose-400"
                        : "text-emerald-400"
                    }`}
                  >
                    {result.friction_summary.total_friction_drag_pct > 0
                      ? `-${result.friction_summary.total_friction_drag_pct.toFixed(2)}%`
                      : result.friction_summary.total_friction_drag_pct < 0
                      ? `+${Math.abs(result.friction_summary.total_friction_drag_pct).toFixed(2)}%`
                      : "0.00%"}
                  </p>
                </div>
              </div>
            </div>
          )}

          {/* Diagnóstico del modelo estocástico */}
          {result.model_diagnostics && Object.keys(result.model_diagnostics).length > 1 && (
            <div className="oled-card rounded-2xl p-4 text-xs text-slate-300">
              <p className="font-semibold uppercase tracking-wider text-slate-400">
                Diagnóstico del Modelo ({result.model_type})
              </p>
              <div className="mt-2 flex flex-wrap gap-3 font-mono">
                {"df_used" in result.model_diagnostics && (
                  <span className="rounded bg-slate-800 px-2.5 py-1 text-emerald-300">
                    Grados de libertad ν = {String(result.model_diagnostics.df_used)}
                  </span>
                )}
                {"regime_occupancy_pct" in result.model_diagnostics &&
                  Object.entries(
                    result.model_diagnostics.regime_occupancy_pct as Record<string, number>
                  ).map(([regime, pct]) => (
                    <span key={regime} className="rounded bg-slate-800 px-2.5 py-1 text-sky-300">
                      {regime}: {pct.toFixed(1)}%
                    </span>
                  ))}
                {"garch_params" in result.model_diagnostics &&
                  Object.entries(
                    result.model_diagnostics.garch_params as Record<
                      string,
                      { alpha: number; beta: number; persistence: number }
                    >
                  ).map(([ticker, p]) => (
                    <span key={ticker} className="rounded bg-slate-800 px-2.5 py-1 text-amber-300">
                      {ticker}: α={p.alpha}, β={p.beta} (α+β={p.persistence})
                    </span>
                  ))}
              </div>
            </div>
          )}
        </div>
      )}

      {comparison && <ModelComparisonChart models={comparison.models} />}

      {backtest && <BacktestVarChart backtest={backtest} />}

      {/* Historial de simulaciones guardadas */}
      {historyList.length > 0 && (
        <section className="oled-card rounded-2xl p-5">
          <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold uppercase tracking-wider text-slate-400">
            <History className="h-4 w-4" />
            Historial de Simulaciones ({historyList.length})
          </h2>

          <div
            tabIndex={0}
            role="region"
            aria-label="Historial de simulaciones Monte Carlo"
            className="table-wrapper"
          >
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-800 uppercase text-slate-400">
                  <th className="py-2 pr-3">Nombre</th>
                  <th className="py-2 pr-3">Retorno</th>
                  <th className="py-2 pr-3">Volatilidad</th>
                  <th className="py-2 pr-3">VaR 95%</th>
                  <th className="py-2 pr-3">CVaR 95%</th>
                  <th className="py-2 pr-3">Sharpe</th>
                  <th className="py-2 pr-3">Tiempo</th>
                  <th className="py-2 text-right">Acciones</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {historyList.map((item) => {
                  const isCurrent = result?.simulation_id === item.id;
                  return (
                    <tr
                      key={item.id}
                      onClick={() => void handleLoadSaved(item.id)}
                      className={`cursor-pointer transition ${
                        isCurrent ? "bg-emerald-500/10" : "hover:bg-slate-800/40"
                      }`}
                    >
                      <td className="py-2.5 pr-3 font-medium text-white">{item.name}</td>
                      <td className="py-2.5 pr-3 font-mono text-emerald-300">
                        {item.expected_return !== null
                          ? `${(item.expected_return * 100).toFixed(2)}%`
                          : "—"}
                      </td>
                      <td className="py-2.5 pr-3 font-mono text-amber-300">
                        {item.volatility !== null
                          ? `${(item.volatility * 100).toFixed(2)}%`
                          : "—"}
                      </td>
                      <td className="py-2.5 pr-3 font-mono text-rose-300">
                        {item.var_95 !== null ? `${(item.var_95 * 100).toFixed(2)}%` : "—"}
                      </td>
                      <td className="py-2.5 pr-3 font-mono text-rose-300">
                        {item.cvar_95 !== null ? `${(item.cvar_95 * 100).toFixed(2)}%` : "—"}
                      </td>
                      <td className="py-2.5 pr-3 font-mono text-sky-300">
                        {item.sharpe_ratio !== null ? item.sharpe_ratio.toFixed(2) : "—"}
                      </td>
                      <td className="py-2.5 pr-3 font-mono text-slate-300">
                        {item.execution_time_ms !== null
                          ? `${item.execution_time_ms.toFixed(1)} ms`
                          : "—"}
                      </td>
                      <td
                        className="py-2.5 text-right"
                        onClick={(e) => e.stopPropagation()}
                      >
                        <button
                          type="button"
                          onClick={() => void handleDeleteSaved(item.id)}
                          className="rounded p-1 text-slate-400 hover:bg-rose-500/10 hover:text-rose-300"
                          title="Eliminar simulación"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}
