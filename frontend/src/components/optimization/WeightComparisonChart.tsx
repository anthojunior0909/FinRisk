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

interface WeightComparisonChartProps {
  tickers: string[];
  backtrackingWeights: Record<string, number>;
  lasVegasWeights: Record<string, number>;
}

export function WeightComparisonChart({
  tickers,
  backtrackingWeights,
  lasVegasWeights,
}: WeightComparisonChartProps) {
  const data = tickers.map((ticker) => ({
    ticker,
    Backtracking: Number(((backtrackingWeights[ticker] ?? 0) * 100).toFixed(2)),
    "Las Vegas": Number(((lasVegasWeights[ticker] ?? 0) * 100).toFixed(2)),
  }));

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
      <div className="mb-4">
        <h3 className="text-base font-semibold text-white">
          Distribución Óptima de Pesos por Activo (%)
        </h3>
        <p className="text-xs text-slate-400">
          Comparación directa entre la asignación exacta de Backtracking y la solución aleatoria verificada de Las Vegas
        </p>
      </div>

      <div className="h-72 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} margin={{ top: 8, right: 16, left: 0, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
            <XAxis
              dataKey="ticker"
              stroke="#64748b"
              tick={{ fill: "#e2e8f0", fontSize: 12, fontWeight: 600 }}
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
              formatter={(v: number, name: string) => [`${v.toFixed(2)}%`, name]}
            />
            <Legend wrapperStyle={{ fontSize: "12px" }} />
            <Bar dataKey="Backtracking" fill="#10b981" radius={[4, 4, 0, 0]} isAnimationActive={false} />
            <Bar dataKey="Las Vegas" fill="#38bdf8" radius={[4, 4, 0, 0]} isAnimationActive={false} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
