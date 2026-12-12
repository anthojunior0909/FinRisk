import { Activity, Cpu, Flame, LineChart, SlidersHorizontal } from "lucide-react";
import { SystemStatusCard } from "../components/SystemStatusCard";

const ROADMAP_CARDS = [
  {
    phase: "Fase 2",
    title: "Activos y Caché Histórico",
    description:
      "Búsqueda de tickers vía Yahoo Finance (yfinance) con almacenamiento local en MySQL para evitar consultas redundantes.",
    icon: LineChart,
  },
  {
    phase: "Fase 3",
    title: "Monte Carlo, VaR y CVaR",
    description:
      "Simulación de miles de trayectorias correlacionadas y cálculo probabilístico de volatilidad, VaR y CVaR.",
    icon: Activity,
  },
  {
    phase: "Fase 4",
    title: "Backtracking y Las Vegas",
    description:
      "Búsqueda exacta y aleatoria de distribuciones óptimas de inversión maximizando el retorno ajustado al riesgo.",
    icon: SlidersHorizontal,
  },
  {
    phase: "Fase 5",
    title: "Crisis y Stress Testing",
    description:
      "Evaluación de carteras bajo choques históricos e hipotéticos de mercado con incrementos de volatilidad.",
    icon: Flame,
  },
  {
    phase: "Fase 6",
    title: "Paralelismo y Benchmarks",
    description:
      "Comparativa de tiempos de ejecución y speedup entre implementaciones secuenciales y paralelas.",
    icon: Cpu,
  },
];

export function DashboardPage() {
  return (
    <div className="space-y-6">
      <div>
        <span className="inline-flex items-center rounded-full bg-emerald-500/10 px-2.5 py-0.5 text-xs font-medium text-emerald-400 ring-1 ring-emerald-500/30">
          FinRisk · 6 Módulos Operativos (Fases 1–6)
        </span>
        <h1 className="mt-2 text-2xl font-bold tracking-tight text-white">
          Bienvenido a FinRisk
        </h1>
        <p className="mt-1 text-sm text-slate-400">
          Plataforma de simulación de inversiones y análisis probabilístico de riesgo financiero.
        </p>
      </div>

      <SystemStatusCard />

      <div>
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-slate-400">
          Módulos del Proyecto
        </h2>
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {ROADMAP_CARDS.map(({ phase, title, description, icon: Icon }) => (
            <article
              key={phase}
              className="rounded-xl border border-slate-800 bg-slate-900/50 p-4 transition hover:border-slate-700"
            >
              <div className="flex items-center justify-between">
                <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-slate-800 text-emerald-400">
                  <Icon className="h-4 w-4" />
                </div>
                <span className="rounded bg-slate-800 px-2 py-0.5 text-xs font-medium text-slate-300">
                  {phase}
                </span>
              </div>
              <h3 className="mt-3 text-sm font-semibold text-white">{title}</h3>
              <p className="mt-1 text-xs leading-relaxed text-slate-400">{description}</p>
            </article>
          ))}
        </div>
      </div>
    </div>
  );
}
