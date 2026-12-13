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
import type { ModelComparisonEntry } from "../../types/api";

interface ModelComparisonChartProps {
  models: ModelComparisonEntry[];
}

export function ModelComparisonChart({ models }: ModelComparisonChartProps) {
  const data = models.map((m) => ({
    name:
      m.model_type === "gbm"
        ? "GBM"
        : m.model_type === "student_t"
        ? "t-Student"
        : m.model_type === "markov_regime"
        ? "Markov"
        : "GARCH(1,1)",
    "VaR 95%": Number((m.risk.var_95 * 100).toFixed(2)),
    "CVaR 95%": Number((m.risk.cvar_95 * 100).toFixed(2)),
    "CVaR 99%": Number((m.risk.cvar_99 * 100).toFixed(2)),
  }));

  return (
    <div className="oled-card rounded-2xl p-5">
      <div className="mb-4">
        <h3 className="text-base font-semibold text-white">
          Comparativa de Riesgo de Cola por Modelo Estocástico (%)
        </h3>
        <p className="text-xs text-slate-400">
          Contraste directo de VaR 95%, CVaR 95% y CVaR 99% sobre la misma cartera y semilla
        </p>
      </div>

      <div className="h-72 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} margin={{ top: 8, right: 16, left: 0, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
            <XAxis
              dataKey="name"
              stroke="#64748b"
              tick={{ fill: "#e2e8f0", fontSize: 12, fontWeight: 600 }}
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
              formatter={(v: number, name: string) => [`${v.toFixed(2)}%`, name]}
            />
            <Legend wrapperStyle={{ fontSize: "12px" }} />
            <Bar dataKey="VaR 95%" fill="#38bdf8" radius={[4, 4, 0, 0]} isAnimationActive={false} />
            <Bar dataKey="CVaR 95%" fill="#f59e0b" radius={[4, 4, 0, 0]} isAnimationActive={false} />
            <Bar dataKey="CVaR 99%" fill="#f43f5e" radius={[4, 4, 0, 0]} isAnimationActive={false} />
          </BarChart>
        </ResponsiveContainer>
      </div>

      <div
        tabIndex={0}
        role="region"
        aria-label="Tabla comparativa de modelos estocásticos"
        className="table-wrapper mt-4"
      >
        <table className="w-full text-left text-xs">
          <thead>
            <tr className="border-b border-slate-800 uppercase text-slate-400">
              <th className="py-2 pr-3">Modelo</th>
              <th className="py-2 pr-3">Retorno Esp.</th>
              <th className="py-2 pr-3">Volatilidad</th>
              <th className="py-2 pr-3">VaR 95%</th>
              <th className="py-2 pr-3">CVaR 95%</th>
              <th className="py-2 pr-3">CVaR 99%</th>
              <th className="py-2 pr-3">Sharpe</th>
              <th className="py-2 text-right">Tiempo</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/70 font-mono tabular-nums">
            {models.map((m) => (
              <tr key={m.model_type} className="hover:bg-slate-800/40">
                <td className="py-2 pr-3 font-sans font-medium text-white">{m.label}</td>
                <td className="py-2 pr-3 text-emerald-300">
                  {(m.risk.expected_return * 100).toFixed(2)}%
                </td>
                <td className="py-2 pr-3 text-amber-300">
                  {(m.risk.volatility * 100).toFixed(2)}%
                </td>
                <td className="py-2 pr-3 text-sky-300">{(m.risk.var_95 * 100).toFixed(2)}%</td>
                <td className="py-2 pr-3 text-amber-300">{(m.risk.cvar_95 * 100).toFixed(2)}%</td>
                <td className="py-2 pr-3 text-rose-400">{(m.risk.cvar_99 * 100).toFixed(2)}%</td>
                <td className="py-2 pr-3 text-slate-200">{m.risk.sharpe_ratio.toFixed(2)}</td>
                <td className="py-2 text-right text-slate-400">
                  {m.execution_time_ms.toFixed(1)} ms
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
