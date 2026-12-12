import {
  Activity,
  BarChart3,
  Cpu,
  Flame,
  LayoutDashboard,
  LineChart,
  SlidersHorizontal,
  X,
} from "lucide-react";
import type { ModuleKey } from "../../types/api";

interface SidebarProps {
  activeModule: ModuleKey;
  onSelect: (module: ModuleKey) => void;
  mobileOpen?: boolean;
  onCloseMobile?: () => void;
}

export const NAV_ITEMS: {
  key: ModuleKey;
  label: string;
  subtitle: string;
  icon: typeof LayoutDashboard;
}[] = [
  {
    key: "dashboard",
    label: "Resumen",
    subtitle: "Vista general y estado",
    icon: LayoutDashboard,
  },
  {
    key: "assets",
    label: "Activos y Cartera",
    subtitle: "Precios históricos y caché",
    icon: LineChart,
  },
  {
    key: "monte-carlo",
    label: "Monte Carlo y Riesgo",
    subtitle: "VaR · CVaR · Volatilidad",
    icon: Activity,
  },
  {
    key: "optimization",
    label: "Optimización",
    subtitle: "Backtracking y Las Vegas",
    icon: SlidersHorizontal,
  },
  {
    key: "stress-test",
    label: "Pruebas de Estrés",
    subtitle: "Crisis y escenarios",
    icon: Flame,
  },
  {
    key: "benchmarks",
    label: "Rendimiento",
    subtitle: "Paralelismo y tiempos",
    icon: Cpu,
  },
];

export function Sidebar({
  activeModule,
  onSelect,
  mobileOpen = false,
  onCloseMobile,
}: SidebarProps) {
  const handleSelect = (key: ModuleKey) => {
    onSelect(key);
    onCloseMobile?.();
  };

  const navContent = (
    <div className="flex h-full flex-col bg-[#080c1a] p-4">
      <div className="mb-7 flex items-center justify-between px-1.5">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-500/15 text-emerald-400 shadow-[0_0_20px_-4px_rgba(34,197,94,0.45)] ring-1 ring-emerald-500/35">
            <BarChart3 className="h-5 w-5" aria-hidden="true" />
          </div>
          <div>
            <h1 className="font-mono text-base font-bold tracking-tight text-white">
              FinRisk
            </h1>
            <p className="text-[11px] text-slate-400">Análisis de Riesgo</p>
          </div>
        </div>
        {onCloseMobile && (
          <button
            type="button"
            onClick={onCloseMobile}
            aria-label="Cerrar menú de navegación"
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white lg:hidden"
          >
            <X className="h-5 w-5" />
          </button>
        )}
      </div>

      <p className="mb-2 px-2 text-[10px] font-semibold uppercase tracking-widest text-slate-500">
        Navegación
      </p>

      <nav className="flex flex-1 flex-col gap-1" aria-label="Navegación principal">
        {NAV_ITEMS.map(({ key, label, subtitle, icon: Icon }) => {
          const isActive = activeModule === key;
          return (
            <button
              key={key}
              type="button"
              onClick={() => handleSelect(key)}
              aria-current={isActive ? "page" : undefined}
              className={`group relative flex items-center gap-3 rounded-xl px-3 py-2.5 text-left transition duration-150 ${
                isActive
                  ? "bg-emerald-500/12 text-white ring-1 ring-emerald-500/35"
                  : "text-slate-300 hover:bg-slate-800/60 hover:text-white"
              }`}
            >
              {isActive && (
                <span
                  aria-hidden="true"
                  className="absolute left-0 top-2 bottom-2 w-1 rounded-r-full bg-emerald-400"
                />
              )}
              <Icon
                aria-hidden="true"
                className={`h-4 w-4 shrink-0 transition ${
                  isActive ? "text-emerald-400" : "text-slate-400 group-hover:text-slate-200"
                }`}
              />
              <span className="truncate">
                <span className="block truncate text-sm font-medium leading-tight">
                  {label}
                </span>
                <span className="block truncate text-[11px] text-slate-500">
                  {subtitle}
                </span>
              </span>
            </button>
          );
        })}
      </nav>

      <div className="mt-6 rounded-xl border border-slate-800/80 bg-[#0e1223] p-3.5 text-xs">
        <div className="flex items-center justify-between">
          <span className="font-mono text-[11px] font-semibold text-slate-200">
            FinRisk Analytics
          </span>
          <span className="inline-flex items-center gap-1 font-mono text-[10px] text-emerald-400">
            <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
            Activo
          </span>
        </div>
        <p className="mt-1 text-[11px] leading-relaxed text-slate-400">
          Simulador probabilístico de carteras y riesgo financiero.
        </p>
      </div>
    </div>
  );

  return (
    <>
      <aside className="hidden w-72 shrink-0 border-r border-slate-800/80 lg:block">
        <div className="sticky top-0 h-screen overflow-y-auto">{navContent}</div>
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden" role="dialog" aria-modal="true">
          <div
            className="fixed inset-0 bg-black/70 backdrop-blur-xs"
            onClick={onCloseMobile}
            aria-hidden="true"
          />
          <div className="relative z-10 w-72 max-w-[85vw] border-r border-slate-800 shadow-2xl">
            {navContent}
          </div>
        </div>
      )}
    </>
  );
}
