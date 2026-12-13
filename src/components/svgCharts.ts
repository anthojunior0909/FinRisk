import {
  computeAmdahlMetrics,
  type CrisisScenario,
  type StochasticModelSummary,
} from "../lib/quantMath";

/**
 * Generates an accessible dark-OLED SVG Fan Chart (P5-P95, P25-P75, P50 median)
 * for any of the four FinRisk stochastic models.
 */
export function renderStochasticFanSvg(model: StochasticModelSummary): string {
  const w = 520;
  const h = 230;
  const padL = 46;
  const padR = 18;
  const padT = 18;
  const padB = 34;
  const plotW = w - padL - padR;
  const plotH = h - padT - padB;

  const yMin = 55;
  const yMax = 165;
  const xOf = (m: number) => padL + (m / 12) * plotW;
  const yOf = (val: number) =>
    padT + plotH - ((Math.min(yMax, Math.max(yMin, val)) - yMin) / (yMax - yMin)) * plotH;

  const pts = model.checkpoints;
  const outerPoly = [
    ...pts.map((p) => `${xOf(p.month).toFixed(1)},${yOf(p.p95).toFixed(1)}`),
    ...[...pts].reverse().map((p) => `${xOf(p.month).toFixed(1)},${yOf(p.p5).toFixed(1)}`),
  ].join(" ");

  const innerPoly = [
    ...pts.map((p) => `${xOf(p.month).toFixed(1)},${yOf(p.p75).toFixed(1)}`),
    ...[...pts].reverse().map((p) => `${xOf(p.month).toFixed(1)},${yOf(p.p25).toFixed(1)}`),
  ].join(" ");

  const p50Path = pts
    .map((p, idx) => `${idx === 0 ? "M" : "L"}${xOf(p.month).toFixed(1)},${yOf(p.p50).toFixed(1)}`)
    .join(" ");

  const p5Path = pts
    .map((p, idx) => `${idx === 0 ? "M" : "L"}${xOf(p.month).toFixed(1)},${yOf(p.p5).toFixed(1)}`)
    .join(" ");

  const yTicks = [70, 100, 130, 160];
  const gridLines = yTicks
    .map((val) => {
      const y = yOf(val).toFixed(1);
      return `
        <line x1="${padL}" y1="${y}" x2="${w - padR}" y2="${y}" stroke="rgba(148,163,184,0.14)" stroke-dasharray="${val === 100 ? "4 3" : "0"}" />
        <text x="${padL - 8}" y="${Number(y) + 4}" text-anchor="end" fill="#94a3b8" font-size="10.5" font-family="Fira Code, monospace">${val}</text>
      `;
    })
    .join("");

  const xTicks = [0, 3, 6, 9, 12]
    .map((m) => {
      const x = xOf(m).toFixed(1);
      return `<text x="${x}" y="${h - 10}" text-anchor="middle" fill="#94a3b8" font-size="10.5" font-family="Fira Code, monospace">M${m}</text>`;
    })
    .join("");

  const last = pts[pts.length - 1];

  return `
    <svg viewBox="0 0 ${w} ${h}" class="chart-svg" role="img" aria-label="Gráfico de abanico P5 a P95 del modelo ${model.name}">
      ${gridLines}
      ${xTicks}
      <polygon points="${outerPoly}" fill="${model.accentHex}" fill-opacity="0.14" />
      <polygon points="${innerPoly}" fill="${model.accentHex}" fill-opacity="0.26" />
      <path d="${p5Path}" fill="none" stroke="#ef4444" stroke-width="1.6" stroke-dasharray="4 3" />
      <path d="${p50Path}" fill="none" stroke="${model.accentHex}" stroke-width="2.5" />
      <circle cx="${xOf(12).toFixed(1)}" cy="${yOf(last.p50).toFixed(1)}" r="4" fill="${model.accentHex}" />
      <circle cx="${xOf(12).toFixed(1)}" cy="${yOf(last.p5).toFixed(1)}" r="3.5" fill="#ef4444" />
      <text x="${xOf(12) - 6}" y="${yOf(last.p50) - 9}" text-anchor="end" fill="#f8fafc" font-size="11" font-weight="600" font-family="Fira Code, monospace">P50: ${last.p50}</text>
      <text x="${xOf(12) - 6}" y="${yOf(last.p5) + 14}" text-anchor="end" fill="#fca5a5" font-size="10.5" font-family="Fira Code, monospace">P5: ${last.p5}</text>
    </svg>
  `;
}

/**
 * Generates an SVG Return Distribution Histogram highlighting VaR and exact discrete CVaR tail.
 */
