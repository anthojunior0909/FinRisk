import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { StressBatteryItem } from "../../types/api";

interface CrisisBatteryChartProps {
  scenarios: StressBatteryItem[];
  mostSevere: string;
}

export function CrisisBatteryChart({ scenarios, mostSevere }: CrisisBatteryChartProps) {
  const data = scenarios.map((s) => ({
    name: s.scenario_name.replace(/\s*\([^)]*\)/g, ""),
    "VaR 95%": Number((s.var_95 * 100).toFixed(1)),
    "CVaR 95%": Number((s.cvar_95 * 100).toFixed(1)),
    "Prob. Pérdida": Number((s.loss_probability * 100).toFixed(1)),
  }));

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-base font-semibold text-white">
            Matriz de Vulnerabilidad — Batería de 5 Crisis Históricas
          </h3>
          <p className="text-xs text-slate-400">
            Comparación porcentual de riesgo extremo (VaR 95%, CVaR 95% y probabilidad de pérdida)
          </p>
        </div>
        <span className="rounded-full bg-rose-500/15 px-3 py-1 text-xs font-medium text-rose-300 ring-1 ring-rose-500/30">
          Más severa: {mostSevere}
        </span>
      </div>

      <div className="h-72 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} margin={{ top: 8, right: 16, left: 0, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
            <XAxis
              dataKey="name"
              stroke="#64748b"
              tick={{ fill: "#cbd5e1", fontSize: 11 }}
              interval={0}
            />
            <YAxis
              stroke="#64748b"
              tick={{ fill: "#94a3b8", fontSize: 11 }}
              unit="%"
              width={48}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: "#0f172a",
                borderColor: "#334155",
                borderRadius: "0.5rem",
                fontSize: "12px",
              }}
              formatter={(v: number, name: string) => [`${v.toFixed(1)}%`, name]}
            />
            <Legend wrapperStyle={{ fontSize: "12px" }} />
            <Bar dataKey="VaR 95%" fill="#f59e0b" radius={[4, 4, 0, 0]} isAnimationActive={false} />
            <Bar dataKey="CVaR 95%" fill="#f43f5e" radius={[4, 4, 0, 0]} isAnimationActive={false} />
            <Bar
              dataKey="Prob. Pérdida"
              fill="#38bdf8"
              radius={[4, 4, 0, 0]}
              isAnimationActive={false}
            />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
