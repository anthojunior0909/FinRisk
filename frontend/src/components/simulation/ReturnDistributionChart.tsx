import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { HistogramBin } from "../../types/api";

interface ReturnDistributionChartProps {
  histogram: HistogramBin[];
  initialCapital: number;
  p5FinalValue: number;
}

export function ReturnDistributionChart({
  histogram,
  initialCapital,
  p5FinalValue,
}: ReturnDistributionChartProps) {
  if (histogram.length === 0) {
    return null;
  }

  const closestInitialMidpoint = histogram.reduce((closest, bin) =>
    Math.abs(bin.midpoint - initialCapital) < Math.abs(closest.midpoint - initialCapital)
      ? bin
      : closest
  ).midpoint;

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-base font-semibold text-white">
            Distribución de Valor Final y Cola de Riesgo (VaR 95%)
          </h3>
          <p className="text-xs text-slate-400">
            Las barras en rojo representan el 5% de los peores escenarios (región CVaR / Expected Shortfall)
          </p>
        </div>
        <div className="flex items-center gap-3 text-xs">
          <span className="inline-flex items-center gap-1.5 text-rose-300">
            <span className="h-2.5 w-2.5 rounded-sm bg-rose-500" />
            Cola VaR 95% (&le; ${p5FinalValue.toLocaleString()})
          </span>
          <span className="inline-flex items-center gap-1.5 text-emerald-300">
            <span className="h-2.5 w-2.5 rounded-sm bg-emerald-500" />
            Escenarios normales (95%)
          </span>
        </div>
      </div>

      <div className="h-72 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={histogram} margin={{ top: 8, right: 16, left: 0, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
            <XAxis
              dataKey="midpoint"
              stroke="#64748b"
              tick={{ fill: "#94a3b8", fontSize: 11 }}
              tickFormatter={(v: number) => `$${Math.round(v).toLocaleString()}`}
              minTickGap={28}
            />
            <YAxis
              stroke="#64748b"
              tick={{ fill: "#94a3b8", fontSize: 11 }}
              width={48}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: "#0f172a",
                borderColor: "#334155",
                borderRadius: "0.5rem",
                fontSize: "12px",
              }}
              labelFormatter={(_label, payload) => {
                const bin = payload?.[0]?.payload as HistogramBin | undefined;
                if (!bin) return "";
                return `$${bin.bin_start.toLocaleString()} — $${bin.bin_end.toLocaleString()}`;
              }}
              formatter={(count: number) => [`${count} escenarios`, "Frecuencia"]}
            />
            <ReferenceLine
              x={closestInitialMidpoint}
              stroke="#38bdf8"
              strokeDasharray="4 4"
            />
            <Bar dataKey="count" radius={[3, 3, 0, 0]} isAnimationActive={false}>
              {histogram.map((bin, idx) => (
                <Cell
                  key={`bin-${idx}`}
                  fill={bin.is_var_tail ? "#f43f5e" : "#10b981"}
                  fillOpacity={bin.is_var_tail ? 0.85 : 0.75}
                />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
