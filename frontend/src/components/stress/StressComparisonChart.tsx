import { useMemo } from "react";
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

interface StressComparisonChartProps {
  baseline: PercentilePoint[];
  stressed: PercentilePoint[];
  initialCapital: number;
  scenarioName: string;
}

export function StressComparisonChart({
  baseline,
  stressed,
  initialCapital,
  scenarioName,
}: StressComparisonChartProps) {
  const merged = useMemo(
    () =>
      baseline.map((b, idx) => ({
        day: b.day,
        baseP50: b.p50,
        baseP5: b.p5,
        stressP50: stressed[idx]?.p50 ?? b.p50,
        stressP5: stressed[idx]?.p5 ?? b.p5,
      })),
    [baseline, stressed]
  );

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
      <div className="mb-4">
        <h3 className="text-base font-semibold text-white">
          Comparativa Temporal: Escenario Base vs. {scenarioName}
        </h3>
        <p className="text-xs text-slate-400">
          Trayectorias emparejadas (Common Random Numbers) de la Mediana (P50) y del límite VaR 95% (P5)
        </p>
      </div>

      <div className="h-80 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={merged} margin={{ top: 8, right: 16, left: 4, bottom: 0 }}>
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
            <ReferenceLine y={initialCapital} stroke="#64748b" strokeDasharray="4 4" />
            <Line
              type="monotone"
              dataKey="baseP50"
              name="Base · Mediana (P50)"
              stroke="#10b981"
              strokeWidth={2.25}
              dot={false}
              isAnimationActive={false}
            />
            <Line
              type="monotone"
              dataKey="baseP5"
              name="Base · Límite VaR (P5)"
              stroke="#34d399"
              strokeWidth={1.25}
              strokeDasharray="4 4"
              dot={false}
              isAnimationActive={false}
            />
            <Line
              type="monotone"
              dataKey="stressP50"
              name="Crisis · Mediana (P50)"
              stroke="#f59e0b"
              strokeWidth={2.25}
              dot={false}
              isAnimationActive={false}
            />
            <Line
              type="monotone"
              dataKey="stressP5"
              name="Crisis · Límite VaR (P5)"
              stroke="#f43f5e"
              strokeWidth={1.75}
              strokeDasharray="4 4"
              dot={false}
              isAnimationActive={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
