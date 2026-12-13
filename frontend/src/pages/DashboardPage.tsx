import { useEffect, useState } from "react";
import {
  Activity,
  ArrowUpRight,
  Cpu,
  Flame,
  HardDrive,
  History,
  LineChart,
  SlidersHorizontal,
} from "lucide-react";
import { apiClient } from "../api/client";
import { SystemStatusCard } from "../components/SystemStatusCard";
import type { ModuleKey } from "../types/api";

interface DashboardPageProps {
  onNavigate?: (module: ModuleKey) => void;
}

const MODULE_CARDS: {
  key: ModuleKey;
  tag: string;
  title: string;
  description: string;
  accent: string;
  icon: typeof LineChart;
}[] = [
  {
    key: "assets",
    tag: "Mercado",
    title: "Activos y Precios Históricos",
    description:
      "Consulta tickers de Yahoo Finance con almacenamiento en caché local y comparativa normalizada base 100.",
    accent: "text-emerald-400 bg-emerald-500/10 ring-emerald-500/25",
    icon: LineChart,
  },
  {
    key: "monte-carlo",
    tag: "Simulación",
    title: "Monte Carlo, VaR y CVaR",
    description:
      "Simula miles de trayectorias correlacionadas (Cholesky + GBM) y visualiza Fan Chart y cola de riesgo.",
    accent: "text-sky-400 bg-sky-500/10 ring-sky-500/25",
    icon: Activity,
  },
  {
    key: "optimization",
    tag: "Optimización",
    title: "Backtracking y Las Vegas",
    description:
      "Encuentra asignaciones óptimas con poda Branch-and-Bound y búsqueda aleatoria verificada sobre la Frontera Eficiente.",
    accent: "text-violet-400 bg-violet-500/10 ring-violet-500/25",
    icon: SlidersHorizontal,
  },
  {
    key: "stress-test",
    tag: "Estrés",
    title: "Crisis y Escenarios Hipotéticos",
    description:
      "Somete tu cartera a crisis históricas o choques personalizados con contagio de correlaciones y saltos de volatilidad.",
    accent: "text-rose-400 bg-rose-500/10 ring-rose-500/25",
    icon: Flame,
  },
  {
    key: "benchmarks",
    tag: "Desempeño",
    title: "Paralelismo y Tiempos",
    description:
      "Mide Speedup, Eficiencia y Throughput multi-núcleo comparando los algoritmos sobre datos reales.",
    accent: "text-amber-400 bg-amber-500/10 ring-amber-500/25",
    icon: Cpu,
  },
];

