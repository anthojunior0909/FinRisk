import gsap from "gsap";

function prefersReducedMotion(): boolean {
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

/**
 * Slide 05 — Analogy: Monte Carlo (Darts on a Target) vs Las Vegas (Trying Keys on a Lock).
 */
export function renderDartsVsKeysSvg(): string {
  const darts = [
    { x: 108, y: 74, hit: true },
    { x: 128, y: 88, hit: true },
    { x: 92, y: 104, hit: false },
    { x: 122, y: 66, hit: true },
    { x: 148, y: 102, hit: false },
    { x: 116, y: 82, hit: true },
    { x: 86, y: 68, hit: false },
    { x: 132, y: 76, hit: true },
  ];
  return `
    <svg viewBox="0 0 480 172" class="chart-svg anim-svg" role="img" aria-label="Analogía: Monte Carlo como lluvia de dardos en una diana frente a Las Vegas probando llaves en un candado">
      <!-- Left: Monte Carlo Dartboard -->
      <text x="118" y="18" text-anchor="middle" fill="#86efac" font-size="10.5" font-weight="600" font-family="Fira Code, monospace">Monte Carlo = Dardos en Diana</text>
      <circle cx="118" cy="84" r="46" fill="rgba(56,189,248,0.08)" stroke="#38bdf8" stroke-width="1.6" />
      <circle cx="118" cy="84" r="30" fill="rgba(34,197,94,0.12)" stroke="#22c55e" stroke-width="1.5" />
      <circle cx="118" cy="84" r="14" fill="rgba(34,197,94,0.28)" stroke="#86efac" stroke-width="1.5" />
      ${darts
        .map(
          (d, i) =>
            `<circle class="an-dart" data-dart-i="${i}" cx="${d.x}" cy="${d.y}" r="4.2" fill="${d.hit ? "#22c55e" : "#f59e0b"}" stroke="#020617" stroke-width="1.2" />`,
        )
        .join("")}
      <text x="118" y="148" text-anchor="middle" fill="#cbd5e1" font-size="9.5" font-family="Fira Code, monospace">Más dardos → estimación más exacta</text>
      <text x="118" y="163" text-anchor="middle" fill="#94a3b8" font-size="9" font-family="Fira Code, monospace">(Tiempo fijo · respuesta aproximada)</text>

      <!-- Divider -->
      <line x1="240" y1="14" x2="240" y2="162" stroke="rgba(148,163,184,0.2)" />

      <!-- Right: Las Vegas Keys & Lock -->
      <text x="360" y="18" text-anchor="middle" fill="#fde68a" font-size="10.5" font-weight="600" font-family="Fira Code, monospace">Las Vegas = Probar Llaves</text>
      <!-- Lock body -->
      <path class="an-lock-shackle" d="M 380 68 V 52 A 16 16 0 0 1 412 52 V 68" fill="none" stroke="#94a3b8" stroke-width="4" stroke-linecap="round" />
      <rect class="an-lock-body" x="372" y="68" width="48" height="40" rx="7" fill="rgba(15,23,42,0.95)" stroke="#f59e0b" stroke-width="2" />
      <circle cx="396" cy="85" r="4.5" fill="#f59e0b" />
      <rect x="394.2" y="88" width="3.6" height="9" rx="1.5" fill="#f59e0b" />

      <!-- 3 Keys trying -->
      <g class="an-key" data-key-i="0" transform="translate(274, 52)">
        <circle cx="10" cy="10" r="7" fill="none" stroke="#64748b" stroke-width="2.2" />
        <line x1="17" y1="10" x2="38" y2="10" stroke="#64748b" stroke-width="2.4" />
        <line x1="30" y1="10" x2="30" y2="15" stroke="#64748b" stroke-width="2" />
      </g>
      <g class="an-key" data-key-i="1" transform="translate(274, 78)">
        <circle cx="10" cy="10" r="7" fill="none" stroke="#64748b" stroke-width="2.2" />
        <line x1="17" y1="10" x2="38" y2="10" stroke="#64748b" stroke-width="2.4" />
        <line x1="34" y1="10" x2="34" y2="15" stroke="#64748b" stroke-width="2" />
      </g>
      <g class="an-key an-key-winner" data-key-i="2" transform="translate(274, 104)">
        <circle cx="10" cy="10" r="7" fill="none" stroke="#22c55e" stroke-width="2.4" />
        <line x1="17" y1="10" x2="40" y2="10" stroke="#22c55e" stroke-width="2.6" />
        <line x1="31" y1="10" x2="31" y2="16" stroke="#22c55e" stroke-width="2.2" />
        <line x1="36" y1="10" x2="36" y2="15" stroke="#22c55e" stroke-width="2.2" />
      </g>

      <text class="an-lock-status hf-readout-text" x="360" y="132" text-anchor="middle" fill="#fde68a" font-size="9.5" font-weight="600" font-family="Fira Code, monospace">Probando llave #1...</text>
      <text x="360" y="148" text-anchor="middle" fill="#cbd5e1" font-size="9.5" font-family="Fira Code, monospace">Cuando abre → 100% exacta</text>
      <text x="360" y="163" text-anchor="middle" fill="#94a3b8" font-size="9" font-family="Fira Code, monospace">(Solo varía cuántos intentos tomó)</text>
    </svg>
  `;
}

/**
 * Slide 06 — Analogy: Two Runners (Mon-Fri Office Runner vs 24/7 Runner).
 */
export function renderRunnersCalendarSvg(): string {
  return `
    <svg viewBox="0 0 480 176" class="chart-svg anim-svg" role="img" aria-label="Analogía: dos corredores, uno descansa fin de semana y el otro corre 24/7">
      <text x="240" y="18" text-anchor="middle" fill="#86efac" font-size="10.5" font-weight="600" font-family="Fira Code, monospace">Analogía: Oficina (Lun–Vie) vs. Corredor 24/7</text>

      <!-- Weekend sleep zone -->
      <rect x="176" y="30" width="144" height="96" rx="8" fill="rgba(239,68,68,0.08)" stroke="rgba(239,68,68,0.35)" stroke-dasharray="4 3" />
      <text x="248" y="45" text-anchor="middle" fill="#fca5a5" font-size="9" font-family="Fira Code, monospace">Fin de semana (Sáb–Dom)</text>

      <!-- Track 1: Stock / ETF -->
      <text x="14" y="72" fill="#7dd3fc" font-size="10" font-weight="600" font-family="Fira Code, monospace">Acción</text>
      <line x1="78" y1="68" x2="442" y2="68" stroke="rgba(56,189,248,0.3)" stroke-width="3" stroke-linecap="round" />
      <circle class="an-runner-etf" cx="92" cy="68" r="8" fill="#38bdf8" stroke="#020617" stroke-width="2" />
      <text x="248" y="72" text-anchor="middle" fill="#94a3b8" font-size="8.5" font-family="Fira Code, monospace">Descansa (bolsa cerrada)</text>

      <!-- Track 2: Crypto 24/7 -->
      <text x="14" y="114" fill="#fbbf24" font-size="10" font-weight="600" font-family="Fira Code, monospace">Cripto</text>
      <line x1="78" y1="110" x2="442" y2="110" stroke="rgba(245,158,11,0.3)" stroke-width="3" stroke-linecap="round" />
      <circle class="an-runner-btc" cx="92" cy="110" r="8" fill="#f59e0b" stroke="#020617" stroke-width="2" />

      <!-- Day markers -->
      <text x="92" y="142" text-anchor="middle" fill="#cbd5e1" font-size="9.5" font-family="Fira Code, monospace">Vie</text>
      <text x="360" y="142" text-anchor="middle" fill="#86efac" font-size="9.5" font-weight="600" font-family="Fira Code, monospace">Lun (Medición total)</text>
      <text x="430" y="142" text-anchor="middle" fill="#cbd5e1" font-size="9.5" font-family="Fira Code, monospace">Mar</text>

      <text x="240" y="164" text-anchor="middle" fill="#86efac" font-size="9.8" font-weight="600" font-family="Fira Code, monospace">El lunes medimos todo el avance desde el viernes (sin borrar sáb–dom)</text>
    </svg>
  `;
}

/**
 * Slide 07 — Analogy: Calm Sea (GBM Normal) vs Rogue Giant Wave / Tsunami (Student-t).
 */
export function renderWavesTsunamiSvg(): string {
  return `
    <svg viewBox="0 0 500 206" class="chart-svg anim-svg" role="img" aria-label="Analogía: mar con olas predecibles en GBM frente a ola gigante inesperada en t de Student">
      <text x="250" y="18" text-anchor="middle" fill="#7dd3fc" font-size="10.5" font-weight="600" font-family="Fira Code, monospace">Analogía: Mar Predecible (GBM) vs. Ola Gigante (t-Student)</text>

      <!-- Top lane: Calm regular waves (GBM) -->
      <text x="16" y="54" fill="#86efac" font-size="10" font-weight="600" font-family="Fira Code, monospace">GBM</text>
      <path class="draw-path" data-draw-delay="0.1" d="M 60 66 Q 95 54 130 66 T 200 66 T 270 66 T 340 66 T 410 66 T 480 66" fill="none" stroke="#22c55e" stroke-width="2.6" />
      <g class="an-boat-calm" transform="translate(220, 48)">
        <polygon points="-14,12 14,12 10,18 -10,18" fill="#86efac" />
        <polygon points="0,0 0,11 10,11" fill="#f8fafc" />
      </g>
      <text x="478" y="46" text-anchor="end" fill="#86efac" font-size="9.2" font-family="Fira Code, monospace">Olas suaves y simétricas</text>

      <!-- Bottom lane: Rogue Tsunami Wave (Student-t) -->
      <text x="16" y="148" fill="#fca5a5" font-size="10" font-weight="600" font-family="Fira Code, monospace">t-Stud.</text>
      <path class="draw-path" data-draw-delay="0.25" d="M 60 154 Q 100 144 140 154 T 215 154 C 245 154, 265 92, 292 92 C 318 92, 330 166, 366 154 T 480 154" fill="none" stroke="#ef4444" stroke-width="2.8" />
      <g class="an-boat-storm" transform="translate(292, 74)">
        <polygon points="-15,12 15,12 10,19 -10,19" fill="#f59e0b" />
        <polygon points="0,0 0,11 11,11" fill="#fef3c7" />
      </g>
      <text x="292" y="182" text-anchor="middle" fill="#fca5a5" font-size="9.8" font-weight="600" font-family="Fira Code, monospace">⚠ Ola gigante (cola pesada): rara, pero capaz de hundir la cartera</text>
    </svg>
  `;
}

/**
 * Slide 08 — Analogy: Weather Forecast (Sun -> Storm -> Clearing) for 3-State Markov.
 */
export function renderWeatherMarkovSvg(): string {
  return `
    <svg viewBox="0 0 500 226" class="chart-svg anim-svg" role="img" aria-label="Analogía del clima para Cadenas de Markov: Sol, Tormenta y Despeje">
      <rect x="122" y="4" width="256" height="22" rx="11" fill="rgba(15,23,42,0.94)" stroke="rgba(148,163,184,0.38)" />
      <text class="an-weather-readout hf-readout-text" x="250" y="18.5" text-anchor="middle" fill="#fde68a" font-size="9.5" font-weight="600" font-family="Fira Code, monospace">☀ Día soleado → alta prob. de seguir así</text>

      <!-- Arcs -->
      <path class="draw-path" data-draw-delay="0.1" d="M 150 90 Q 250 48 350 90" fill="none" stroke="rgba(239,68,68,0.75)" stroke-width="2.2" stroke-dasharray="5 3" />
      <path class="draw-path" data-draw-delay="0.2" d="M 372 134 Q 344 174 294 180" fill="none" stroke="rgba(56,189,248,0.8)" stroke-width="2.2" stroke-dasharray="5 3" />
      <path class="draw-path" data-draw-delay="0.3" d="M 206 180 Q 154 174 128 134" fill="none" stroke="rgba(34,197,94,0.8)" stroke-width="2.2" stroke-dasharray="5 3" />

      <!-- Node 0: Sun (Normal) -->
      <g class="an-w-node" data-w-idx="0">
        <circle cx="110" cy="100" r="38" fill="rgba(34,197,94,0.14)" stroke="#22c55e" stroke-width="2" />
        <text x="110" y="96" text-anchor="middle" font-size="22">☀️</text>
        <text x="110" y="120" text-anchor="middle" fill="#86efac" font-size="9.5" font-weight="600" font-family="Fira Code, monospace">Sol (Normal)</text>
      </g>

      <!-- Node 1: Storm (Crisis) -->
      <g class="an-w-node" data-w-idx="1">
        <circle cx="390" cy="100" r="38" fill="rgba(239,68,68,0.16)" stroke="#ef4444" stroke-width="2" />
        <text x="390" y="96" text-anchor="middle" font-size="22">⛈️</text>
        <text x="390" y="120" text-anchor="middle" fill="#fca5a5" font-size="9.5" font-weight="600" font-family="Fira Code, monospace">Tormenta (Crisis)</text>
      </g>

      <!-- Node 2: Clearing (Recovery) -->
      <g class="an-w-node" data-w-idx="2">
        <circle cx="250" cy="180" r="38" fill="rgba(56,189,248,0.16)" stroke="#38bdf8" stroke-width="2" />
        <text x="250" y="176" text-anchor="middle" font-size="22">🌤️</text>
        <text x="250" y="200" text-anchor="middle" fill="#7dd3fc" font-size="9.5" font-weight="600" font-family="Fira Code, monospace">Despeje (Recup.)</text>
      </g>

      <circle class="an-w-token" cx="110" cy="62" r="5.5" fill="#f8fafc" stroke="#22c55e" stroke-width="2.4" />
    </svg>
  `;
}

/**
 * Slide 09 — Analogy: Earthquake & Aftershocks Seismograph for CCC-GARCH(1,1).
 */
export function renderEarthquakeGarchSvg(): string {
  return `
    <svg viewBox="0 0 470 168" class="chart-svg anim-svg" role="img" aria-label="Analogía del sismógrafo: terremoto inicial y réplicas decrecientes en GARCH">
      <rect x="115" y="4" width="240" height="20" rx="10" fill="rgba(15,23,42,0.92)" stroke="rgba(167,139,250,0.45)" />
      <text class="an-quake-readout hf-readout-text" x="235" y="17.5" text-anchor="middle" fill="#e2e8f0" font-size="9.2" font-weight="600" font-family="Fira Code, monospace">Sismógrafo: suelo en calma...</text>

      <line x1="24" y1="92" x2="448" y2="92" stroke="rgba(148,163,184,0.22)" stroke-dasharray="4 3" />
      <path class="draw-path" data-draw-delay="0.1"
        d="M 26 92 L 62 90 L 96 94 L 128 91 L 146 36 L 160 134 L 176 48 L 192 122 L 210 64 L 228 110 L 248 76 L 268 104 L 292 84 L 316 98 L 344 89 L 380 93 L 444 92"
        fill="none" stroke="#a78bfa" stroke-width="2.5" />
      <circle class="an-quake-pen" cx="26" cy="92" r="5" fill="#f59e0b" stroke="#020617" stroke-width="1.5" />

      <text x="152" y="148" text-anchor="middle" fill="#fca5a5" font-size="9.2" font-weight="600" font-family="Fira Code, monospace">Sismo fuerte</text>
      <text x="242" y="148" text-anchor="middle" fill="#fde68a" font-size="9.2" font-family="Fira Code, monospace">Réplicas (β·σ²)</text>
      <text x="392" y="148" text-anchor="middle" fill="#86efac" font-size="9.2" font-family="Fira Code, monospace">Vuelve a calma</text>
    </svg>
  `;
}

/**
 * Slide 11 — Analogy: Flood Dam Wall (VaR) vs Overflow Tank Average (CVaR).
 */
export function renderDamVarCvarSvg(): string {
  return `
    <svg viewBox="0 0 480 205" class="chart-svg anim-svg" role="img" aria-label="Analogía del dique de contención: el muro es el VaR y el agua que rebalsa es el CVaR">
      <text x="240" y="18" text-anchor="middle" fill="#fbbf24" font-size="10.5" font-weight="600" font-family="Fira Code, monospace">Analogía: El Muro (VaR 95%) vs. La Inundación (CVaR)</text>

      <!-- Reservoir water (left of dam) -->
      <rect x="34" y="42" width="196" height="122" rx="6" fill="rgba(15,23,42,0.75)" stroke="rgba(148,163,184,0.28)" />
      <rect class="an-dam-water" x="36" y="72" width="192" height="90" rx="4" fill="rgba(56,189,248,0.32)" />
      <text x="132" y="124" text-anchor="middle" fill="#bae6fd" font-size="10" font-weight="600" font-family="Fira Code, monospace">95% de días normales</text>
      <text x="132" y="140" text-anchor="middle" fill="#7dd3fc" font-size="9" font-family="Fira Code, monospace">(contenidos por el muro)</text>

      <!-- Dam Wall = VaR -->
      <rect x="230" y="64" width="20" height="100" rx="3" fill="#f59e0b" />
      <text x="240" y="55" text-anchor="middle" fill="#fde68a" font-size="9.8" font-weight="700" font-family="Fira Code, monospace">Muro = VaR</text>

      <!-- Overflow arc -->
      <path class="an-overflow-arc" d="M 228 66 Q 260 52 282 96" fill="none" stroke="#ef4444" stroke-width="3.5" stroke-linecap="round" />

      <!-- Overflow tank = CVaR -->
      <rect x="272" y="84" width="174" height="80" rx="6" fill="rgba(15,23,42,0.75)" stroke="rgba(239,68,68,0.45)" />
      <rect class="an-cvar-fill" x="274" y="108" width="170" height="54" rx="4" fill="rgba(239,68,68,0.42)" />
      <text x="359" y="132" text-anchor="middle" fill="#fecaca" font-size="10" font-weight="700" font-family="Fira Code, monospace">Exceso promedio = CVaR</text>
      <text x="359" y="148" text-anchor="middle" fill="#fca5a5" font-size="8.8" font-family="Fira Code, monospace">(cuánto entra en el peor 5%)</text>

      <text x="240" y="188" text-anchor="middle" fill="#cbd5e1" font-size="9.5" font-family="Fira Code, monospace">VaR dice dónde empieza el desborde · CVaR mide cuán grave es la inundación</text>
    </svg>
  `;
}

/**
 * Slide 14 — Analogy: Maze with Blocked Dead-Ends (Backtracking) vs Park Explorer (Las Vegas).
 */
export function renderMazeVsParkSvg(): string {
  return `
    <svg viewBox="0 0 520 198" class="chart-svg anim-svg" role="img" aria-label="Analogía: laberinto cerrando pasillos sin salida en Backtracking frente a explorador saltando en un parque en Las Vegas">
      <!-- Left: Maze with pruned corridors -->
      <text x="128" y="18" text-anchor="middle" fill="#7dd3fc" font-size="10.2" font-weight="600" font-family="Fira Code, monospace">Backtracking = Laberinto con Poda</text>
      <rect x="24" y="30" width="208" height="128" rx="10" fill="rgba(15,23,42,0.75)" stroke="rgba(56,189,248,0.35)" />
      <path d="M 46 140 V 94 H 116 V 52 H 204" fill="none" stroke="#22c55e" stroke-width="3" stroke-linecap="round" />
      <path d="M 116 94 H 196 V 132" fill="none" stroke="rgba(239,68,68,0.5)" stroke-width="2.2" stroke-dasharray="4 3" />
      <path d="M 46 94 V 52 H 84" fill="none" stroke="rgba(239,68,68,0.5)" stroke-width="2.2" stroke-dasharray="4 3" />
      <text class="an-maze-x" x="196" y="136" text-anchor="middle" fill="#ef4444" font-size="14" font-weight="700">✕</text>
      <text class="an-maze-x" x="86" y="56" text-anchor="middle" fill="#ef4444" font-size="14" font-weight="700">✕</text>
      <circle class="an-maze-dot" cx="46" cy="140" r="6" fill="#22c55e" />
      <text x="204" y="45" text-anchor="middle" font-size="14">🏆</text>
      <text x="128" y="178" text-anchor="middle" fill="#cbd5e1" font-size="9.2" font-family="Fira Code, monospace">Cierra pasillos malos sin caminarlos</text>

      <!-- Divider -->
      <line x1="258" y1="16" x2="258" y2="184" stroke="rgba(148,163,184,0.2)" />

      <!-- Right: Park Explorer -->
      <text x="390" y="18" text-anchor="middle" fill="#86efac" font-size="10.2" font-weight="600" font-family="Fira Code, monospace">Las Vegas = Explorador en Parque</text>
      <polygon points="390,34 494,154 286,154" fill="rgba(34,197,94,0.08)" stroke="#22c55e" stroke-width="1.8" stroke-dasharray="6 3" />
      <path class="draw-path" data-draw-delay="0.2" d="M 340 134 L 428 114 L 368 84 L 402 96" fill="none" stroke="#f59e0b" stroke-width="2.2" />
      <circle class="an-park-walker" cx="340" cy="134" r="6" fill="#fbbf24" stroke="#020617" stroke-width="1.8" />
      <text x="404" y="88" text-anchor="middle" font-size="13">⭐</text>
      <text x="390" y="178" text-anchor="middle" fill="#cbd5e1" font-size="9.2" font-family="Fira Code, monospace">Salta al azar dentro del cerco hasta lograr meta</text>
    </svg>
  `;
}

/**
 * Slide 16 — Analogy: 4 Supermarket Checkouts vs 1 Single Exit Door (Amdahl's Law).
 */
export function renderCheckoutAmdahlSvg(): string {
  return `
    <svg viewBox="0 0 470 150" class="chart-svg anim-svg" role="img" aria-label="Analogía de la Ley de Amdahl: 4 cajas rápidas en paralelo pero una sola puerta de salida">
      <text x="235" y="16" text-anchor="middle" fill="#7dd3fc" font-size="10.2" font-weight="600" font-family="Fira Code, monospace">Analogía: 4 Cajas Rápidas vs. 1 Sola Puerta de Salida</text>

      <!-- 4 parallel checkout lanes -->
      ${[0, 1, 2, 3]
        .map(
          (i) => `
          <rect x="26" y="${28 + i * 24}" width="246" height="16" rx="4" fill="rgba(56,189,248,0.12)" stroke="rgba(56,189,248,0.35)" />
          <text x="36" y="${39.5 + i * 24}" fill="#7dd3fc" font-size="8.5" font-family="Fira Code, monospace">Caja ${i + 1}</text>
          <circle class="an-cart" data-cart-i="${i}" cx="82" cy="${36 + i * 24}" r="5.5" fill="#22c55e" />
        `,
        )
        .join("")}

      <!-- Funnel into single exit door -->
      <path d="M 274 36 L 328 74 M 274 60 L 328 74 M 274 84 L 328 74 M 274 108 L 328 74" stroke="rgba(245,158,11,0.45)" stroke-width="1.6" />

      <!-- Single exit bottleneck -->
      <rect x="330" y="42" width="116" height="64" rx="8" fill="rgba(239,68,68,0.16)" stroke="#ef4444" stroke-width="2" />
      <text x="388" y="68" text-anchor="middle" fill="#fecaca" font-size="10" font-weight="700" font-family="Fira Code, monospace">1 Puerta</text>
      <text x="388" y="84" text-anchor="middle" fill="#fca5a5" font-size="9" font-family="Fira Code, monospace">Cuello (1 − f)</text>
      <circle class="an-exit-dot" cx="344" cy="96" r="4.5" fill="#f59e0b" />

      <text x="235" y="138" text-anchor="middle" fill="#cbd5e1" font-size="9.5" font-family="Fira Code, monospace">Aunque abras 100 cajas, la puerta única limita la velocidad máxima (Amdahl)</text>
    </svg>
  `;
}

/**
 * Starts GSAP animations for whichever analogy SVGs are present inside containerEl.
 */
export function startAnalogyAnimations(containerEl: HTMLElement): () => void {
  if (prefersReducedMotion()) return () => {};

  const tweens: (gsap.core.Tween | gsap.core.Timeline)[] = [];

  // 1. Darts vs Keys (Slide 05)
  const darts = containerEl.querySelectorAll<SVGCircleElement>(".an-dart");
  if (darts.length) {
    tweens.push(
      gsap.fromTo(
        darts,
        { scale: 0, opacity: 0, transformOrigin: "center center" },
        {
          scale: 1,
          opacity: 1,
          duration: 0.25,
          stagger: 0.14,
          repeat: -1,
          repeatDelay: 1.4,
          ease: "back.out(2)",
        },
      ),
    );
  }
  const keys = containerEl.querySelectorAll<SVGGElement>(".an-key");
  if (keys.length === 3) {
    const status = containerEl.querySelector<SVGTextElement>(".an-lock-status");
    const shackle = containerEl.querySelector<SVGPathElement>(".an-lock-shackle");
    const lockBody = containerEl.querySelector<SVGRectElement>(".an-lock-body");
    const tl = gsap.timeline({ repeat: -1, repeatDelay: 0.8 });
    tl.call(() => {
      if (status) {
        status.textContent = "Llave #1 → No abre ✕";
        status.setAttribute("fill", "#fca5a5");
      }
      if (shackle) gsap.set(shackle, { y: 0, stroke: "#94a3b8" });
      if (lockBody) gsap.set(lockBody, { stroke: "#f59e0b" });
    })
      .to(keys[0], { x: 54, duration: 0.4, ease: "power2.out" })
      .to(keys[0], { x: 0, duration: 0.3, delay: 0.2 })
      .call(() => {
        if (status) {
          status.textContent = "Llave #2 → No abre ✕";
          status.setAttribute("fill", "#fca5a5");
        }
      })
      .to(keys[1], { x: 54, duration: 0.4, ease: "power2.out" })
      .to(keys[1], { x: 0, duration: 0.3, delay: 0.2 })
      .call(() => {
        if (status) {
          status.textContent = "Llave #3 → ¡ABRIÓ! ✓";
          status.setAttribute("fill", "#86efac");
        }
      })
      .to(keys[2], { x: 56, duration: 0.45, ease: "power2.out" })
      .to(shackle, { y: -8, stroke: "#22c55e", duration: 0.3, ease: "back.out(2)" }, "<+0.2")
      .to(lockBody, { stroke: "#22c55e", duration: 0.25 }, "<")
      .to(keys[2], { x: 0, duration: 0.4, delay: 0.9 });
    tweens.push(tl);
  }

  // 2. Two Runners Calendar (Slide 06)
  const rEtf = containerEl.querySelector<SVGCircleElement>(".an-runner-etf");
  const rBtc = containerEl.querySelector<SVGCircleElement>(".an-runner-btc");
  if (rEtf && rBtc) {
    const tl = gsap.timeline({ repeat: -1, repeatDelay: 0.6 });
    tl.fromTo(rEtf, { attr: { cx: 92 } }, { attr: { cx: 168 }, duration: 0.6, ease: "none" }, 0)
      .to(rEtf, { attr: { cx: 360 }, duration: 0.45, delay: 1.0, ease: "power2.inOut" })
      .to(rEtf, { attr: { cx: 430 }, duration: 0.5, ease: "none" });
    tl.fromTo(rBtc, { attr: { cx: 92 } }, { attr: { cx: 430 }, duration: 2.55, ease: "none" }, 0);
    tweens.push(tl);
  }

  // 3. Calm Boat vs Tsunami Boat (Slide 07)
  const boatCalm = containerEl.querySelector<SVGGElement>(".an-boat-calm");
  const boatStorm = containerEl.querySelector<SVGGElement>(".an-boat-storm");
  if (boatCalm) {
    tweens.push(
      gsap.to(boatCalm, {
        y: -5,
        rotation: 4,
        transformOrigin: "center center",
        duration: 1.2,
        repeat: -1,
        yoyo: true,
        ease: "sine.inOut",
      }),
    );
  }
  if (boatStorm) {
    tweens.push(
      gsap.to(boatStorm, {
        y: -14,
        rotation: -18,
        transformOrigin: "center center",
        duration: 0.9,
        repeat: -1,
        yoyo: true,
        ease: "power2.inOut",
      }),
    );
  }

  // 4. Weather Forecast Markov (Slide 08)
  const wToken = containerEl.querySelector<SVGCircleElement>(".an-w-token");
  if (wToken) {
    const readout = containerEl.querySelector<SVGTextElement>(".an-weather-readout");
    const nodes = containerEl.querySelectorAll<SVGGElement>(".an-w-node");
    const setW = (idx: number, txt: string, col: string) => {
      if (readout) {
        readout.textContent = txt;
        readout.setAttribute("fill", col);
      }
      nodes.forEach((n) => {
        gsap.to(n, { opacity: Number(n.dataset.wIdx) === idx ? 1 : 0.72, duration: 0.25 });
      });
    };
    setW(0, "☀️ Sol (Normal): clima estable y calmo", "#86efac");
    const tl = gsap.timeline({ repeat: -1, repeatDelay: 0.65 });
    tl.to(wToken, {
      attr: { cx: 390, cy: 62, stroke: "#ef4444" },
      duration: 1.0,
      delay: 0.7,
      ease: "power2.inOut",
      onComplete: () => setW(1, "⛈️ Tormenta (Crisis): lluvias fuertes persistentes", "#fca5a5"),
    })
      .to(wToken, {
        attr: { cx: 250, cy: 142, stroke: "#38bdf8" },
        duration: 1.0,
        delay: 0.85,
        ease: "power2.inOut",
        onComplete: () => setW(2, "🌤️ Despeje (Recup.): escampa y vuelve la calma", "#7dd3fc"),
      })
      .to(wToken, {
        attr: { cx: 110, cy: 62, stroke: "#22c55e" },
        duration: 1.0,
        delay: 0.85,
        ease: "power2.inOut",
        onComplete: () => setW(0, "☀️ Sol (Normal): clima estable y calmo", "#86efac"),
      });
    tweens.push(tl);
  }

  // 5. Earthquake Seismograph GARCH (Slide 09)
  const qPen = containerEl.querySelector<SVGCircleElement>(".an-quake-pen");
  if (qPen) {
    const readout = containerEl.querySelector<SVGTextElement>(".an-quake-readout");
    const pts = [
      { x: 26, y: 92, t: "Sismógrafo: suelo en calma", c: "#cbd5e1" },
      { x: 96, y: 94, t: "Suelo en calma...", c: "#cbd5e1" },
      { x: 146, y: 36, t: "⚡ ¡TERREMOTO! (Choque fuerte)", c: "#fca5a5" },
      { x: 160, y: 134, t: "⚡ Sacudida máxima", c: "#fca5a5" },
      { x: 192, y: 122, t: "Réplica #1 (volatilidad alta)", c: "#fde68a" },
      { x: 228, y: 110, t: "Réplica #2 (bajando lento)", c: "#fde68a" },
      { x: 268, y: 104, t: "Réplica #3 (se disipa)", c: "#e2e8f0" },
      { x: 344, y: 89, t: "Suelo estable nuevamente ✓", c: "#86efac" },
      { x: 444, y: 92, t: "Calma normal recuperada", c: "#86efac" },
    ];
    const d = { p: 0 };
    let last = -1;
    tweens.push(
      gsap.to(d, {
        p: 1,
        duration: 4.5,
        repeat: -1,
        repeatDelay: 0.5,
        ease: "none",
        onUpdate: () => {
          const f = d.p * (pts.length - 1);
          const i = Math.min(pts.length - 2, Math.floor(f));
          const u = f - i;
          qPen.setAttribute("cx", (pts[i].x + (pts[i + 1].x - pts[i].x) * u).toFixed(1));
          qPen.setAttribute("cy", (pts[i].y + (pts[i + 1].y - pts[i].y) * u).toFixed(1));
          const idx = Math.round(f);
          if (idx !== last && readout) {
            readout.textContent = pts[idx].t;
            readout.setAttribute("fill", pts[idx].c);
            last = idx;
          }
        },
      }),
    );
  }

  // 6. Dam Wall VaR vs Overflow CVaR (Slide 11)
  const damWater = containerEl.querySelector<SVGRectElement>(".an-dam-water");
  const cvarFill = containerEl.querySelector<SVGRectElement>(".an-cvar-fill");
  const overArc = containerEl.querySelector<SVGPathElement>(".an-overflow-arc");
  if (damWater && cvarFill && overArc) {
    const tl = gsap.timeline({ repeat: -1, repeatDelay: 0.9 });
    tl.fromTo(damWater, { scaleY: 0.45, transformOrigin: "bottom center" }, { scaleY: 1, duration: 1.0, ease: "power2.out" }, 0)
      .fromTo(overArc, { opacity: 0 }, { opacity: 1, duration: 0.35 }, 0.75)
      .fromTo(cvarFill, { scaleY: 0.08, transformOrigin: "bottom center" }, { scaleY: 1, duration: 0.9, ease: "power2.out" }, 0.85);
    tweens.push(tl);
  }

  // 7. Maze vs Park Explorer (Slide 14)
  const mazeDot = containerEl.querySelector<SVGCircleElement>(".an-maze-dot");
  if (mazeDot) {
    const tl = gsap.timeline({ repeat: -1, repeatDelay: 0.6 });
    tl.to(mazeDot, { attr: { cx: 46, cy: 94 }, duration: 0.55, ease: "power2.out" })
      .to(mazeDot, { attr: { cx: 116, cy: 94 }, duration: 0.55, ease: "power2.out" })
      .to(mazeDot, { attr: { cx: 116, cy: 52 }, duration: 0.5, ease: "power2.out" })
      .to(mazeDot, { attr: { cx: 204, cy: 52 }, duration: 0.65, ease: "power2.out" });
    tweens.push(tl);
  }
  const parkWalker = containerEl.querySelector<SVGCircleElement>(".an-park-walker");
  if (parkWalker) {
    const tl = gsap.timeline({ repeat: -1, repeatDelay: 0.5 });
    tl.to(parkWalker, { attr: { cx: 428, cy: 114 }, duration: 0.65, ease: "power2.out" })
      .to(parkWalker, { attr: { cx: 368, cy: 84 }, duration: 0.65, ease: "power2.out" })
      .to(parkWalker, { attr: { cx: 402, cy: 96 }, duration: 0.65, ease: "power2.out" })
      .to(parkWalker, { attr: { cx: 340, cy: 134 }, duration: 0.75, delay: 0.4, ease: "power2.inOut" });
    tweens.push(tl);
  }

  // 8. Supermarket Checkout Amdahl (Slide 16)
  const carts = containerEl.querySelectorAll<SVGCircleElement>(".an-cart");
  const exitDot = containerEl.querySelector<SVGCircleElement>(".an-exit-dot");
  if (carts.length) {
    tweens.push(
      gsap.fromTo(
        carts,
        { attr: { cx: 82 } },
        {
          attr: { cx: 260 },
          duration: 1.0,
          stagger: 0.1,
          repeat: -1,
          repeatDelay: 1.1,
          ease: "power2.out",
        },
      ),
    );
  }
  if (exitDot) {
    tweens.push(
      gsap.fromTo(
        exitDot,
        { attr: { cx: 344 } },
        { attr: { cx: 432 }, duration: 1.9, repeat: -1, ease: "none" },
      ),
    );
  }

  return () => {
    tweens.forEach((t) => t.kill());
  };
}
