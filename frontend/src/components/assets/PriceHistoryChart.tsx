import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { CloudDownload, Database } from "lucide-react";
import type { AssetHistoryResponse } from "../../types/api";

interface PriceHistoryChartProps {
  history: AssetHistoryResponse;
}

export function PriceHistoryChart({ history }: PriceHistoryChartProps) {
  const { asset, prices, cache_hit, synced_rows, stats } = history;
  const isPositive = stats.period_return_pct >= 0;
  const strokeColor = isPositive ? "#10b981" : "#f43f5e";

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <h3 className="text-base font-semibold text-white">
              {asset.ticker} · {asset.name}
            </h3>
            <span className="rounded bg-slate-800 px-2 py-0.5 text-xs font-medium text-slate-300">
              {asset.currency}
            </span>
          </div>
          <p className="mt-0.5 text-xs text-slate-400">
            Precio de cierre ajustado ({stats.trading_days} sesiones bursátiles)
          </p>
        </div>

        <span
          className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-medium ring-1 ${
            cache_hit
              ? "bg-emerald-500/10 text-emerald-300 ring-emerald-500/30"
              : "bg-sky-500/10 text-sky-300 ring-sky-500/30"
          }`}
        >
          {cache_hit ? (
            <>
              <Database className="h-3.5 w-3.5" />
              Servido desde Caché MySQL (0 llamadas externas)
            </>
          ) : (
            <>
              <CloudDownload className="h-3.5 w-3.5" />
              Sincronizado desde Yahoo Finance ({synced_rows} registros)
            </>
          )}
        </span>
      </div>

      <div className="h-80 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={prices} margin={{ top: 8, right: 16, left: 0, bottom: 0 }}>
            <defs>
              <linearGradient id="priceGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor={strokeColor} stopOpacity={0.35} />
                <stop offset="95%" stopColor={strokeColor} stopOpacity={0.02} />
              </linearGradient>
            </defs>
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
              tickFormatter={(val: number) => `$${val.toFixed(0)}`}
              width={60}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: "#0f172a",
                borderColor: "#334155",
                borderRadius: "0.5rem",
                fontSize: "12px",
              }}
              labelStyle={{ color: "#e2e8f0", fontWeight: 600 }}
              formatter={(value: number) => [`$${value.toFixed(2)}`, "Cierre ajustado"]}
            />
            <Area
              type="monotone"
              dataKey="adj_close"
              stroke={strokeColor}
              strokeWidth={2}
              fill="url(#priceGradient)"
              isAnimationActive={false}
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
