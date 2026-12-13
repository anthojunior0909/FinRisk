import gsap from "gsap";
import { startAnalogyAnimations } from "./analogyDiagrams";

function prefersReducedMotion(): boolean {
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

/**
 * Slide 5 — Animated Monte Carlo O(1/sqrt(M)) standard error convergence curve.
 */
export function renderConvergenceSvg(): string {
  return `
    <svg viewBox="0 0 460 155" class="chart-svg anim-svg" role="img" aria-label="Curva animada de convergencia del error estándar O(1/sqrt(M))">
      <line x1="42" y1="126" x2="440" y2="126" stroke="rgba(148,163,184,0.28)" />
      <line x1="42" y1="18" x2="42" y2="126" stroke="rgba(148,163,184,0.28)" />
      <line x1="42" y1="68" x2="440" y2="68" stroke="rgba(148,163,184,0.12)" stroke-dasharray="3 3" />
      <text x="36" y="24" text-anchor="end" fill="#94a3b8" font-size="9.5" font-family="Fira Code, monospace">SE</text>
      <text x="64" y="142" text-anchor="middle" fill="#94a3b8" font-size="9.5" font-family="Fira Code, monospace">M=100</text>
      <text x="195" y="142" text-anchor="middle" fill="#94a3b8" font-size="9.5" font-family="Fira Code, monospace">M=1,000</text>
      <text x="320" y="142" text-anchor="middle" fill="#94a3b8" font-size="9.5" font-family="Fira Code, monospace">M=4,000</text>
      <text x="424" y="142" text-anchor="end" fill="#94a3b8" font-size="9.5" font-family="Fira Code, monospace">M=10k</text>
      <path class="draw-path" data-draw-delay="0.1" d="M 55 24 C 105 78, 165 98, 250 109 C 320 116, 380 119, 434 121" fill="none" stroke="#22c55e" stroke-width="2.6" />
      <path class="draw-path" data-draw-delay="0.35" d="M 55 112 C 110 88, 175 68, 250 56 C 325 46, 385 41, 434 38" fill="none" stroke="#38bdf8" stroke-width="1.8" stroke-dasharray="5 4" />
      <circle class="pulse-node" cx="195" cy="96" r="4.5" fill="#22c55e" />
      <circle class="pulse-node" cx="320" cy="115" r="4.5" fill="#f59e0b" />
      <text x="204" y="92" fill="#e2e8f0" font-size="10" font-family="Fira Code, monospace">4×M → ½ Error</text>
      <text x="434" y="31" text-anchor="end" fill="#7dd3fc" font-size="10" font-family="Fira Code, monospace">Precisión independiente de N</text>
    </svg>
  `;
}

/**
 * Slide 6 — Animated Mixed Calendar Alignment (252 trading days vs 365 crypto days).
 */
export function renderCalendarAlignSvg(): string {
  const days = ["Vie", "Sáb", "Dom", "Lun", "Mar"];
  const xPos = [118, 198, 278, 358, 438];
  return `
    <svg viewBox="0 0 480 176" class="chart-svg anim-svg" role="img" aria-label="Alineación temporal de acciones 252 días y criptomonedas 365 días">
      <text x="12" y="43" fill="#7dd3fc" font-size="10.5" font-weight="600" font-family="Fira Code, monospace">ETF 252d</text>
      <text x="12" y="105" fill="#fbbf24" font-size="10.5" font-weight="600" font-family="Fira Code, monospace">BTC 365d</text>
      <text x="12" y="160" fill="#22c55e" font-size="10.5" font-weight="600" font-family="Fira Code, monospace">FinRisk</text>
      ${days
        .map(
          (d, i) => `
          <text x="${xPos[i]}" y="18" text-anchor="middle" fill="#94a3b8" font-size="10" font-family="Fira Code, monospace">${d}</text>
          ${
            i === 1 || i === 2
              ? `<rect x="${xPos[i] - 20}" y="28" width="40" height="22" rx="4" fill="rgba(239,68,68,0.12)" stroke="rgba(239,68,68,0.45)" stroke-dasharray="3 2" />
                 <text x="${xPos[i]}" y="43" text-anchor="middle" fill="#fca5a5" font-size="9" font-family="Fira Code, monospace">Cerr.</text>`
              : `<rect x="${xPos[i] - 20}" y="28" width="40" height="22" rx="4" fill="rgba(56,189,248,0.22)" stroke="#38bdf8" />
                 <text x="${xPos[i]}" y="43" text-anchor="middle" fill="#f8fafc" font-size="9.5" font-family="Fira Code, monospace">S_${i}</text>`
          }
          <rect x="${xPos[i] - 20}" y="90" width="40" height="22" rx="4" fill="rgba(245,158,11,0.22)" stroke="#f59e0b" />
          <text x="${xPos[i]}" y="105" text-anchor="middle" fill="#fef3c7" font-size="9.5" font-family="Fira Code, monospace">C_${i}</text>
        `,
        )
        .join("")}
      <path class="draw-path" data-draw-delay="0.2" d="M 118 118 Q 238 144 358 118" fill="none" stroke="#22c55e" stroke-width="2.4" />
      <circle class="cal-packet" cx="118" cy="118" r="5" fill="#22c55e" />
      <text x="278" y="160" text-anchor="middle" fill="#86efac" font-size="10.2" font-weight="600" font-family="Fira Code, monospace">ln(S_Lun / S_Vie) integra sábado + domingo</text>
    </svg>
  `;
}

/**
 * Slide 7 — Animated GBM vs Multivariate Student-t Dual-Path Race.
 */
export function renderGbmVsStudentSvg(): string {
  return `
    <svg viewBox="0 0 500 212" class="chart-svg anim-svg" role="img" aria-label="Trayectorias animadas comparando GBM normal frente a t de Student de colas pesadas">
      <line x1="42" y1="95" x2="482" y2="95" stroke="rgba(148,163,184,0.2)" stroke-dasharray="4 3" />
      <text x="36" y="99" text-anchor="end" fill="#94a3b8" font-size="10" font-family="Fira Code, monospace">100</text>
      <text x="36" y="34" text-anchor="end" fill="#94a3b8" font-size="10" font-family="Fira Code, monospace">135</text>
      <text x="36" y="176" text-anchor="end" fill="#94a3b8" font-size="10" font-family="Fira Code, monospace">62</text>

      <!-- GBM smoother trajectory -->
      <path class="draw-path" data-draw-delay="0.1" d="M 46 95 L 92 89 L 138 96 L 184 82 L 230 88 L 276 76 L 322 83 L 368 72 L 414 78 L 474 68" fill="none" stroke="#22c55e" stroke-width="2.4" />
      <!-- Student-t with heavy-tail crash jump -->
      <path class="draw-path" data-draw-delay="0.28" d="M 46 95 L 92 92 L 138 104 L 184 89 L 230 142 L 276 168 L 322 154 L 368 138 L 414 146 L 474 134" fill="none" stroke="#38bdf8" stroke-width="2.6" />
      <circle class="tail-shock-ring" cx="276" cy="168" r="7" fill="none" stroke="#ef4444" stroke-width="2" />
      <circle cx="276" cy="168" r="3.5" fill="#ef4444" />

      <text x="474" y="52" text-anchor="end" fill="#86efac" font-size="10.5" font-weight="600" font-family="Fira Code, monospace">GBM (Normal · CVaR 99%: 26.7%)</text>
      <text x="474" y="118" text-anchor="end" fill="#7dd3fc" font-size="10.5" font-weight="600" font-family="Fira Code, monospace">t-Student (ν̂ · CVaR 99%: 38.2%)</text>
      <text x="276" y="199" text-anchor="middle" fill="#fca5a5" font-size="10" font-family="Fira Code, monospace">Evento extremo capturado por √((ν−2)/χ²_ν)</text>
    </svg>
  `;
}

/**
 * Slide 8 — Animated 3-State Markov Regime Switching Graph.
 */
export function renderMarkovGraphSvg(): string {
  return `
    <svg viewBox="0 0 500 232" class="chart-svg anim-svg" role="img" aria-label="Diagrama animado de cadena de Markov de tres estados: Normal, Crisis y Recuperación">
      <defs>
        <marker id="mk-arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#94a3b8" />
        </marker>
      </defs>

      <!-- Transition arcs -->
      <path class="draw-path" data-draw-delay="0.1" d="M 152 84 Q 250 40 348 84" fill="none" stroke="rgba(239,68,68,0.78)" stroke-width="2" marker-end="url(#mk-arrow)" />
      <path class="draw-path" data-draw-delay="0.2" d="M 374 132 Q 344 176 294 182" fill="none" stroke="rgba(245,158,11,0.82)" stroke-width="2" marker-end="url(#mk-arrow)" />
      <path class="draw-path" data-draw-delay="0.3" d="M 206 182 Q 152 176 126 132" fill="none" stroke="rgba(34,197,94,0.82)" stroke-width="2" marker-end="url(#mk-arrow)" />

      <!-- Edge probabilities -->
      <text x="250" y="50" text-anchor="middle" fill="#fca5a5" font-size="10" font-family="Fira Code, monospace">P₀₁ = 0.04 (Choque)</text>
      <text x="382" y="176" text-anchor="middle" fill="#fde68a" font-size="10" font-family="Fira Code, monospace">P₁₂ = 0.14</text>
      <text x="118" y="176" text-anchor="middle" fill="#86efac" font-size="10" font-family="Fira Code, monospace">P₂₀ = 0.19</text>

      <!-- State 0: Normal -->
      <g class="mk-node" data-mk-state="0">
        <circle cx="110" cy="96" r="40" fill="rgba(34,197,94,0.16)" stroke="#22c55e" stroke-width="2.2" />
        <text x="110" y="92" text-anchor="middle" fill="#f8fafc" font-size="11.5" font-weight="600">Normal</text>
        <text x="110" y="109" text-anchor="middle" fill="#86efac" font-size="9" font-family="Fira Code, monospace">s=0 · L⁽⁰⁾</text>
      </g>

      <!-- State 1: Crisis -->
      <g class="mk-node" data-mk-state="1">
        <circle cx="390" cy="96" r="40" fill="rgba(239,68,68,0.16)" stroke="#ef4444" stroke-width="2.2" />
        <text x="390" y="92" text-anchor="middle" fill="#f8fafc" font-size="11.5" font-weight="600">Crisis</text>
        <text x="390" y="109" text-anchor="middle" fill="#fca5a5" font-size="9" font-family="Fira Code, monospace">s=1 · L⁽¹⁾</text>
      </g>

      <!-- State 2: Recuperación -->
      <g class="mk-node" data-mk-state="2">
        <circle cx="250" cy="182" r="40" fill="rgba(56,189,248,0.16)" stroke="#38bdf8" stroke-width="2.2" />
        <text x="250" y="178" text-anchor="middle" fill="#f8fafc" font-size="11" font-weight="600">Recup.</text>
        <text x="250" y="195" text-anchor="middle" fill="#7dd3fc" font-size="9" font-family="Fira Code, monospace">s=2 · L⁽²⁾</text>
      </g>

      <!-- Live synchronized state readout (HyperFrames chart-scrub-readout) -->
      <rect x="136" y="4" width="228" height="22" rx="11" fill="rgba(15,23,42,0.94)" stroke="rgba(148,163,184,0.38)" stroke-width="1" />
      <text class="mk-readout hf-readout-text" x="250" y="18.5" text-anchor="middle" fill="#86efac" font-size="9.5" font-weight="600" font-family="Fira Code, monospace">Estado s=0 · Normal (L⁽⁰⁾)</text>

      <!-- Animated active state token riding the rim (never covers text) -->
      <circle class="mk-token" cx="110" cy="56" r="6" fill="#f8fafc" stroke="#22c55e" stroke-width="2.5" />
    </svg>
  `;
}

/**
 * Slide 9 — Animated CCC-GARCH(1,1) Volatility Clustering Waveform.
 */
export function renderGarchClusterSvg(): string {
  return `
    <svg viewBox="0 0 470 168" class="chart-svg anim-svg" role="img" aria-label="Agrupamiento de volatilidad condicional CCC-GARCH(1,1)">
      <line x1="32" y1="132" x2="454" y2="132" stroke="rgba(148,163,184,0.24)" />
      <line x1="32" y1="98" x2="454" y2="98" stroke="rgba(148,163,184,0.16)" stroke-dasharray="4 3" />
      <text x="26" y="102" text-anchor="end" fill="#94a3b8" font-size="9.5" font-family="Fira Code, monospace">σ̄</text>
      <path class="draw-path" data-draw-delay="0.1" d="M 34 100 L 68 102 L 102 96 L 136 99 L 166 40 L 194 56 L 222 68 L 254 80 L 288 88 L 320 54 L 352 70 L 386 84 L 420 93 L 452 97" fill="none" stroke="#a78bfa" stroke-width="2.6" />
      <rect class="garch-scan" x="34" y="30" width="2" height="102" fill="#38bdf8" opacity="0.75" />
      <circle class="garch-dot" cx="34" cy="100" r="4.8" fill="#38bdf8" stroke="#020617" stroke-width="1.5" />
      <rect x="242" y="4" width="212" height="20" rx="10" fill="rgba(15,23,42,0.92)" stroke="rgba(167,139,250,0.45)" stroke-width="1" />
      <text class="garch-readout hf-readout-text" x="348" y="17.5" text-anchor="middle" fill="#e2e8f0" font-size="9.2" font-weight="600" font-family="Fira Code, monospace">Calma · σₜ = 1.15%</text>
      <text x="166" y="31" text-anchor="middle" fill="#fca5a5" font-size="9.5" font-family="Fira Code, monospace">Choque ε²_{t-1}</text>
      <text x="245" y="154" text-anchor="middle" fill="#cbd5e1" font-size="10" font-family="Fira Code, monospace">Persistencia α + β &lt; 1 · Reversión a varianza de largo plazo σ̄²</text>
    </svg>
  `;
}

/**
 * Slide 10 — Animated Antithetic Variates Mirror Paths (Z and -Z converging to Y_AV).
 */
export function renderAntitheticSvg(): string {
  return `
    <svg viewBox="0 0 470 155" class="chart-svg anim-svg" role="img" aria-label="Trayectorias espejo Z y menos Z de variables antitéticas reduciendo varianza">
      <line x1="36" y1="78" x2="448" y2="78" stroke="rgba(148,163,184,0.22)" stroke-dasharray="4 3" />
      <path class="draw-path" data-draw-delay="0.1" d="M 38 78 L 106 58 L 174 44 L 242 52 L 310 30 L 378 36 L 444 24" fill="none" stroke="#22c55e" stroke-width="2.2" />
      <path class="draw-path" data-draw-delay="0.1" d="M 38 78 L 106 98 L 174 112 L 242 104 L 310 126 L 378 120 L 444 132" fill="none" stroke="#ef4444" stroke-width="2.2" />
      <path class="draw-path" data-draw-delay="0.45" d="M 38 78 L 106 77 L 174 75 L 242 74 L 310 72 L 378 70 L 444 68" fill="none" stroke="#38bdf8" stroke-width="2.8" />
      <text x="444" y="18" text-anchor="end" fill="#86efac" font-size="10" font-family="Fira Code, monospace">Y⁺ = g(+Z)</text>
      <text x="444" y="62" text-anchor="end" fill="#7dd3fc" font-size="10.5" font-weight="600" font-family="Fira Code, monospace">Ȳ_AV = ½(Y⁺ + Y⁻)</text>
      <text x="444" y="146" text-anchor="end" fill="#fca5a5" font-size="10" font-family="Fira Code, monospace">Y⁻ = g(−Z)</text>
    </svg>
  `;
}

/**
 * Slide 12 — Animated Rolling Window Out-of-Sample Kupiec Scanner (W = 60 days).
 */
export function renderKupiecScannerSvg(): string {
  const returns = [
    0.8, -0.5, 1.1, -1.2, 0.4, -0.9, 0.7, -2.9, 0.6, 1.0,
    -0.4, -1.4, 0.9, -0.7, -3.4, 1.3, 0.5, -1.1, -0.6, 0.8,
  ];
  const baseLine = 78;
  const varLineY = 114;
  const bars = returns
    .map((r, i) => {
      const x = 36 + i * 20;
      const h = Math.abs(r) * 16;
      const y = r >= 0 ? baseLine - h : baseLine;
      const breach = r < -2.3;
      const color = breach ? "#ef4444" : r >= 0 ? "#22c55e" : "#64748b";
      return `
        <rect x="${x}" y="${y.toFixed(1)}" width="12" height="${h.toFixed(1)}" rx="2" fill="${color}" fill-opacity="${breach ? "0.95" : "0.65"}" />
        ${breach ? `<circle class="breach-ping" cx="${x + 6}" cy="${(y + h + 7).toFixed(1)}" r="3.5" fill="#ef4444" />` : ""}
      `;
    })
    .join("");

  return `
    <svg viewBox="0 0 460 172" class="chart-svg anim-svg" role="img" aria-label="Escáner animado de ventana móvil W igual a 60 días detectando excepciones de VaR">
      <rect class="kupiec-window" x="34" y="26" width="96" height="118" rx="6" fill="rgba(56,189,248,0.12)" stroke="#38bdf8" stroke-width="1.4" stroke-dasharray="4 3" />
      <line x1="28" y1="${baseLine}" x2="444" y2="${baseLine}" stroke="rgba(148,163,184,0.28)" />
      <line x1="28" y1="${varLineY}" x2="444" y2="${varLineY}" stroke="#f59e0b" stroke-width="1.8" stroke-dasharray="5 3" />
      ${bars}
      <text x="444" y="${varLineY - 5}" text-anchor="end" fill="#fbbf24" font-size="9.5" font-family="Fira Code, monospace">−VaR_{t,α}</text>
      <rect x="112" y="2" width="236" height="19" rx="9.5" fill="rgba(15,23,42,0.92)" stroke="rgba(56,189,248,0.45)" stroke-width="1" />
      <text class="kupiec-readout hf-readout-text" x="230" y="14.5" text-anchor="middle" fill="#7dd3fc" font-size="9" font-weight="600" font-family="Fira Code, monospace">Ventana W=60 · Cobertura OK ✓</text>
      <text x="230" y="162" text-anchor="middle" fill="#cbd5e1" font-size="10" font-family="Fira Code, monospace">Ventana móvil [t−W, t−1] → evalúa r_t (cero data leakage)</text>
    </svg>
  `;
}

/**
 * Slide 13 — Animated Efficient Frontier & Shrinkage Stabilization.
 */
export function renderFrontierShrinkageSvg(): string {
  return `
    <svg viewBox="0 0 480 185" class="chart-svg anim-svg" role="img" aria-label="Frontera eficiente de Markowitz comparando estimador muestral frente a Shrinkage">
      <line x1="46" y1="152" x2="456" y2="152" stroke="rgba(148,163,184,0.28)" />
      <line x1="46" y1="20" x2="46" y2="152" stroke="rgba(148,163,184,0.28)" />
      <text x="250" y="174" text-anchor="middle" fill="#94a3b8" font-size="10" font-family="Fira Code, monospace">Volatilidad anualizada σ_p</text>
      <text x="16" y="88" transform="rotate(-90 16 88)" text-anchor="middle" fill="#94a3b8" font-size="10" font-family="Fira Code, monospace">Retorno μ_p</text>

      <!-- Naive noisy frontier -->
      <path class="draw-path" data-draw-delay="0.1" d="M 110 132 Q 165 50 420 34" fill="none" stroke="#64748b" stroke-width="2" stroke-dasharray="5 4" />
      <!-- Stabilized Shrinkage frontier -->
      <path class="draw-path" data-draw-delay="0.3" d="M 96 126 Q 175 62 396 52" fill="none" stroke="#22c55e" stroke-width="2.8" />
      <!-- Capital Market Line -->
      <path class="draw-path" data-draw-delay="0.55" d="M 46 138 L 360 30" fill="none" stroke="#38bdf8" stroke-width="1.6" stroke-dasharray="3 3" />

      <circle class="pulse-node" cx="198" cy="86" r="6" fill="#22c55e" stroke="#020617" stroke-width="2" />
      <text x="210" y="106" fill="#f8fafc" font-size="10.5" font-weight="600" font-family="Fira Code, monospace">Cartera Tangente (Shrinkage)</text>
      <text x="454" y="24" text-anchor="end" fill="#94a3b8" font-size="9.5" font-family="Fira Code, monospace">Muestral ingenuo (inestable)</text>
    </svg>
  `;
}

/**
 * Slide 14 — Animated Dual Algorithm Visualizer: Branch-and-Bound Tree + Hit-and-Run Polytope.
 */
export function renderOptAlgorithmsSvg(): string {
  return `
    <svg viewBox="0 0 520 202" class="chart-svg anim-svg" role="img" aria-label="Animación comparativa de poda Branch-and-Bound espectral y caminata Hit-and-Run MCMC">
      <!-- Left half: Branch-and-Bound Tree -->
      <text x="125" y="18" text-anchor="middle" fill="#7dd3fc" font-size="10.5" font-weight="600" font-family="Fira Code, monospace">Backtracking Espectral (Poda)</text>
      <line x1="125" y1="36" x2="65" y2="80" stroke="#38bdf8" stroke-width="1.8" />
      <line x1="125" y1="36" x2="125" y2="80" stroke="#22c55e" stroke-width="2.2" />
      <line x1="125" y1="36" x2="185" y2="80" stroke="#ef4444" stroke-width="1.6" stroke-dasharray="4 3" />
      <line x1="125" y1="80" x2="96" y2="132" stroke="#22c55e" stroke-width="2.2" />
      <line x1="125" y1="80" x2="156" y2="132" stroke="#ef4444" stroke-width="1.6" stroke-dasharray="4 3" />

      <circle cx="125" cy="36" r="8" fill="#0f172a" stroke="#38bdf8" stroke-width="2" />
      <circle cx="65" cy="80" r="7" fill="#0f172a" stroke="#64748b" stroke-width="1.6" />
      <circle cx="125" cy="80" r="8" fill="rgba(34,197,94,0.22)" stroke="#22c55e" stroke-width="2" />
      <circle class="prune-node" cx="185" cy="80" r="8" fill="rgba(239,68,68,0.22)" stroke="#ef4444" stroke-width="2" />
      <circle class="pulse-node" cx="96" cy="132" r="9" fill="#22c55e" />
      <circle class="prune-node" cx="156" cy="132" r="7" fill="rgba(239,68,68,0.22)" stroke="#ef4444" stroke-width="2" />
      <text x="185" y="102" text-anchor="middle" fill="#fca5a5" font-size="9" font-family="Fira Code, monospace">Podada ×</text>
      <text x="96" y="154" text-anchor="middle" fill="#86efac" font-size="9.5" font-weight="600" font-family="Fira Code, monospace">Óptimo w*</text>

      <!-- Divider -->
      <line x1="256" y1="16" x2="256" y2="176" stroke="rgba(148,163,184,0.18)" />

      <!-- Right half: Hit-and-Run MCMC Convex Polytope -->
      <text x="388" y="18" text-anchor="middle" fill="#86efac" font-size="10.5" font-weight="600" font-family="Fira Code, monospace">Las Vegas Hit-and-Run MCMC</text>
      <polygon points="388,36 476,144 300,144" fill="rgba(34,197,94,0.08)" stroke="rgba(148,163,184,0.45)" stroke-width="1.6" />
      <polygon points="388,58 446,130 330,130" fill="rgba(56,189,248,0.1)" stroke="#38bdf8" stroke-dasharray="3 3" stroke-width="1.2" />
      <path class="draw-path" data-draw-delay="0.2" d="M 356 122 L 418 106 L 372 78 L 402 92" fill="none" stroke="#f59e0b" stroke-width="2" />
      <circle class="mcmc-trail" cx="418" cy="106" r="3" fill="#f59e0b" opacity="0.2" />
      <circle class="mcmc-trail" cx="372" cy="78" r="3" fill="#f59e0b" opacity="0.2" />
      <circle class="mcmc-trail" cx="402" cy="92" r="3.8" fill="#22c55e" opacity="0.2" />
      <circle class="mcmc-walker" cx="356" cy="122" r="5.5" fill="#22c55e" stroke="#020617" stroke-width="1.8" />
      <text class="mcmc-readout hf-readout-text" x="388" y="164" text-anchor="middle" fill="#86efac" font-size="9.2" font-weight="600" font-family="Fira Code, monospace">Iter 1 · Burn-in politopo</text>
      <text x="388" y="186" text-anchor="middle" fill="#cbd5e1" font-size="9.5" font-family="Fira Code, monospace">Politopo ∑w_i=1, [w_min, w_max]</text>
    </svg>
  `;
}

/**
 * Slide 16 — Animated Multi-Worker Parallel Lanes vs Serial Bottleneck (Amdahl).
 */
export function renderParallelLanesSvg(): string {
  return `
    <svg viewBox="0 0 470 142" class="chart-svg anim-svg" role="img" aria-label="Carriles paralelos de trabajadores con SeedSequence y fase secuencial de Amdahl">
      <text x="12" y="24" fill="#94a3b8" font-size="9.5" font-family="Fira Code, monospace">W1</text>
      <text x="12" y="50" fill="#94a3b8" font-size="9.5" font-family="Fira Code, monospace">W2</text>
      <text x="12" y="76" fill="#94a3b8" font-size="9.5" font-family="Fira Code, monospace">W3</text>
      <text x="12" y="102" fill="#94a3b8" font-size="9.5" font-family="Fira Code, monospace">W4</text>

      <!-- Serial setup (1-f) -->
      <rect x="42" y="12" width="44" height="96" rx="4" fill="rgba(245,158,11,0.28)" stroke="#f59e0b" />
      <text x="64" y="64" text-anchor="middle" fill="#fde68a" font-size="9" font-family="Fira Code, monospace">Init</text>

      <!-- Parallel workers (f) -->
      <rect class="worker-bar" x="96" y="13" width="246" height="16" rx="4" fill="#38bdf8" fill-opacity="0.82" />
      <rect class="worker-bar" x="96" y="39" width="232" height="16" rx="4" fill="#22c55e" fill-opacity="0.82" />
      <rect class="worker-bar" x="96" y="65" width="252" height="16" rx="4" fill="#38bdf8" fill-opacity="0.82" />
      <rect class="worker-bar" x="96" y="91" width="238" height="16" rx="4" fill="#22c55e" fill-opacity="0.82" />

      <!-- Serial aggregation -->
      <rect x="358" y="12" width="96" height="96" rx="4" fill="rgba(239,68,68,0.22)" stroke="#ef4444" />
      <text x="406" y="56" text-anchor="middle" fill="#fecaca" font-size="9.5" font-family="Fira Code, monospace">Agregación</text>
      <text x="406" y="72" text-anchor="middle" fill="#fca5a5" font-size="9" font-family="Fira Code, monospace">(1 − f)</text>

      <text x="235" y="130" text-anchor="middle" fill="#cbd5e1" font-size="9.5" font-family="Fira Code, monospace">SeedSequence.spawn(P) → flujos independientes sin contención</text>
    </svg>
  `;
}

/**
 * Slide 17 — Animated 4-Layer Architecture Request & Data Pipeline.
 */
export function renderArchitectureFlowSvg(): string {
  const layers = [
    { x: 14, label: "Frontend", sub: "React 19 · TS", color: "#22c55e" },
    { x: 138, label: "API REST", sub: "FastAPI /v1", color: "#38bdf8" },
    { x: 262, label: "Motor NumPy", sub: "9 módulos", color: "#f59e0b" },
    { x: 386, label: "Caché JSON", sub: "RLock + atomic", color: "#a78bfa" },
  ];
  return `
    <svg viewBox="0 0 500 118" class="chart-svg anim-svg" role="img" aria-label="Flujo animado entre las cuatro capas arquitectónicas de FinRisk">
      <line x1="114" y1="50" x2="138" y2="50" stroke="#64748b" stroke-width="2" />
      <line x1="238" y1="50" x2="262" y2="50" stroke="#64748b" stroke-width="2" />
      <line x1="362" y1="50" x2="386" y2="50" stroke="#64748b" stroke-width="2" />
      ${layers
        .map(
          (l, idx) => `
          <rect class="arch-layer" data-arch-idx="${idx}" x="${l.x}" y="20" width="100" height="60" rx="8" fill="rgba(15,23,42,0.92)" stroke="${l.color}" stroke-width="1.8" />
          <text x="${l.x + 50}" y="45" text-anchor="middle" fill="#f8fafc" font-size="11" font-weight="600">${l.label}</text>
          <text x="${l.x + 50}" y="64" text-anchor="middle" fill="#94a3b8" font-size="9.5" font-family="Fira Code, monospace">${l.sub}</text>
        `,
        )
        .join("")}
      <circle class="arch-packet" cx="64" cy="50" r="5" fill="#22c55e" />
      <text class="arch-readout hf-readout-text" x="250" y="103" text-anchor="middle" fill="#86efac" font-size="9.5" font-weight="600" font-family="Fira Code, monospace">1. Frontend → POST /api/v1/simulations/monte-carlo</text>
    </svg>
  `;
}

/**
 * Starts GSAP stroke-draw & looping micro-animations inside the active slide.
 * Returns a cleanup callback to kill all looping tweens when leaving the slide.
 */
export function startSlideDiagramAnimations(slideEl: HTMLElement): () => void {
  if (prefersReducedMotion()) {
    return () => {};
  }

  const tweens: (gsap.core.Tween | gsap.core.Timeline)[] = [];

  // 1. Draw SVG paths via strokeDashoffset
  slideEl.querySelectorAll<SVGPathElement>(".draw-path").forEach((path) => {
    const len = typeof path.getTotalLength === "function" ? path.getTotalLength() : 280;
    const delay = Number(path.dataset.drawDelay ?? "0.15");
    gsap.set(path, { strokeDasharray: len, strokeDashoffset: len });
    tweens.push(
      gsap.to(path, {
        strokeDashoffset: 0,
        duration: 1.05,
        delay,
        ease: "power2.out",
      }),
    );
  });

  // 2. Calendar weekend packet glide (Slide 6)
  const calPacket = slideEl.querySelector<SVGCircleElement>(".cal-packet");
  if (calPacket) {
    const tl = gsap.timeline({ repeat: -1, repeatDelay: 0.6 });
    tl.fromTo(
      calPacket,
      { attr: { cx: 118, cy: 118 } },
      { attr: { cx: 238, cy: 131 }, duration: 0.75, ease: "sine.inOut" },
    ).to(calPacket, {
      attr: { cx: 358, cy: 118 },
      duration: 0.75,
      ease: "sine.inOut",
    });
    tweens.push(tl);
  }

  // 3. Markov state-hopping token + active node highlight & live readout (Slide 8)
  const mkToken = slideEl.querySelector<SVGCircleElement>(".mk-token");
  if (mkToken) {
    const mkReadout = slideEl.querySelector<SVGTextElement>(".mk-readout");
    const mkNodes = slideEl.querySelectorAll<SVGGElement>(".mk-node");
    const highlightState = (idx: number, label: string, color: string) => {
      if (mkReadout) {
        mkReadout.textContent = label;
        mkReadout.setAttribute("fill", color);
      }
      mkNodes.forEach((node) => {
        const isCurrent = Number(node.dataset.mkState) === idx;
        gsap.to(node, {
          opacity: isCurrent ? 1 : 0.78,
          duration: 0.25,
          ease: "power2.out",
        });
      });
    };
    highlightState(0, "Estado s=0 · Normal (L⁽⁰⁾)", "#86efac");
    const tl = gsap.timeline({ repeat: -1, repeatDelay: 0.65 });
    tl.to(mkToken, {
      attr: { cx: 390, cy: 56, stroke: "#ef4444" },
      duration: 1.0,
      delay: 0.7,
      ease: "power2.inOut",
      onComplete: () => highlightState(1, "⚡ Estado s=1 · Crisis (L⁽¹⁾)", "#fca5a5"),
    })
      .to(mkToken, {
        attr: { cx: 250, cy: 142, stroke: "#38bdf8" },
        duration: 1.0,
        delay: 0.85,
        ease: "power2.inOut",
        onComplete: () => highlightState(2, "↗ Estado s=2 · Recup. (L⁽²⁾)", "#7dd3fc"),
      })
      .to(mkToken, {
        attr: { cx: 110, cy: 56, stroke: "#22c55e" },
        duration: 1.0,
        delay: 0.85,
        ease: "power2.inOut",
        onComplete: () => highlightState(0, "Estado s=0 · Normal (L⁽⁰⁾)", "#86efac"),
      });
    tweens.push(tl);
  }

  // 4. GARCH volatility single-driver chart-scrub-readout (Slide 9)
  const garchScan = slideEl.querySelector<SVGRectElement>(".garch-scan");
  if (garchScan) {
    const garchDot = slideEl.querySelector<SVGCircleElement>(".garch-dot");
    const garchReadout = slideEl.querySelector<SVGTextElement>(".garch-readout");
    const garchPts = [
      { x: 34, y: 100, txt: "Calma · σₜ = 1.15%", col: "#cbd5e1" },
      { x: 68, y: 102, txt: "Calma · σₜ = 1.10%", col: "#cbd5e1" },
      { x: 102, y: 96, txt: "Calma · σₜ = 1.24%", col: "#cbd5e1" },
      { x: 136, y: 99, txt: "Pre-choque · σₜ = 1.18%", col: "#cbd5e1" },
      { x: 166, y: 40, txt: "⚡ Choque ε² → σₜ = 4.28%", col: "#fca5a5" },
      { x: 194, y: 56, txt: "Persistencia β · σₜ = 3.40%", col: "#fde68a" },
      { x: 222, y: 68, txt: "Decaimiento · σₜ = 2.76%", col: "#fde68a" },
      { x: 254, y: 80, txt: "Reversión · σₜ = 2.12%", col: "#e2e8f0" },
      { x: 288, y: 88, txt: "Estabilizando · σₜ = 1.68%", col: "#e2e8f0" },
      { x: 320, y: 54, txt: "⚡ Réplica · σₜ = 3.52%", col: "#fca5a5" },
      { x: 352, y: 70, txt: "Persistencia β · σₜ = 2.65%", col: "#fde68a" },
      { x: 386, y: 84, txt: "Reversión · σₜ = 1.90%", col: "#e2e8f0" },
      { x: 420, y: 93, txt: "Cerca de σ̄ · σₜ = 1.42%", col: "#86efac" },
      { x: 452, y: 97, txt: "Equilibrio σ̄ · σₜ = 1.22%", col: "#86efac" },
    ];
    const driver = { p: 0 };
    let lastIdx = -1;
    tweens.push(
      gsap.to(driver, {
        p: 1,
        duration: 4.8,
        repeat: -1,
        repeatDelay: 0.6,
        ease: "none",
        onUpdate: () => {
          const f = driver.p * (garchPts.length - 1);
          const i = Math.min(garchPts.length - 2, Math.floor(f));
          const t = f - i;
          const x = garchPts[i].x + (garchPts[i + 1].x - garchPts[i].x) * t;
          const y = garchPts[i].y + (garchPts[i + 1].y - garchPts[i].y) * t;
          garchScan.setAttribute("x", x.toFixed(1));
          if (garchDot) {
            garchDot.setAttribute("cx", x.toFixed(1));
            garchDot.setAttribute("cy", y.toFixed(1));
          }
          const idx = Math.round(f);
          if (idx !== lastIdx && garchReadout) {
            garchReadout.textContent = garchPts[idx].txt;
            garchReadout.setAttribute("fill", garchPts[idx].col);
            lastIdx = idx;
          }
        },
      }),
    );
  }

  // 5. Rolling Kupiec window single-driver scanner + breach callouts (Slide 12)
  const kupiecWin = slideEl.querySelector<SVGRectElement>(".kupiec-window");
  if (kupiecWin) {
    const kupiecReadout = slideEl.querySelector<SVGTextElement>(".kupiec-readout");
    const driver = { x: 34 };
    let lastState = "";
    tweens.push(
      gsap.to(driver, {
        x: 344,
        duration: 4.6,
        repeat: -1,
        yoyo: true,
        ease: "sine.inOut",
        onUpdate: () => {
          kupiecWin.setAttribute("x", driver.x.toFixed(1));
          const headX = driver.x + 96;
          let state = "ok";
          let label = "Ventana W=60 · Cobertura OK ✓";
          let color = "#86efac";
          if (Math.abs(headX - 182) < 24) {
            state = "b1";
            label = "⚠ Excepción #1 (rₜ = −2.9% < −VaR)";
            color = "#fca5a5";
          } else if (Math.abs(headX - 322) < 24) {
            state = "b2";
            label = "⚠ Excepción #2 (rₜ = −3.4% → LR_POF)";
            color = "#fca5a5";
          }
          if (state !== lastState && kupiecReadout) {
            kupiecReadout.textContent = label;
            kupiecReadout.setAttribute("fill", color);
            lastState = state;
          }
        },
      }),
    );
  }

  // 6. Branch-and-Bound prune pulses + Hit-and-Run MCMC walker & trail (Slide 14)
  const pruneNodes = slideEl.querySelectorAll<SVGCircleElement>(".prune-node");
  if (pruneNodes.length) {
    tweens.push(
      gsap.fromTo(
        pruneNodes,
        { opacity: 0.95 },
        {
          opacity: 0.25,
          duration: 0.85,
          stagger: 0.35,
          repeat: -1,
          yoyo: true,
          ease: "power2.inOut",
        },
      ),
    );
  }
  const mcmcWalker = slideEl.querySelector<SVGCircleElement>(".mcmc-walker");
  if (mcmcWalker) {
    const trails = slideEl.querySelectorAll<SVGCircleElement>(".mcmc-trail");
    const mcmcReadout = slideEl.querySelector<SVGTextElement>(".mcmc-readout");
    const setStep = (idx: number, txt: string, col: string) => {
      if (mcmcReadout) {
        mcmcReadout.textContent = txt;
        mcmcReadout.setAttribute("fill", col);
      }
      trails.forEach((tr, i) => {
        gsap.to(tr, { opacity: i <= idx ? 0.9 : 0.15, duration: 0.2 });
      });
    };
    const tl = gsap.timeline({ repeat: -1, repeatDelay: 0.55 });
    tl.to(mcmcWalker, {
      attr: { cx: 418, cy: 106 },
      duration: 0.72,
      ease: "power2.out",
      onComplete: () => setStep(0, "Iter 14 · Sharpe 1.18", "#fde68a"),
    })
      .to(mcmcWalker, {
        attr: { cx: 372, cy: 78 },
        duration: 0.72,
        ease: "power2.out",
        onComplete: () => setStep(1, "Iter 46 · Sharpe 1.49", "#7dd3fc"),
      })
      .to(mcmcWalker, {
        attr: { cx: 402, cy: 92 },
        duration: 0.72,
        ease: "power2.out",
        onComplete: () => setStep(2, "Iter 89 · Sharpe 1.72 ≥ Meta ✓", "#86efac"),
      })
      .to(mcmcWalker, {
        attr: { cx: 356, cy: 122 },
        duration: 0.85,
        delay: 0.45,
        ease: "power2.inOut",
        onStart: () => setStep(-1, "Reiniciando caminata MCMC...", "#94a3b8"),
      });
    tweens.push(tl);
  }

  // 7. Parallel worker bars expanding in unison (Slide 16)
  const workerBars = slideEl.querySelectorAll<SVGRectElement>(".worker-bar");
  if (workerBars.length) {
    tweens.push(
      gsap.fromTo(
        workerBars,
        { scaleX: 0, transformOrigin: "left center" },
        {
          scaleX: 1,
          duration: 1.15,
          stagger: 0.08,
          repeat: -1,
          repeatDelay: 1.4,
          ease: "power2.out",
        },
      ),
    );
  }

  // 8. Architecture request packet moving across 4 layers with synchronized stage glow (Slide 17)
  const archPacket = slideEl.querySelector<SVGCircleElement>(".arch-packet");
  if (archPacket) {
    const archLayers = slideEl.querySelectorAll<SVGRectElement>(".arch-layer");
    const archReadout = slideEl.querySelector<SVGTextElement>(".arch-readout");
    const setLayer = (idx: number, txt: string, col: string) => {
      if (archReadout) {
        archReadout.textContent = txt;
        archReadout.setAttribute("fill", col);
      }
      archLayers.forEach((box) => {
        const active = Number(box.dataset.archIdx) === idx;
        gsap.to(box, {
          fillOpacity: active ? 1 : 0.45,
          strokeWidth: active ? 2.6 : 1.4,
          duration: 0.22,
        });
      });
    };
    setLayer(0, "1. Frontend → POST /api/v1/simulations/monte-carlo", "#86efac");
    const tl = gsap.timeline({ repeat: -1, repeatDelay: 0.4 });
    tl.to(archPacket, {
      attr: { cx: 188, fill: "#38bdf8" },
      duration: 0.72,
      delay: 0.35,
      ease: "power2.inOut",
      onComplete: () => setLayer(1, "2. FastAPI → Validación Pydantic v2 (422 guard)", "#7dd3fc"),
    })
      .to(archPacket, {
        attr: { cx: 312, fill: "#f59e0b" },
        duration: 0.72,
        delay: 0.35,
        ease: "power2.inOut",
        onComplete: () => setLayer(2, "3. Motor NumPy → Cholesky + M rutas vectorizadas", "#fde68a"),
      })
      .to(archPacket, {
        attr: { cx: 436, fill: "#a78bfa" },
        duration: 0.72,
        delay: 0.35,
        ease: "power2.inOut",
        onComplete: () => setLayer(3, "4. LocalJSONStore → Escritura atómica RLock", "#d8b4fe"),
      })
      .to(archPacket, {
        attr: { cx: 64, fill: "#22c55e" },
        duration: 0.85,
        delay: 0.45,
        ease: "power2.inOut",
        onComplete: () => setLayer(0, "1. Respuesta JSON → Gráficos Fan Chart & VaR", "#86efac"),
      });
    tweens.push(tl);
  }

  // 9. Subtle emphasis pulse on key SVG anchor nodes (not UI status dots)
  const shockRing = slideEl.querySelector<SVGCircleElement>(".tail-shock-ring");
  if (shockRing) {
    tweens.push(
      gsap.fromTo(
        shockRing,
        { attr: { r: 6 }, opacity: 0.95 },
        { attr: { r: 15 }, opacity: 0.15, duration: 1.3, repeat: -1, ease: "power1.out" },
      ),
    );
  }

  const stopAnalogies = startAnalogyAnimations(slideEl);

  return () => {
    tweens.forEach((t) => t.kill());
    stopAnalogies();
  };
}
