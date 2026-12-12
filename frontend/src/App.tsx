import { useState } from "react";
import { Menu } from "lucide-react";
import { NAV_ITEMS, Sidebar } from "./components/layout/Sidebar";
import { AssetsPage } from "./pages/AssetsPage";
import { BenchmarksPage } from "./pages/BenchmarksPage";
import { DashboardPage } from "./pages/DashboardPage";
import { MonteCarloPage } from "./pages/MonteCarloPage";
import { OptimizationPage } from "./pages/OptimizationPage";
import { StressTestPage } from "./pages/StressTestPage";
import type { ModuleKey } from "./types/api";

export default function App() {
  const [activeModule, setActiveModule] = useState<ModuleKey>("dashboard");
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const activeNav = NAV_ITEMS.find((item) => item.key === activeModule);

  return (
    <div className="flex min-h-screen bg-[#020617] text-slate-100">
      <Sidebar
        activeModule={activeModule}
        onSelect={setActiveModule}
        mobileOpen={mobileMenuOpen}
        onCloseMobile={() => setMobileMenuOpen(false)}
      />

      <div className="flex min-w-0 flex-1 flex-col">
        {/* Barra superior compacta (móvil + contexto en escritorio) */}
        <header className="sticky top-0 z-30 flex items-center justify-between border-b border-slate-800/80 bg-[#020617]/85 px-4 py-3 backdrop-blur-md sm:px-8">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileMenuOpen(true)}
              aria-label="Abrir menú de navegación"
              className="rounded-lg border border-slate-800 bg-[#0e1223] p-2 text-slate-300 hover:text-white lg:hidden"
            >
              <Menu className="h-4 w-4" />
            </button>
            <div className="flex items-center gap-2 text-xs">
              <span className="font-mono font-semibold text-emerald-400">FinRisk</span>
              <span className="text-slate-600">/</span>
              <span className="font-medium text-slate-200">{activeNav?.label}</span>
            </div>
          </div>

          <span className="hidden rounded-full border border-slate-800 bg-[#0e1223] px-3 py-1 font-mono text-[11px] text-slate-400 sm:inline-flex">
            {activeNav?.subtitle}
          </span>
        </header>

        <main className="flex-1 overflow-y-auto px-4 py-6 sm:px-8 sm:py-8">
          <div key={activeModule} className="animate-finrisk-in mx-auto max-w-6xl">
            {activeModule === "dashboard" ? (
              <DashboardPage onNavigate={setActiveModule} />
            ) : activeModule === "assets" ? (
              <AssetsPage />
            ) : activeModule === "monte-carlo" ? (
              <MonteCarloPage />
            ) : activeModule === "optimization" ? (
              <OptimizationPage />
            ) : activeModule === "stress-test" ? (
              <StressTestPage />
            ) : (
              <BenchmarksPage />
            )}
          </div>
        </main>
      </div>
    </div>
  );
}
