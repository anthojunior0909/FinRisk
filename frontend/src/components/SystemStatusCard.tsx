import { useCallback, useEffect, useState } from "react";
import { CheckCircle2, Database, RefreshCw, Server, XCircle } from "lucide-react";
import { apiClient } from "../api/client";
import type { HealthResponse } from "../types/api";

export function SystemStatusCard() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState<boolean>(true);

  const fetchStatus = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiClient.getHealth();
      setHealth(data);
    } catch (err) {
      setHealth(null);
      setError(err instanceof Error ? err.message : "No se pudo conectar con el backend");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void fetchStatus();
  }, [fetchStatus]);

  const apiConnected = health !== null;
  const dbConnected = health?.database === "connected";

  return (
    <section className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-base font-semibold text-white">Estado del Sistema</h2>
          <p className="text-xs text-slate-400">
            Verificación en vivo de FastAPI y MySQL 8.0
          </p>
        </div>
        <button
          type="button"
          onClick={() => void fetchStatus()}
          disabled={loading}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800 px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:bg-slate-700 disabled:opacity-50"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
          Actualizar
        </button>
      </div>

      <div className="mt-4 grid gap-3 sm:grid-cols-2">
        <div className="flex items-center justify-between rounded-lg border border-slate-800 bg-slate-950/70 p-3.5">
          <div className="flex items-center gap-2.5">
            <Server className="h-4 w-4 text-sky-400" />
            <div>
              <p className="text-xs text-slate-400">Backend FastAPI</p>
              <p className="text-sm font-medium text-white">
                {loading ? "Comprobando..." : apiConnected ? `${health.service} v${health.version}` : "Sin conexión"}
              </p>
            </div>
          </div>
          {apiConnected ? (
            <CheckCircle2 className="h-5 w-5 text-emerald-400" />
          ) : (
            <XCircle className="h-5 w-5 text-rose-400" />
          )}
        </div>

        <div className="flex items-center justify-between rounded-lg border border-slate-800 bg-slate-950/70 p-3.5">
          <div className="flex items-center gap-2.5">
            <Database className="h-4 w-4 text-amber-400" />
            <div>
              <p className="text-xs text-slate-400">Base de Datos MySQL</p>
              <p className="text-sm font-medium text-white">
                {loading ? "Comprobando..." : dbConnected ? "Conectada" : "Desconectada"}
              </p>
            </div>
          </div>
          {dbConnected ? (
            <CheckCircle2 className="h-5 w-5 text-emerald-400" />
          ) : (
            <XCircle className="h-5 w-5 text-rose-400" />
          )}
        </div>
      </div>

      {error && (
        <p className="mt-3 rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-300">
          {error} — Asegúrate de ejecutar <code className="font-mono">uvicorn app.main:app --reload</code> en el backend.
        </p>
      )}
    </section>
  );
}
