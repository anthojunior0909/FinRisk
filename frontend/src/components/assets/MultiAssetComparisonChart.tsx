import { useMemo } from "react";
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
import type { AssetHistoryResponse } from "../../types/api";

interface MultiAssetComparisonChartProps {
  histories: Record<string, AssetHistoryResponse>;
  tickers: string[];
}

const LINE_COLORS = ["#10b981", "#38bdf8", "#f59e0b", "#a78bfa", "#f43f5e", "#2dd4bf"];

export function MultiAssetComparisonChart({
  histories,
  tickers,
}: MultiAssetComparisonChartProps) {
  const chartData = useMemo(() => {
    const active = tickers
      .map((t) => histories[t])
      .filter((h): h is AssetHistoryResponse => Boolean(h && h.prices.length > 0));

    if (active.length < 2) {
      return [];
    }

    // Encontrar la primera fecha común entre todos los activos para normalizar base 100 sin sesgo
    const dateMaps = active.map(
      (h) => new Map(h.prices.filter((p) => p.adj_close > 0).map((p) => [p.price_date, p.adj_close]))
    );
    const commonDates = Array.from(dateMaps[0].keys())
      .filter((d) => dateMaps.every((m) => m.has(d)))
      .sort();

    if (commonDates.length === 0) {
      return [];
    }

    const baseDate = commonDates[0];
    const basePrices = active.map((_, idx) => dateMaps[idx].get(baseDate) ?? 1);

    return commonDates.map((d) => {
      const row: Record<string, number | string> = { price_date: d };
      active.forEach((h, idx) => {
        const val = dateMaps[idx].get(d);
        if (val !== undefined && basePrices[idx] > 0) {
          row[h.asset.ticker] = Number(((val / basePrices[idx]) * 100).toFixed(2));
        }
      });
      return row;
    });
  }, [histories, tickers]);

  if (chartData.length === 0) {
    return null;
  }

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
      <div className="mb-4">
        <h3 className="text-base font-semibold text-white">
          Comparativa de Rendimiento Normalizado (Base 100)
        </h3>
        <p className="text-xs text-slate-400">
          Evolución relativa de {tickers.join(", ")} comenzando en 100 al inicio del período
        </p>
      </div>

      <div className="h-72 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={chartData} margin={{ top: 8, right: 16, left: 0, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
            <XAxis
              dataKey="price_date"
              stroke="#64748b"
              tick={{ fill: "#94a3b8", fontSize: 11 }}
              minTickGap={36}
            />
            <YAxis
              stroke="#64748b"
              tick={{ fill: "#94a3b8", fontSize: 11 }}
              domain={["auto", "auto"]}
              width={52}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: "#0f172a",
                borderColor: "#334155",
                borderRadius: "0.5rem",
                fontSize: "12px",
              }}
              labelStyle={{ color: "#e2e8f0", fontWeight: 600 }}
            />
            <Legend wrapperStyle={{ fontSize: "12px" }} />
            {tickers.map((ticker, idx) => (
              <Line
                key={ticker}
                type="monotone"
                dataKey={ticker}
                stroke={LINE_COLORS[idx % LINE_COLORS.length]}
                strokeWidth={2}
                dot={false}
                connectNulls
                isAnimationActive={false}
              />
            ))}
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
