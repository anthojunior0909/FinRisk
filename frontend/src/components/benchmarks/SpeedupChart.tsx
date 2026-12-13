import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { WorkerBenchmarkPoint } from "../../types/api";

interface SpeedupChartProps {
  scaling: WorkerBenchmarkPoint[];
}

export function SpeedupChart({ scaling }: SpeedupChartProps) {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
      <div className="mb-4">
        <h3 className="text-base font-semibold text-white">
          Curva de Speedup vs. Ideal Lineal (Ley de Amdahl)
        </h3>
        <p className="text-xs text-slate-400">
          Aceleración real (T₁ / Tₚ) comparada con el escalado lineal teórico al aumentar el número de workers
        </p>
      </div>

      <div className="h-72 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={scaling} margin={{ top: 8, right: 20, left: 0, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
            <XAxis
              type="number"
              dataKey="num_workers"
              domain={["dataMin", "dataMax"]}
              allowDecimals={false}
              ticks={scaling.map((s) => s.num_workers)}
              stroke="#64748b"
              tick={{ fill: "#94a3b8", fontSize: 11 }}
              tickFormatter={(w: number) => `${w}w`}
            />
            <YAxis
              stroke="#64748b"
              tick={{ fill: "#94a3b8", fontSize: 11 }}
              tickFormatter={(v: number) => `${v}×`}
              width={48}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: "#0f172a",
                borderColor: "#334155",
                borderRadius: "0.5rem",
                fontSize: "12px",
              }}
              labelFormatter={(w) => `${w} worker(s)`}
              formatter={(value: number, name: string) => [`${value.toFixed(2)}×`, name]}
            />
            <Legend wrapperStyle={{ fontSize: "12px" }} />
            <Line
              type="monotone"
              dataKey="ideal_speedup"
              name="Speedup Ideal (Lineal)"
              stroke="#64748b"
              strokeWidth={1.5}
              strokeDasharray="5 5"
              dot={{ r: 3 }}
              isAnimationActive={false}
            />
            <Line
              type="monotone"
              dataKey="speedup"
              name="Speedup Real (Monte Carlo)"
              stroke="#10b981"
              strokeWidth={2.5}
              dot={{ r: 4, fill: "#10b981" }}
              isAnimationActive={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
