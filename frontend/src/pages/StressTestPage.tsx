import { type FormEvent, useEffect, useRef, useState } from "react";
import {
  AlertCircle,
  Clock,
  Equal,
  Flame,
  Layers,
  Loader2,
  Play,
  ShieldAlert,
  Sliders,
} from "lucide-react";
import { apiClient } from "../api/client";
import { CrisisBatteryChart } from "../components/stress/CrisisBatteryChart";
import { StressComparisonChart } from "../components/stress/StressComparisonChart";
import type {
  Asset,
  HistoryPeriod,
  StressBatteryResponse,
  StressScenarioPreset,
  StressTestResponse,
} from "../types/api";

export function StressTestPage() {
  const [assets, setAssets] = useState<Asset[]>([]);
  const [presets, setPresets] = useState<StressScenarioPreset[]>([]);
  const [selectedWeights, setSelectedWeights] = useState<Record<string, number>>({});
  const [selectedPresetKey, setSelectedPresetKey] = useState<string>("crisis_2008");

  // Parámetros de escenario personalizado
  const [customName, setCustomName] = useState("Crisis Sectorial Hipotética");
  const [initialDrawdownPct, setInitialDrawdownPct] = useState(-25);
  const [returnShockPct, setReturnShockPct] = useState(-10);
  const [volMultiplier, setVolMultiplier] = useState(2.0);
  const [corrShiftPct, setCorrShiftPct] = useState(50);

  // Parámetros de simulación
  const [period, setPeriod] = useState<HistoryPeriod>("1y");
  const [initialCapitalInput, setInitialCapitalInput] = useState("10000");
  const formRef = useRef<HTMLFormElement | null>(null);
  const [numSimulations, setNumSimulations] = useState(5_000);
  const [horizonDays, setHorizonDays] = useState(252);

  const [stressResult, setStressResult] = useState<StressTestResponse | null>(null);
  const [batteryResult, setBatteryResult] = useState<StressBatteryResponse | null>(null);
  const [loadingInit, setLoadingInit] = useState(true);
  const [runningSingle, setRunningSingle] = useState(false);
  const [runningBattery, setRunningBattery] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoadingInit(true);
    void Promise.all([apiClient.listAssets(), apiClient.getStressPresets()])
      .then(([assetList, presetList]) => {
        if (cancelled) return;
        setAssets(assetList);
        setPresets(presetList);
        if (assetList.length > 0) {
          const pick = assetList.slice(0, Math.min(3, assetList.length));
          const eq = Number((100 / pick.length).toFixed(2));
          const initW: Record<string, number> = {};
          pick.forEach((a, idx) => {
            initW[a.ticker] =
              idx === pick.length - 1 ? Number((100 - eq * (pick.length - 1)).toFixed(2)) : eq;
          });
          setSelectedWeights(initW);
        }
      })
      .catch((err) => {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : "Error cargando escenarios.");
      })
      .finally(() => {
        if (!cancelled) setLoadingInit(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const activeTickers = Object.keys(selectedWeights);
  const totalPct = activeTickers.reduce((sum, t) => sum + (selectedWeights[t] || 0), 0);
  const weightsValid = activeTickers.length > 0 && Math.abs(totalPct - 100) <= 0.5;

  const toggleAsset = (ticker: string) => {
    setSelectedWeights((prev) => {
      const next = { ...prev };
      if (ticker in next) delete next[ticker];
      else next[ticker] = 0;
      const keys = Object.keys(next);
      if (keys.length > 0) {
        const eq = Number((100 / keys.length).toFixed(2));
        keys.forEach((k, i) => {
          next[k] = i === keys.length - 1 ? Number((100 - eq * (keys.length - 1)).toFixed(2)) : eq;
        });
      }
      return next;
    });
  };

  const distributeEqually = () => {
    if (activeTickers.length === 0) return;
    const eq = Number((100 / activeTickers.length).toFixed(2));
    const next: Record<string, number> = {};
    activeTickers.forEach((k, i) => {
      next[k] =
        i === activeTickers.length - 1
          ? Number((100 - eq * (activeTickers.length - 1)).toFixed(2))
          : eq;
    });
    setSelectedWeights(next);
  };

  const buildDecimalWeights = (): Record<string, number> => {
    const out: Record<string, number> = {};
    for (const [t, pct] of Object.entries(selectedWeights)) {
      if (pct > 0) out[t] = pct / 100;
    }
    return out;
  };

  const handleRunSingle = async (e: FormEvent) => {
    e.preventDefault();
    if (!weightsValid) {
      setError("Los pesos de la cartera deben sumar 100%.");
      return;
    }
    const initialCapital = Number(initialCapitalInput);
    if (!Number.isFinite(initialCapital) || initialCapital < 100) {
      setError("El capital inicial debe ser al menos $100 USD.");
      return;
    }
    setRunningSingle(true);
    setError(null);
    try {
      const res = await apiClient.runStressTest({
        weights: buildDecimalWeights(),
        period,
        initial_capital: initialCapital,
        num_simulations: numSimulations,
        horizon_days: horizonDays,
        risk_free_rate: 0.04,
        seed: 42,
        preset_key: selectedPresetKey,
        custom_name: selectedPresetKey === "custom" ? customName : null,
        initial_drawdown: initialDrawdownPct / 100,
        return_shock: returnShockPct / 100,
        volatility_multiplier: volMultiplier,
        correlation_shift: corrShiftPct / 100,
      });
      setStressResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error ejecutando Stress Test.");
    } finally {
      setRunningSingle(false);
    }
  };

  const handleRunBattery = async () => {
    if (formRef.current && !formRef.current.reportValidity()) return;
    if (!weightsValid) {
      setError("Los pesos de la cartera deben sumar 100%.");
      return;
    }
    const initialCapital = Number(initialCapitalInput);
    if (!Number.isFinite(initialCapital) || initialCapital < 100) {
      setError("El capital inicial debe ser al menos $100 USD.");
      return;
    }
    setRunningBattery(true);
    setError(null);
    try {
      const res = await apiClient.runStressBattery({
        weights: buildDecimalWeights(),
        period,
        initial_capital: initialCapital,
        num_simulations: numSimulations,
        horizon_days: horizonDays,
        risk_free_rate: 0.04,
        seed: 42,
      });
      setBatteryResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error evaluando batería de crisis.");
    } finally {
      setRunningBattery(false);
    }
  };

  if (loadingInit) {
    return (
      <div className="flex items-center gap-2 py-12 text-sm text-slate-400">
        <Loader2 className="h-4 w-4 animate-spin text-emerald-400" />
        Cargando escenarios de crisis...
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <span className="inline-flex items-center rounded-full bg-rose-500/10 px-2.5 py-0.5 text-xs font-medium text-rose-300 ring-1 ring-rose-500/30">
          Pruebas de Estrés · Crisis Financieras
        </span>
        <h1 className="mt-2 font-mono text-2xl font-bold tracking-tight text-white">
          Simulador de Crisis y Escenarios Hipotéticos
        </h1>
        <p className="mt-1 text-sm text-slate-400">
          Evalúa el impacto de crisis históricas y choques hipotéticos sobre tu cartera modelando caídas súbitas, saltos de volatilidad y contagio de correlaciones.
        </p>
      </div>

      {assets.length === 0 ? (
        <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-5 text-sm text-amber-200">
          Agrega al menos un activo en <strong>Activos y Cartera</strong> para ejecutar pruebas de estrés.
        </div>
      ) : (
        <form ref={formRef} onSubmit={handleRunSingle} className="space-y-5">
          {/* Cartera + Parámetros base */}
          <div className="grid gap-5 lg:grid-cols-12">
            <section className="oled-card rounded-2xl p-5 lg:col-span-6">
              <div className="mb-3 flex items-center justify-between">
                <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300">
                  1. Cartera a Estresar
                </h2>
                <button
                  type="button"
                  onClick={distributeEqually}
                  className="inline-flex items-center gap-1 rounded-md border border-slate-700 bg-slate-800 px-2.5 py-1 text-xs text-slate-200 hover:bg-slate-700"
                >
                  <Equal className="h-3.5 w-3.5" /> Pesos Iguales
                </button>
              </div>

              <div className="mb-3 flex flex-wrap gap-2">
                {assets.map((asset) => {
                  const active = asset.ticker in selectedWeights;
                  return (
                    <button
                      key={asset.id}
                      type="button"
                      onClick={() => toggleAsset(asset.ticker)}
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

              <div className="space-y-2.5">
                {activeTickers.map((t) => (
                  <div key={t} className="flex items-center gap-3 text-xs">
                    <span className="w-16 font-mono font-semibold text-white">{t}</span>
                    <input
                      type="range"
                      min={0}
                      max={100}
                      step={1}
                      value={selectedWeights[t] ?? 0}
                      onChange={(e) =>
                        setSelectedWeights((prev) => ({ ...prev, [t]: Number(e.target.value) }))
                      }
                      className="flex-1 accent-emerald-500"
                    />
                    <span className="w-12 text-right font-mono text-slate-300">
                      {(selectedWeights[t] ?? 0).toFixed(0)}%
                    </span>
                  </div>
                ))}
              </div>

              <div className="mt-3 flex items-center justify-between rounded-lg bg-slate-950/70 px-3 py-2 text-xs">
                <span className="text-slate-400">Suma total</span>
                <span
                  className={`font-mono font-semibold ${
                    weightsValid ? "text-emerald-400" : "text-rose-400"
                  }`}
                >
                  {totalPct.toFixed(1)}%
                </span>
              </div>
            </section>

            <section className="oled-card rounded-2xl p-5 lg:col-span-6">
              <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-slate-300">
                2. Parámetros de Simulación
              </h2>
              <div className="grid gap-3 sm:grid-cols-2">
                <label className="block text-xs text-slate-400">
                  Capital Inicial (USD)
                  <input
                    type="number"
                    min={100}
                    step="any"
                    value={initialCapitalInput}
                    onChange={(e) => setInitialCapitalInput(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
                  />
                </label>
                <label className="block text-xs text-slate-400">
                  Escenarios Monte Carlo
                  <select
                    value={numSimulations}
                    onChange={(e) => setNumSimulations(Number(e.target.value))}
                    className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
                  >
                    <option value={2000}>2,000 simulaciones</option>
                    <option value={5000}>5,000 simulaciones</option>
                    <option value={10000}>10,000 simulaciones</option>
                  </select>
                </label>
                <label className="block text-xs text-slate-400">
                  Horizonte
                  <select
                    value={horizonDays}
                    onChange={(e) => setHorizonDays(Number(e.target.value))}
                    className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
                  >
                    <option value={63}>3 Meses (63d)</option>
                    <option value={126}>6 Meses (126d)</option>
                    <option value={252}>1 Año (252d)</option>
                  </select>
                </label>
                <label className="block text-xs text-slate-400">
                  Ventana histórica base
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
              </div>
            </section>
          </div>

          {/* Selector de crisis histórica o escenario personalizado */}
          <section className="oled-card rounded-2xl p-5">
            <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-slate-300">
              3. Selecciona Escenario de Crisis o Personalizado
            </h2>

            <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
              {presets.map((preset) => {
                const isSelected = selectedPresetKey === preset.key;
                return (
                  <button
                    key={preset.key}
                    type="button"
                    onClick={() => setSelectedPresetKey(preset.key)}
                    className={`rounded-xl border p-4 text-left transition ${
                      isSelected
                        ? "border-rose-500/60 bg-rose-500/10"
                        : "border-slate-800 bg-slate-950/60 hover:border-slate-700"
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="flex items-center gap-1.5 text-sm font-semibold text-white">
                        <Flame className="h-4 w-4 text-rose-400" />
                        {preset.name}
                      </span>
                    </div>
                    <p className="mt-1.5 text-xs leading-relaxed text-slate-400">
                      {preset.description}
                    </p>
                    <div className="mt-2.5 flex flex-wrap gap-1.5 text-[11px] font-mono">
                      <span className="rounded bg-slate-800 px-1.5 py-0.5 text-rose-300">
                        Caída {(preset.initial_drawdown * 100).toFixed(0)}%
                      </span>
                      <span className="rounded bg-slate-800 px-1.5 py-0.5 text-amber-300">
                        Vol {preset.volatility_multiplier}×
                      </span>
                      <span className="rounded bg-slate-800 px-1.5 py-0.5 text-sky-300">
                        Corr +{(preset.correlation_shift * 100).toFixed(0)}%
                      </span>
                    </div>
                  </button>
                );
              })}

              {/* Tarjeta para escenario hipotético personalizado */}
              <button
                type="button"
                onClick={() => setSelectedPresetKey("custom")}
                className={`rounded-xl border p-4 text-left transition ${
                  selectedPresetKey === "custom"
                    ? "border-amber-500/60 bg-amber-500/10"
                    : "border-slate-800 bg-slate-950/60 hover:border-slate-700"
                }`}
              >
                <span className="flex items-center gap-1.5 text-sm font-semibold text-white">
                  <Sliders className="h-4 w-4 text-amber-400" />
                  Escenario Hipotético Personalizado
                </span>
                <p className="mt-1.5 text-xs leading-relaxed text-slate-400">
                  Configura libremente la caída inicial, choque de retorno, multiplicador de volatilidad y contagio de correlación.
                </p>
              </button>
            </div>

            {selectedPresetKey === "custom" && (
              <div className="mt-4 grid gap-4 rounded-xl border border-amber-500/30 bg-slate-950/70 p-4 sm:grid-cols-2 lg:grid-cols-4">
                <label className="block text-xs text-slate-300 sm:col-span-2 lg:col-span-4">
                  Nombre del escenario hipotético
                  <input
                    type="text"
                    value={customName}
                    onChange={(e) => setCustomName(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-white"
                  />
                </label>

                <label className="block text-xs text-slate-300">
                  Caída inicial: <strong className="text-rose-400">{initialDrawdownPct}%</strong>
                  <input
                    type="range"
                    min={-70}
                    max={0}
                    step={1}
                    value={initialDrawdownPct}
                    onChange={(e) => setInitialDrawdownPct(Number(e.target.value))}
                    className="mt-2 w-full accent-rose-500"
                  />
                </label>

                <label className="block text-xs text-slate-300">
                  Choque retorno anual: <strong className="text-rose-400">{returnShockPct}%</strong>
                  <input
                    type="range"
                    min={-40}
                    max={10}
                    step={1}
                    value={returnShockPct}
                    onChange={(e) => setReturnShockPct(Number(e.target.value))}
                    className="mt-2 w-full accent-rose-500"
                  />
                </label>

                <label className="block text-xs text-slate-300">
                  Multiplicador volatilidad: <strong className="text-amber-300">{volMultiplier}×</strong>
                  <input
                    type="range"
                    min={1.0}
                    max={4.0}
                    step={0.1}
                    value={volMultiplier}
                    onChange={(e) => setVolMultiplier(Number(e.target.value))}
                    className="mt-2 w-full accent-amber-500"
                  />
                </label>

                <label className="block text-xs text-slate-300">
                  Contagio correlación: <strong className="text-sky-300">{corrShiftPct}%</strong>
                  <input
                    type="range"
                    min={0}
                    max={90}
                    step={5}
                    value={corrShiftPct}
                    onChange={(e) => setCorrShiftPct(Number(e.target.value))}
                    className="mt-2 w-full accent-sky-500"
                  />
                </label>
              </div>
            )}

            <div className="mt-4 flex flex-wrap gap-3">
              <button
                type="submit"
                disabled={runningSingle || runningBattery || !weightsValid}
                className="inline-flex items-center gap-2 rounded-lg bg-rose-600 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-rose-500 disabled:opacity-50"
              >
                {runningSingle ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Play className="h-4 w-4" />
                )}
                Simular Escenario Seleccionado
              </button>

              <button
                type="button"
                onClick={() => void handleRunBattery()}
                disabled={runningSingle || runningBattery || !weightsValid}
                className="inline-flex items-center gap-2 rounded-lg border border-slate-700 bg-slate-800 px-5 py-2.5 text-sm font-semibold text-slate-100 transition hover:bg-slate-700 disabled:opacity-50"
              >
                {runningBattery ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Layers className="h-4 w-4" />
                )}
                Evaluar Batería Completa (5 Crisis)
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

      {/* Resultados del escenario individual */}
      {stressResult && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-800 bg-slate-900/50 px-4 py-3 text-xs">
            <span className="font-semibold text-white">
              Resultado: {stressResult.scenario.name}
            </span>
            <span className="inline-flex items-center gap-1 font-mono text-emerald-300">
              <Clock className="h-3.5 w-3.5" />
              {stressResult.execution_time_ms.toFixed(1)} ms
            </span>
          </div>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
              <p className="text-xs text-slate-400">Impacto en Mediana Final</p>
              <p
                className={`mt-1 text-xl font-bold ${
                  stressResult.impact.median_delta_pct >= 0
                    ? "text-emerald-400"
                    : "text-rose-400"
                }`}
              >
                {stressResult.impact.median_delta_pct >= 0 ? "+" : ""}
                {stressResult.impact.median_delta_pct.toFixed(2)}%
              </p>
              <p className="mt-0.5 text-[11px] text-slate-400">
                Base ${stressResult.baseline_risk.median_final_value.toLocaleString()} → Crisis $
                {stressResult.stressed_risk.median_final_value.toLocaleString()}
              </p>
            </div>

            <div className="rounded-xl border border-rose-500/25 bg-rose-500/5 p-4">
              <p className="text-xs text-rose-300">VaR 95% bajo Crisis</p>
              <p className="mt-1 flex items-center gap-1.5 text-xl font-bold text-rose-400">
                <ShieldAlert className="h-4 w-4" />
                {(stressResult.stressed_risk.var_95 * 100).toFixed(2)}%
              </p>
              <p className="mt-0.5 text-[11px] text-slate-400">
                Δ {stressResult.impact.var_95_delta >= 0 ? "+" : ""}
                {(stressResult.impact.var_95_delta * 100).toFixed(2)} pts vs Base
              </p>
            </div>

            <div className="rounded-xl border border-rose-500/25 bg-rose-500/5 p-4">
              <p className="text-xs text-rose-300">CVaR 95% (Cola Extrema)</p>
              <p className="mt-1 text-xl font-bold text-rose-400">
                {(stressResult.stressed_risk.cvar_95 * 100).toFixed(2)}%
              </p>
              <p className="mt-0.5 text-[11px] text-slate-400">
                Δ {stressResult.impact.cvar_95_delta >= 0 ? "+" : ""}
                {(stressResult.impact.cvar_95_delta * 100).toFixed(2)} pts vs Base
              </p>
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
              <p className="text-xs text-slate-400">Probabilidad de Pérdida</p>
              <p className="mt-1 text-xl font-bold text-amber-300">
                {(stressResult.stressed_risk.loss_probability * 100).toFixed(1)}%
              </p>
              <p className="mt-0.5 text-[11px] text-slate-400">
                Volatilidad crisis: {(stressResult.stressed_risk.volatility * 100).toFixed(1)}%
              </p>
            </div>
          </div>

          <StressComparisonChart
            baseline={stressResult.baseline_percentiles}
            stressed={stressResult.stressed_percentiles}
            initialCapital={stressResult.initial_capital}
            scenarioName={stressResult.scenario.name}
          />
        </div>
      )}

      {/* Resultados de batería completa */}
      {batteryResult && (
        <CrisisBatteryChart
          scenarios={batteryResult.scenarios}
          mostSevere={batteryResult.most_severe_scenario}
        />
      )}
    </div>
  );
}
