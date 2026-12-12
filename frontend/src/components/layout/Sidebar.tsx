import {
  Activity,
  BarChart3,
  Cpu,
  Flame,
  LayoutDashboard,
  LineChart,
  SlidersHorizontal,
} from "lucide-react";
import type { ModuleKey } from "../../types/api";

interface SidebarProps {
  activeModule: ModuleKey;
  onSelect: (module: ModuleKey) => void;
}

const NAV_ITEMS: { key: ModuleKey; label: string; phase: string; icon: typeof LayoutDashboard }[] = [
  { key: "dashboard", label: "Dashboard", phase: "Fase 1", icon: LayoutDashboard },
  { key: "assets", label: "Activos y Cartera", phase: "Fase 2", icon: LineChart },
  { key: "monte-carlo", label: "Monte Carlo y Riesgo", phase: "Fase 3", icon: Activity },
  { key: "optimization", label: "Backtracking / Las Vegas", phase: "Fase 4", icon: SlidersHorizontal },
  { key: "stress-test", label: "Crisis y Escenarios", phase: "Fase 5", icon: Flame },
  { key: "benchmarks", label: "Paralelismo y Tiempos", phase: "Fase 6", icon: Cpu },
];

export function Sidebar({ activeModule, onSelect }: SidebarProps) {
  return (
    <aside className="flex w-68 flex-col border-r border-slate-800 bg-slate-900/70 p-4">
      <div className="mb-8 flex items-center gap-3 px-2">
        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-500/15 text-emerald-400 ring-1 ring-emerald-500/30">
          <BarChart3 className="h-5 w-5" />
        </div>
        <div>
          <h1 className="text-lg font-bold tracking-tight text-white">FinRisk</h1>
          <p className="text-xs text-slate-400">Análisis Probabilístico</p>
        </div>
      </div>

      <nav className="flex flex-1 flex-col gap-1.5">
        {NAV_ITEMS.map(({ key, label, phase, icon: Icon }) => {
          const isActive = activeModule === key;
          return (
            <button
              key={key}
              type="button"
              onClick={() => onSelect(key)}
              className={`flex items-center justify-between rounded-lg px-3 py-2.5 text-left text-sm transition ${
                isActive
                  ? "bg-emerald-500/15 font-medium text-emerald-300 ring-1 ring-emerald-500/30"
                  : "text-slate-300 hover:bg-slate-800/80 hover:text-white"
              }`}
            >
              <span className="flex items-center gap-2.5">
                <Icon className="h-4 w-4 shrink-0" />
                <span>{label}</span>
              </span>
              <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] font-medium text-slate-400">
                {phase}
              </span>
            </button>
          );
        })}
      </nav>

      <div className="mt-6 rounded-lg border border-slate-800 bg-slate-950/60 p-3 text-xs text-slate-400">
        <p className="font-medium text-slate-300">Stack Técnico</p>
        <p className="mt-1">React · FastAPI · NumPy · SciPy · MySQL</p>
      </div>
    </aside>
  );
}
