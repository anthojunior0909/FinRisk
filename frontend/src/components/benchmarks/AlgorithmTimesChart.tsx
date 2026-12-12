import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { AlgorithmComparisonItem } from "../../types/api";

interface AlgorithmTimesChartProps {
  items: AlgorithmComparisonItem[];
}

const COLORS = ["#64748b", "#10b981", "#f59e0b", "#38bdf8"];

export function AlgorithmTimesChart({ items }: AlgorithmTimesChartProps) {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
      <div className="mb-4">
        <h3 className="text-base font-semibold text-white">
          Comparativa de Tiempos de Ejecución entre Algoritmos (ms)
        </h3>
        <p className="text-xs text-slate-400">
          Tiempo real medido sobre la misma cartera histórica: Monte Carlo secuencial/paralelo, Backtracking y Las Vegas
        </p>
      </div>

      <div className="h-72 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={items} margin={{ top: 8, right: 16, left: 4, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
            <XAxis
              dataKey="label"
              stroke="#64748b"
              tick={{ fill: "#cbd5e1", fontSize: 11 }}
              interval={0}
            />
            <YAxis
              stroke="#64748b"
              tick={{ fill: "#94a3b8", fontSize: 11 }}
              tickFormatter={(v: number) => `${v}ms`}
              width={60}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: "#0f172a",
                borderColor: "#334155",
                borderRadius: "0.5rem",
                fontSize: "12px",
              }}
              formatter={(val: number) => [`${val.toFixed(2)} ms`, "Tiempo"]}
            />
            <Bar dataKey="execution_time_ms" radius={[4, 4, 0, 0]} isAnimationActive={false}>
              {items.map((item, idx) => (
                <Cell key={item.algorithm} fill={COLORS[idx % COLORS.length]} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