export function renderTailHistogramSvg(alpha: 0.95 | 0.99): string {
  const w = 480;
  const h = 215;
  const padL = 24;
  const padR = 16;
  const padT = 24;
  const padB = 34;
  const plotW = w - padL - padR;
  const plotH = h - padT - padB;

  const bins = [
    { ret: -34, freq: 5 },
    { ret: -29, freq: 9 },
    { ret: -24, freq: 16 },
    { ret: -19, freq: 27 },
    { ret: -14, freq: 44 },
    { ret: -9, freq: 68 },
    { ret: -4, freq: 92 },
    { ret: 1, freq: 112 },
    { ret: 6, freq: 124 },
    { ret: 11, freq: 118 },
    { ret: 16, freq: 96 },
    { ret: 21, freq: 72 },
    { ret: 26, freq: 46 },
    { ret: 31, freq: 26 },
    { ret: 36, freq: 13 },
    { ret: 41, freq: 6 },
  ];

  const varCutoff = alpha === 0.95 ? -18.9 : -30.8;
  const cvarCutoff = alpha === 0.95 ? -26.4 : -38.2;
  const maxFreq = 132;
  const barW = plotW / bins.length - 3;

  const retToX = (ret: number) =>
    padL + ((ret - -38) / (44 - -38)) * plotW;

  const bars = bins
    .map((b, i) => {
      const x = padL + i * (plotW / bins.length) + 1.5;
      const bh = (b.freq / maxFreq) * plotH;
      const y = padT + plotH - bh;
      const isTail = b.ret <= varCutoff + 2;
      const fill = isTail ? "#ef4444" : b.ret >= 0 ? "#22c55e" : "#64748b";
      const opacity = isTail ? "0.86" : "0.62";
      return `<rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${barW.toFixed(1)}" height="${bh.toFixed(1)}" rx="2" fill="${fill}" fill-opacity="${opacity}" />`;
    })
    .join("");

  const varX = Math.max(padL + 12, retToX(varCutoff));
  const cvarX = Math.max(padL + 4, retToX(Math.max(-36.5, cvarCutoff)));

  return `
    <svg viewBox="0 0 ${w} ${h}" class="chart-svg" role="img" aria-label="Histograma de retornos con corte VaR y CVaR al ${Math.round(alpha * 100)}%">
      <line x1="${padL}" y1="${padT + plotH}" x2="${w - padR}" y2="${padT + plotH}" stroke="rgba(148,163,184,0.28)" />
      ${bars}
      <line x1="${varX.toFixed(1)}" y1="${padT - 4}" x2="${varX.toFixed(1)}" y2="${padT + plotH}" stroke="#f59e0b" stroke-width="2" stroke-dasharray="4 3" />
      <text x="${(varX + 5).toFixed(1)}" y="${padT + 9}" fill="#fbbf24" font-size="10.5" font-weight="600" font-family="Fira Code, monospace">VaR ${Math.round(alpha * 100)}%: ${Math.abs(varCutoff).toFixed(1)}%</text>
      <line x1="${cvarX.toFixed(1)}" y1="${padT + 14}" x2="${cvarX.toFixed(1)}" y2="${padT + plotH}" stroke="#ef4444" stroke-width="2" />
      <text x="${(cvarX + 5).toFixed(1)}" y="${padT + 26}" fill="#fca5a5" font-size="10.5" font-weight="600" font-family="Fira Code, monospace">CVaR: ${Math.abs(cvarCutoff).toFixed(1)}%</text>
      <text x="${padL}" y="${h - 10}" fill="#94a3b8" font-size="10" font-family="Fira Code, monospace">-35%</text>
      <text x="${retToX(0).toFixed(1)}" y="${h - 10}" text-anchor="middle" fill="#94a3b8" font-size="10" font-family="Fira Code, monospace">0%</text>
      <text x="${w - padR}" y="${h - 10}" text-anchor="end" fill="#94a3b8" font-size="10" font-family="Fira Code, monospace">+40%</text>
    </svg>
  `;
}

/**
 * Generates an SVG horizontal comparison chart for Baseline vs Stressed crisis metrics.
 */
export function renderStressImpactSvg(crisis: CrisisScenario): string {
  const w = 480;
  const h = 192;
  const rows = [
    {
      label: "VaR 95% Base",
      value: crisis.baseVar95Pct,
      color: "#38bdf8",
    },
    {
      label: "VaR 95% Estrés",
      value: crisis.stressedVar95Pct,
      color: "#f59e0b",
    },
    {
      label: "CVaR 95% Base",
      value: crisis.baseCvar95Pct,
      color: "#64748b",
    },
    {
      label: "CVaR 95% Estrés",
      value: crisis.stressedCvar95Pct,
      color: "#ef4444",
    },
  ];

  const maxVal = 80;
  const labelW = 126;
  const barAreaW = w - labelW - 64;

  const renderedRows = rows
    .map((row, idx) => {
      const y = 18 + idx * 42;
      const bw = Math.max(4, (row.value / maxVal) * barAreaW);
      return `
        <text x="${labelW - 10}" y="${y + 15}" text-anchor="end" fill="#cbd5e1" font-size="11.5" font-family="Fira Sans, sans-serif">${row.label}</text>
        <rect x="${labelW}" y="${y}" width="${barAreaW}" height="22" rx="4" fill="rgba(30,41,59,0.75)" />
        <rect x="${labelW}" y="${y}" width="${bw.toFixed(1)}" height="22" rx="4" fill="${row.color}" fill-opacity="0.88" />
        <text x="${(labelW + bw + 8).toFixed(1)}" y="${y + 15}" fill="#f8fafc" font-size="11.5" font-weight="600" font-family="Fira Code, monospace">-${row.value.toFixed(1)}%</text>
      `;
    })
    .join("");

  return `
    <svg viewBox="0 0 ${w} ${h}" class="chart-svg" role="img" aria-label="Comparativa de impacto VaR y CVaR en ${crisis.name}">
      ${renderedRows}
    </svg>
  `;
}

