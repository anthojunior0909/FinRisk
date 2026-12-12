import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { PercentilePoint } from "../../types/api";

interface FanChartProps {
  percentilePaths: PercentilePoint[];
  initialCapital: number;
  numSimulations: number;
}

export function FanChart({
  percentilePaths,
  initialCapital,
  numSimulations,
}: FanChartProps) {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
      <div className="mb-4">
        <h3 className="text-base font-semibold text-white">
          Proyección de Escenarios Monte Carlo (Abanico de Percentiles)
        </h3>
        <p className="text-xs text-slate-400">
          Evolución de la cartera en {numSimulations.toLocaleString()} trayectorias simuladas (P5 pesimista · P50 mediana · P95 optimista)
        </p>
      </div>

      <div className="h-80 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart
            data={percentilePaths}
            margin={{ top: 8, right: 16, left: 4, bottom: 0 }}
          >
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
            <XAxis
              dataKey="day"
              stroke="#64748b"
              tick={{ fill: "#94a3b8", fontSize: 11 }}
              tickFormatter={(d: number) => `D${d}`}
              minTickGap={24}
            />
            <YAxis
              stroke="#64748b"
              tick={{ fill: "#94a3b8", fontSize: 11 }}
              tickFormatter={(v: number) => `$${v.toLocaleString()}`}
              width={72}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: "#0f172a",
                borderColor: "#334155",
                borderRadius: "0.5rem",
                fontSize: "12px",
              }}
              labelFormatter={(day) => `Día bursátil ${day}`}
              formatter={(value: number, name: string) => [
                `$${value.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`,
                name,
              ]}
            />
            <Legend wrapperStyle={{ fontSize: "12px" }} />
            <ReferenceLine
              y={initialCapital}
              stroke="#64748b"
              strokeDasharray="4 4"
              label={{
                value: `Capital inicial ($${initialCapital.toLocaleString()})`,
                fill: "#94a3b8",
                fontSize: 11,
                position: "insideTopRight",
              }}
            />
            <Line
              type="monotone"
              dataKey="p95"
              name="P95 (Optimista)"
              stroke="#34d399"
              strokeWidth={1.75}
              dot={false}
              isAnimationActive={false}
            />
            <Line
              type="monotone"
              dataKey="p75"
              name="P75"
              stroke="#38bdf8"
              strokeWidth={1.25}
              strokeDasharray="3 3"
              dot={false}
              isAnimationActive={false}
            />
            <Line
              type="monotone"
              dataKey="p50"
              name="P50 (Mediana)"
              stroke="#f8fafc"
              strokeWidth={2.5}
              dot={false}
              isAnimationActive={false}
            />
            <Line
              type="monotone"
              dataKey="p25"
              name="P25"
              stroke="#fbbf24"
              strokeWidth={1.25}
              strokeDasharray="3 3"
              dot={false}
              isAnimationActive={false}
            />
            <Line
              type="monotone"
              dataKey="p5"
              name="P5 (Límite VaR 95%)"
              stroke="#fb7185"
              strokeWidth={1.75}
              dot={false}
              isAnimationActive={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
