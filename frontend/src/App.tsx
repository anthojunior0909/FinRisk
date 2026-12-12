import { useState } from "react";
import { Sidebar } from "./components/layout/Sidebar";
import { AssetsPage } from "./pages/AssetsPage";
import { BenchmarksPage } from "./pages/BenchmarksPage";
import { DashboardPage } from "./pages/DashboardPage";
import { MonteCarloPage } from "./pages/MonteCarloPage";
import { OptimizationPage } from "./pages/OptimizationPage";
import { StressTestPage } from "./pages/StressTestPage";
import type { ModuleKey } from "./types/api";

export default function App() {
  const [activeModule, setActiveModule] = useState<ModuleKey>("dashboard");

  return (
    <div className="flex min-h-screen bg-slate-950 text-slate-100">
      <Sidebar activeModule={activeModule} onSelect={setActiveModule} />

      <main className="flex-1 overflow-y-auto p-8">
        <div className="mx-auto max-w-6xl">
          {activeModule === "dashboard" ? (
            <DashboardPage />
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
  );
}
