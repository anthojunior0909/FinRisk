import { useCallback, useEffect, useRef, useState } from "react";
import { CheckCircle2, HardDrive, RefreshCw, Server, XCircle } from "lucide-react";
import { apiClient } from "../api/client";
import type { HealthResponse } from "../types/api";

export function SystemStatusCard() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const mountedRef = useRef(true);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
    };
  }, []);

  const fetchStatus = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiClient.getHealth();
      if (!mountedRef.current) return;
      setHealth(data);
    } catch (err) {
      if (!mountedRef.current) return;
      setHealth(null);
      setError(err instanceof Error ? err.message : "No se pudo conectar con el servidor");
    } finally {
      if (mountedRef.current) setLoading(false);
    }
  }, []);

  useEffect(() => {
    void fetchStatus();
  }, [fetchStatus]);

  const apiConnected = health !== null;
  const storageReady = health?.storage === "ready";

  return (
    <section className="oled-card rounded-2xl p-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300">
            Estado del Sistema
          </h2>
          <p className="mt-0.5 text-xs text-slate-400">
            Disponibilidad del motor de cálculo y de la caché local de datos
          </p>
        </div>
        <button
          type="button"
          onClick={() => void fetchStatus()}
          disabled={loading}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700/80 bg-[#1a1e2f] px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:border-emerald-500/40 hover:text-white disabled:opacity-50"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
          Comprobar
        </button>
      </div>

      <div className="mt-4 grid gap-3 sm:grid-cols-2">
        <div className="flex items-center justify-between rounded-xl border border-slate-800/90 bg-[#080c1a] p-4">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-sky-500/10 text-sky-400 ring-1 ring-sky-500/20">
              <Server className="h-4 w-4" aria-hidden="true" />
            </div>
            <div>
              <p className="text-[11px] uppercase tracking-wider text-slate-400">
                Motor de Cálculo
              </p>
              <p className="font-mono text-sm font-semibold text-white">
                {loading
                  ? "Comprobando..."
                  : apiConnected
                  ? `${health.service} v${health.version}`
                  : "Sin conexión"}
              </p>
            </div>
          </div>
          {apiConnected ? (
            <CheckCircle2 className="h-5 w-5 text-emerald-400" aria-label="API conectada" />
          ) : (
            <XCircle className="h-5 w-5 text-rose-400" aria-label="API desconectada" />
          )}
        </div>

        <div className="flex items-center justify-between rounded-xl border border-slate-800/90 bg-[#080c1a] p-4">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-emerald-500/10 text-emerald-400 ring-1 ring-emerald-500/20">
              <HardDrive className="h-4 w-4" aria-hidden="true" />
            </div>
            <div>
              <p className="text-[11px] uppercase tracking-wider text-slate-400">
                Caché Local de Mercado
              </p>
              <p className="font-mono text-sm font-semibold text-white">
                {loading ? "Comprobando..." : storageReady ? "Activa y lista" : "No disponible"}
              </p>
            </div>
          </div>
          {storageReady ? (
            <CheckCircle2 className="h-5 w-5 text-emerald-400" aria-label="Caché lista" />
          ) : (
            <XCircle className="h-5 w-5 text-rose-400" aria-label="Caché no disponible" />
          )}
        </div>
      </div>

      {error && (
        <p className="mt-3 rounded-xl border border-rose-500/30 bg-rose-500/10 px-3.5 py-2.5 text-xs text-rose-300">
          {error} — Asegúrate de iniciar el backend en el puerto 8000.
        </p>
      )}
    </section>
  );
}
