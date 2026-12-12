import {
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from "recharts";
import type { PortfolioPoint } from "../../types/api";

interface EfficientFrontierChartProps {
  frontierPoints: PortfolioPoint[];
  backtrackingBest: PortfolioPoint;
  lasVegasBest: PortfolioPoint;
}

interface ScatterDatum {
  volPct: number;
  retPct: number;
  sharpe: number;
}

function toDatum(p: PortfolioPoint): ScatterDatum {
  return {
    volPct: Number((p.volatility * 100).toFixed(2)),
    retPct: Number((p.expected_return * 100).toFixed(2)),
    sharpe: p.sharpe_ratio,
  };
}

export function EfficientFrontierChart({
  frontierPoints,
  backtrackingBest,
  lasVegasBest,
}: EfficientFrontierChartProps) {
  const cloudData = frontierPoints.map(toDatum);
  const btData = [toDatum(backtrackingBest)];
  const lvData = [toDatum(lasVegasBest)];

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
      <div className="mb-4">
        <h3 className="text-base font-semibold text-white">
          Frontera Eficiente (Riesgo vs. Retorno Esperado)
        </h3>
        <p className="text-xs text-slate-400">
          Carteras factibles exploradas junto con las soluciones óptimas de Backtracking y Las Vegas
        </p>
      </div>

      <div className="h-80 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <ScatterChart margin={{ top: 12, right: 20, bottom: 12, left: 4 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
            <XAxis
              type="number"
              dataKey="volPct"
              name="Volatilidad"
              unit="%"
              stroke="#64748b"
              tick={{ fill: "#94a3b8", fontSize: 11 }}
              domain={["auto", "auto"]}
            />
            <YAxis
              type="number"
              dataKey="retPct"
              name="Retorno Esperado"
              unit="%"
              stroke="#64748b"
              tick={{ fill: "#94a3b8", fontSize: 11 }}
              domain={["auto", "auto"]}
              width={56}
            />
            <ZAxis range={[28, 28]} />
            <Tooltip
              cursor={{ strokeDasharray: "3 3", stroke: "#475569" }}
              contentStyle={{
                backgroundColor: "#0f172a",
                borderColor: "#334155",
                borderRadius: "0.5rem",
                fontSize: "12px",
              }}
              formatter={(value: number, name: string) => {
                if (name === "Volatilidad" || name === "Retorno Esperado") {
                  return [`${value.toFixed(2)}%`, name];
                }
                return [value, name];
              }}
            />
            <Legend wrapperStyle={{ fontSize: "12px" }} />
            <Scatter
              name="Carteras exploradas"
              data={cloudData}
              fill="#475569"
              fillOpacity={0.55}
              isAnimationActive={false}
            />
            <Scatter
              name="Óptimo Backtracking"
              data={btData}
              fill="#10b981"
              shape="star"
              isAnimationActive={false}
            />
            <Scatter
              name="Solución Las Vegas"
              data={lvData}
              fill="#38bdf8"
              shape="diamond"
              isAnimationActive={false}
            />
          </ScatterChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