export function DashboardPage({ onNavigate }: DashboardPageProps) {
  const [cachedAssets, setCachedAssets] = useState<number | null>(null);
  const [totalSimulations, setTotalSimulations] = useState<number | null>(null);
  const [cpuCores, setCpuCores] = useState<number | null>(null);

  useEffect(() => {
    let cancelled = false;
    void Promise.allSettled([
      apiClient.listAssets(),
      apiClient.getHealth(),
      apiClient.getSystemInfo(),
    ]).then(([assetsRes, healthRes, sysRes]) => {
      if (cancelled) return;
      if (assetsRes.status === "fulfilled") setCachedAssets(assetsRes.value.length);
      if (healthRes.status === "fulfilled") {
        setTotalSimulations(healthRes.value.simulations_count ?? 0);
      }
      if (sysRes.status === "fulfilled") setCpuCores(sysRes.value.cpu_count);
    });
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div className="animate-finrisk-in space-y-6">
      <section className="oled-card relative overflow-hidden rounded-2xl p-6 sm:p-7">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -right-24 -top-24 h-64 w-64 rounded-full bg-emerald-500/10 blur-3xl"
        />
        <div className="relative flex flex-wrap items-end justify-between gap-6">
          <div className="max-w-2xl">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-500/10 px-3 py-1 font-mono text-[11px] font-medium text-emerald-300 ring-1 ring-emerald-500/30">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
              Plataforma de Análisis Cuantitativo
            </span>
            <h1 className="mt-3 font-mono text-2xl font-bold tracking-tight text-white sm:text-3xl">
              Análisis Probabilístico de Riesgo Financiero
            </h1>
            <p className="mt-2 text-sm leading-relaxed text-slate-400">
              Simula carteras mediante{" "}
              <strong className="font-medium text-slate-200">Monte Carlo</strong>, optimiza pesos con{" "}
              <strong className="font-medium text-slate-200">Backtracking</strong> y{" "}
              <strong className="font-medium text-slate-200">Las Vegas</strong>, ejecuta{" "}
              <strong className="font-medium text-slate-200">pruebas de estrés</strong> y evalúa el{" "}
              <strong className="font-medium text-slate-200">paralelismo multi-núcleo</strong>.
            </p>
          </div>

          <div className="grid grid-cols-3 gap-2.5 sm:gap-3">
            <div className="rounded-xl border border-slate-800 bg-[#080c1a] px-3.5 py-2.5 text-center">
              <div className="flex items-center justify-center gap-1 text-[10px] uppercase tracking-wider text-slate-400">
                <HardDrive className="h-3 w-3 text-emerald-400" aria-hidden="true" />
                Activos
              </div>
              <p className="mt-1 font-mono text-lg font-bold tabular-nums text-white">
                {cachedAssets ?? "—"}
              </p>
            </div>
            <div className="rounded-xl border border-slate-800 bg-[#080c1a] px-3.5 py-2.5 text-center">
              <div className="flex items-center justify-center gap-1 text-[10px] uppercase tracking-wider text-slate-400">
                <History className="h-3 w-3 text-sky-400" aria-hidden="true" />
                Análisis
              </div>
              <p className="mt-1 font-mono text-lg font-bold tabular-nums text-white">
                {totalSimulations ?? "—"}
              </p>
            </div>
            <div className="rounded-xl border border-slate-800 bg-[#080c1a] px-3.5 py-2.5 text-center">
              <div className="flex items-center justify-center gap-1 text-[10px] uppercase tracking-wider text-slate-400">
                <Cpu className="h-3 w-3 text-amber-400" aria-hidden="true" />
                CPU
              </div>
              <p className="mt-1 font-mono text-lg font-bold tabular-nums text-white">
                {cpuCores ? `${cpuCores}c` : "—"}
              </p>
            </div>
          </div>
        </div>
      </section>

      <SystemStatusCard />

      <div>
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-xs font-semibold uppercase tracking-widest text-slate-400">
            Herramientas de Análisis
          </h2>
          <span className="text-xs text-slate-500">Selecciona un módulo para comenzar</span>
        </div>
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {MODULE_CARDS.map(({ key, tag, title, description, accent, icon: Icon }) => (
            <button
              key={key}
              type="button"
              onClick={() => onNavigate?.(key)}
              className="oled-card oled-card-hover group flex flex-col justify-between rounded-2xl p-5 text-left"
            >
              <div>
                <div className="flex items-center justify-between">
                  <div
                    className={`flex h-10 w-10 items-center justify-center rounded-xl ring-1 ${accent}`}
                  >
                    <Icon className="h-5 w-5" aria-hidden="true" />
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="rounded-md bg-[#1a1e2f] px-2 py-0.5 font-mono text-[11px] font-medium text-slate-300">
                      {tag}
                    </span>
                    <ArrowUpRight
                      aria-hidden="true"
                      className="h-4 w-4 text-slate-500 transition group-hover:translate-x-0.5 group-hover:-translate-y-0.5 group-hover:text-emerald-400"
                    />
                  </div>
                </div>
                <h3 className="mt-4 text-base font-semibold text-white group-hover:text-emerald-300">
                  {title}
                </h3>
                <p className="mt-1.5 text-xs leading-relaxed text-slate-400">{description}</p>
              </div>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
