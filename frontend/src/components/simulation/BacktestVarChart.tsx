import { useMemo } from "react";
import {
  Bar,
  CartesianGrid,
  Cell,
  ComposedChart,
  Legend,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { CheckCircle2, ShieldAlert, XCircle } from "lucide-react";
import type { BacktestResponse } from "../../types/api";

interface BacktestVarChartProps {
  backtest: BacktestResponse;
}

export function BacktestVarChart({ backtest }: BacktestVarChartProps) {
  const chartData = useMemo(
    () =>
      backtest.points.map((p) => ({
        date: p.date,
        actualPct: Number((p.actual_return * 100).toFixed(2)),
        negVarPct: Number((-p.predicted_var * 100).toFixed(2)),
        isViolation: p.is_violation,
      })),
    [backtest.points]
  );

  const zoneStyle =
    backtest.basel_zone === "green"
      ? "bg-emerald-500/15 text-emerald-300 ring-emerald-500/30"
      : backtest.basel_zone === "yellow"
      ? "bg-amber-500/15 text-amber-300 ring-amber-500/30"
      : "bg-rose-500/15 text-rose-300 ring-rose-500/30";

  const zoneLabel =
    backtest.basel_zone === "green"
      ? "Basilea: Zona Verde"
      : backtest.basel_zone === "yellow"
      ? "Basilea: Zona Amarilla"
      : "Basilea: Zona Roja";

  return (
    <div className="oled-card rounded-2xl p-5">
      <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
        <div>
          <h3 className="text-base font-semibold text-white">
            Backtesting Out-of-Sample de VaR ({(backtest.confidence_level * 100).toFixed(0)}%) — Prueba de Kupiec
          </h3>
          <p className="text-xs text-slate-400">
            Ventana móvil de {backtest.estimation_window} días · {backtest.total_observations} sesiones evaluadas sin data leakage
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          <span
            className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 font-medium ring-1 ${
              backtest.kupiec_passed
                ? "bg-emerald-500/15 text-emerald-300 ring-emerald-500/30"
                : "bg-rose-500/15 text-rose-300 ring-rose-500/30"
            }`}
          >
            {backtest.kupiec_passed ? (
              <CheckCircle2 className="h-3.5 w-3.5" />
            ) : (
              <XCircle className="h-3.5 w-3.5" />
            )}
            Kupiec: {backtest.kupiec_passed ? "Calibrado" : "Rechazado"} (p={backtest.kupiec_p_value.toFixed(4)})
          </span>
          <span className={`inline-flex items-center gap-1 rounded-full px-3 py-1 font-medium ring-1 ${zoneStyle}`}>
            <ShieldAlert className="h-3.5 w-3.5" />
            {zoneLabel}
          </span>
        </div>
      </div>

      <div className="mb-4 grid gap-3 sm:grid-cols-4 font-mono tabular-nums text-xs">
        <div className="rounded-xl border border-slate-800 bg-[#080c1a] p-3">
          <p className="font-sans text-slate-400">Violaciones Reales</p>
          <p className="mt-1 text-base font-bold text-rose-400">
            {backtest.violations_count} / {backtest.total_observations}
          </p>
        </div>
        <div className="rounded-xl border border-slate-800 bg-[#080c1a] p-3">
          <p className="font-sans text-slate-400">Esperadas ({(backtest.expected_rate * 100).toFixed(1)}%)</p>
          <p className="mt-1 text-base font-bold text-slate-200">
            {backtest.expected_violations.toFixed(1)}
          </p>
        </div>
        <div className="rounded-xl border border-slate-800 bg-[#080c1a] p-3">
          <p className="font-sans text-slate-400">Tasa Observada</p>
          <p className="mt-1 text-base font-bold text-amber-300">
            {(backtest.violation_rate * 100).toFixed(2)}%
          </p>
        </div>
        <div className="rounded-xl border border-slate-800 bg-[#080c1a] p-3">
          <p className="font-sans text-slate-400">Estadístico LR (χ²₁)</p>
          <p className="mt-1 text-base font-bold text-sky-300">
            {backtest.kupiec_lr_stat.toFixed(3)}
          </p>
        </div>
      </div>

      <div className="h-72 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart data={chartData} margin={{ top: 8, right: 16, left: 0, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
            <XAxis
              dataKey="date"
              stroke="#64748b"
              tick={{ fill: "#94a3b8", fontSize: 11 }}
              minTickGap={36}
            />
            <YAxis
              stroke="#64748b"
              tick={{ fill: "#94a3b8", fontSize: 11 }}
              unit="%"
              width={50}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: "#0f172a",
                borderColor: "#334155",
                borderRadius: "0.5rem",
                fontSize: "12px",
              }}
              formatter={(val: number, name: string) => [`${val.toFixed(2)}%`, name]}
            />
            <Legend wrapperStyle={{ fontSize: "12px" }} />
            <Bar dataKey="actualPct" name="Retorno Diario Real (%)" isAnimationActive={false}>
              {chartData.map((entry, idx) => (
                <Cell
                  key={`bt-${idx}`}
                  fill={entry.isViolation ? "#f43f5e" : "#334155"}
                  fillOpacity={entry.isViolation ? 0.95 : 0.7}
                />
              ))}
            </Bar>
            <Line
              type="monotone"
              dataKey="negVarPct"
              name="Límite -VaR Predicho (%)"
              stroke="#f59e0b"
              strokeWidth={2}
              dot={false}
              isAnimationActive={false}
            />
          </ComposedChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