/**
 * Generates an SVG plot of Amdahl's Law Speedup S(P) vs Ideal Linear Speedup.
 */
export function renderAmdahlCurveSvg(
  parallelFraction: number,
  selectedWorkers: number,
): string {
  const w = 500;
  const h = 230;
  const padL = 44;
  const padR = 24;
  const padT = 20;
  const padB = 34;
  const plotW = w - padL - padR;
  const plotH = h - padT - padB;

  const maxP = 16;
  const maxS = 16;
  const xOf = (p: number) => padL + ((p - 1) / (maxP - 1)) * plotW;
  const yOf = (s: number) => padT + plotH - (Math.min(maxS, s) / maxS) * plotH;

  const workerPoints = [1, 2, 3, 4, 6, 8, 10, 12, 14, 16];
  const amdahlPath = workerPoints
    .map((p, idx) => {
      const m = computeAmdahlMetrics(parallelFraction, p);
      return `${idx === 0 ? "M" : "L"}${xOf(p).toFixed(1)},${yOf(m.speedup).toFixed(1)}`;
    })
    .join(" ");

  const sel = computeAmdahlMetrics(parallelFraction, selectedWorkers);
  const asymY = yOf(Math.min(maxS, sel.theoreticalMax));

  const grid = [4, 8, 12, 16]
    .map((val) => {
      const y = yOf(val).toFixed(1);
      return `
        <line x1="${padL}" y1="${y}" x2="${w - padR}" y2="${y}" stroke="rgba(148,163,184,0.14)" />
        <text x="${padL - 8}" y="${Number(y) + 4}" text-anchor="end" fill="#94a3b8" font-size="10.5" font-family="Fira Code, monospace">${val}×</text>
      `;
    })
    .join("");

  const xLabels = [1, 2, 4, 8, 12, 16]
    .map(
      (p) =>
        `<text x="${xOf(p).toFixed(1)}" y="${h - 10}" text-anchor="middle" fill="#94a3b8" font-size="10.5" font-family="Fira Code, monospace">${p}P</text>`,
    )
    .join("");

  return `
    <svg viewBox="0 0 ${w} ${h}" class="chart-svg" role="img" aria-label="Curva de Speedup de la Ley de Amdahl con f=${parallelFraction}">
      ${grid}
      ${xLabels}
      <line x1="${xOf(1).toFixed(1)}" y1="${yOf(1).toFixed(1)}" x2="${xOf(16).toFixed(1)}" y2="${yOf(16).toFixed(1)}" stroke="rgba(148,163,184,0.35)" stroke-dasharray="5 4" stroke-width="1.4" />
      <text x="${xOf(14.6).toFixed(1)}" y="${yOf(15.1).toFixed(1)}" text-anchor="end" fill="#94a3b8" font-size="10" font-family="Fira Code, monospace">Ideal S(P)=P</text>
      ${
        sel.theoreticalMax <= maxS
          ? `<line x1="${padL}" y1="${asymY.toFixed(1)}" x2="${w - padR}" y2="${asymY.toFixed(1)}" stroke="#f59e0b" stroke-dasharray="3 3" stroke-width="1.3" />
             <text x="${w - padR}" y="${(asymY - 6).toFixed(1)}" text-anchor="end" fill="#fbbf24" font-size="10" font-family="Fira Code, monospace">Límite 1/(1-f) = ${sel.theoreticalMax.toFixed(2)}×</text>`
          : ""
      }
      <path d="${amdahlPath}" fill="none" stroke="#38bdf8" stroke-width="2.6" />
      <circle cx="${xOf(selectedWorkers).toFixed(1)}" cy="${yOf(sel.speedup).toFixed(1)}" r="5.5" fill="#22c55e" stroke="#020617" stroke-width="2" />
      <text x="${Math.min(w - padR - 4, xOf(selectedWorkers) + 10).toFixed(1)}" y="${Math.max(padT + 14, yOf(sel.speedup) - 10).toFixed(1)}" text-anchor="${selectedWorkers >= 12 ? "end" : "start"}" fill="#f8fafc" font-size="11" font-weight="600" font-family="Fira Code, monospace">${sel.speedup.toFixed(2)}× (${sel.efficiencyPct.toFixed(0)}%)</text>
    </svg>
  `;
}
