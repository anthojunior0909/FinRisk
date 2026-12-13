export type StochasticModelId = "gbm" | "student_t" | "markov" | "garch";

export type CrisisId =
  | "gfc_2008"
  | "covid_2020"
  | "inflation_2022"
  | "dotcom_2000"
  | "crypto_crash";

export interface AmdahlResult {
  workers: number;
  parallelFraction: number;
  serialFraction: number;
  speedup: number;
  efficiencyPct: number;
  theoreticalMax: number;
}

export interface CombinatorialResult {
  assets: number;
  stepSize: number;
  gridResolution: number;
  totalCombinations: number;
  prunedEvaluations: number;
  pruningRatePct: number;
  lasVegasTypicalIter: number;
}

export interface FrictionInput {
  capital: number;
  commissionBps: number;
  taxRate: number;
  horizonDays: number;
  rebalanceEveryDays: number;
  annualGrossReturn: number;
}

export interface FrictionResult {
  grossTerminal: number;
  netTerminal: number;
  totalCommissions: number;
  taxPaid: number;
  dragPct: number;
  rebalanceCount: number;
}

export interface KupiecResult {
  violations: number;
  expectedViolations: number;
  observedRate: number;
  expectedRate: number;
  lrPof: number;
  pValue: number;
  baselZone: "Verde" | "Amarilla" | "Roja";
}

export interface FanCheckpoint {
  month: number;
  p5: number;
  p25: number;
  p50: number;
  p75: number;
  p95: number;
}

export interface StochasticModelSummary {
  id: StochasticModelId;
  name: string;
  shortName: string;
  tagline: string;
  equationHtml: string;
  heavyTails: string;
  dynamicVol: string;
  regimeShift: string;
  complexity: string;
  var95: number;
  cvar95: number;
  var99: number;
  cvar99: number;
  annualVol: number;
  sharpe: number;
  accentHex: string;
  checkpoints: FanCheckpoint[];
}

export interface CrisisScenario {
  id: CrisisId;
  name: string;
  year: string;
  initialDrawdownPct: number;
  annualReturnShockPct: number;
  volMultiplier: number;
  contagionLambda: number;
  stressedVar95Pct: number;
  stressedCvar95Pct: number;
  baseVar95Pct: number;
  baseCvar95Pct: number;
  itoDriftPenaltyPct: number;
  narrative: string;
}

/**
 * Complementary error function approximation (Abramowitz & Stegun 7.1.26)
 * Maximum error < 1.5e-7; used for exact chi-square (df=1) survival p-value.
 */
export function erfcApprox(x: number): number {
  const z = Math.abs(x);
  const t = 1 / (1 + 0.5 * z);
  const ans =
    t *
    Math.exp(
      -z * z -
        1.26551223 +
        t *
          (1.00002368 +
            t *
              (0.37409196 +
                t *
                  (0.09678418 +
                    t *
                      (-0.18628806 +
                        t *
                          (0.27886807 +
                            t *
                              (-1.13520398 +
                                t *
                                  (1.48851587 +
                                    t * (-0.82215223 + t * 0.17087277)))))))),
    );
  return x >= 0 ? ans : 2 - ans;
}

/**
 * Ley de Amdahl — Ecuaciones (23) y (24) de FinRisk.
 */
export function computeAmdahlMetrics(
  parallelFraction: number,
  workers: number,
): AmdahlResult {
  const f = Math.min(1, Math.max(0, parallelFraction));
  const p = Math.max(1, Math.floor(workers));
  const serialFraction = 1 - f;
  const speedup = 1 / (serialFraction + f / p);
  const efficiencyPct = (speedup / p) * 100;
  const theoreticalMax = serialFraction <= 1e-9 ? p : 1 / serialFraction;

  return {
    workers: p,
    parallelFraction: f,
    serialFraction,
    speedup,
    efficiencyPct,
    theoreticalMax,
  };
}

/**
 * Espacio combinatorio discreto C(G + N - 1, N - 1) para Markowitz en malla delta.
 */
export function computeCombinatorialSpace(
  assets: number,
  stepSize: number,
): CombinatorialResult {
  const n = Math.max(2, Math.floor(assets));
  const delta = Math.max(0.01, Math.min(0.25, stepSize));
  const g = Math.round(1 / delta);

  const top = g + n - 1;
  const k = n - 1;
  let comb = 1;
  for (let i = 1; i <= k; i++) {
    comb = (comb * (top - k + i)) / i;
  }
  const totalCombinations = Math.round(comb);

  // Poda espectral Branch-and-Bound reportada en FinRisk: 40% - 85%
  const pruningRatePct = Math.min(84, Math.max(42, 48 + n * 5.2));
  const prunedEvaluations = Math.max(
    1,
    Math.round(totalCombinations * (1 - pruningRatePct / 100)),
  );
  const lasVegasTypicalIter = Math.round(680 + n * 240);

  return {
    assets: n,
    stepSize: delta,
    gridResolution: g,
    totalCombinations,
    prunedEvaluations,
    pruningRatePct,
    lasVegasTypicalIter,
  };
}

/**
 * Modelo de Fricciones Reales — Ecuaciones (14) y (15) de FinRisk.
 */
export function computeFrictionDrag(input: FrictionInput): FrictionResult {
  const v0 = Math.max(100, input.capital);
  const c = Math.max(0, input.commissionBps) / 10_000;
  const tau = Math.min(0.5, Math.max(0, input.taxRate));
  const years = Math.max(1 / 252, input.horizonDays / 252);

  const grossTerminal = v0 * Math.pow(1 + input.annualGrossReturn, years);

  const initialCommission = v0 * c;
  let value = v0 - initialCommission;
  let totalCommissions = initialCommission;

  const rebalanceCount =
    input.rebalanceEveryDays > 0
      ? Math.floor(input.horizonDays / input.rebalanceEveryDays)
      : 0;

  if (rebalanceCount === 0) {
    value *= Math.pow(1 + input.annualGrossReturn, years);
  } else {
    const stepYears = years / rebalanceCount;
    const stepGrowth = Math.pow(1 + input.annualGrossReturn, stepYears);
    // Volumen bilateral promedio operado sum|w_{i,t} - w_i*| crece suavemente con el intervalo
    const avgBilateralTurnover = Math.min(
      0.32,
      0.06 + 0.14 * Math.sqrt(input.rebalanceEveryDays / 63),
    );

    for (let i = 0; i < rebalanceCount; i++) {
      value *= stepGrowth;
      const rebCost = c * value * avgBilateralTurnover;
      totalCommissions += rebCost;
      value -= rebCost;
    }
  }

  const capitalGain = Math.max(0, value - v0);
  const taxPaid = tau * capitalGain;
  const netTerminal = value - taxPaid;
  const dragPct =
    grossTerminal > 0
      ? ((grossTerminal - netTerminal) / grossTerminal) * 100
      : 0;

  return {
    grossTerminal,
    netTerminal,
    totalCommissions,
    taxPaid,
    dragPct,
    rebalanceCount,
  };
}

/**
 * Prueba de Proporción de Fallos (POF) de Kupiec + Semáforo de Basilea — Ecuación (19) y Tabla 3.
 */
export function computeKupiecLR(
  violations: number,
  totalDays: number,
  alpha: number,
): KupiecResult {
  const T = Math.max(1, Math.floor(totalDays));
  const x = Math.min(T, Math.max(0, Math.floor(violations)));
  const p = Math.min(0.5, Math.max(0.001, 1 - alpha));
  const pHat = x / T;
  const expectedViolations = T * p;

  let lrPof = 0;
  if (x === 0) {
    lrPof = -2 * (T * Math.log(1 - p));
  } else if (x === T) {
    lrPof = -2 * (T * Math.log(p));
  } else {
    const logNum = (T - x) * Math.log(1 - p) + x * Math.log(p);
    const logDen = (T - x) * Math.log(1 - pHat) + x * Math.log(pHat);
    lrPof = Math.max(0, -2 * (logNum - logDen));
  }

  const pValue = Math.min(1, Math.max(0, erfcApprox(Math.sqrt(lrPof / 2))));

  let baselZone: "Verde" | "Amarilla" | "Roja";
  if (x <= 1.35 * expectedViolations && pValue > 0.05) {
    baselZone = "Verde";
  } else if (x <= 2.0 * expectedViolations) {
    baselZone = "Amarilla";
  } else {
    baselZone = "Roja";
  }

  return {
    violations: x,
    expectedViolations,
    observedRate: pHat,
    expectedRate: p,
    lrPof,
    pValue,
    baselZone,
  };
}

function buildFanCheckpoints(
  annualDrift: number,
  annualVol: number,
  tailStretch: number,
  crisisDipMonth?: number,
): FanCheckpoint[] {
  const checkpoints: FanCheckpoint[] = [];
  for (let month = 0; month <= 12; month++) {
    const t = month / 12;
    const sqrtT = Math.sqrt(t);
    const dip =
      crisisDipMonth && month >= crisisDipMonth
        ? -0.045 * Math.exp(-0.45 * (month - crisisDipMonth))
        : 0;

    const base = 100 * Math.exp((annualDrift - 0.5 * annualVol * annualVol) * t + dip);
    const spread = annualVol * sqrtT;

    const p50 = Number(base.toFixed(1));
    const p75 = Number((base * Math.exp(0.674 * spread)).toFixed(1));
    const p95 = Number((base * Math.exp(1.645 * spread)).toFixed(1));
    const p25 = Number((base * Math.exp(-0.674 * spread * (0.95 + 0.08 * tailStretch))).toFixed(1));
    const p5 = Number((base * Math.exp(-1.645 * spread * tailStretch)).toFixed(1));

    checkpoints.push({ month, p5, p25, p50, p75, p95 });
  }
  return checkpoints;
}

export const STOCHASTIC_MODELS: Record<StochasticModelId, StochasticModelSummary> = {
  gbm: {
    id: "gbm",
    name: "Movimiento Browniano Geométrico (GBM)",
    shortName: "GBM",
    tagline: "Base log-normal multivariada con descomposición de Cholesky Σ = LLᵀ sin doble corrección de Itô.",
    equationHtml: "r<sub>t</sub> = μ<sub>log</sub> + L · z<sub>t</sub>, &nbsp; z<sub>t</sub> ~ N(0, I<sub>N</sub>)",
    heavyTails: "No (Normal)",
    dynamicVol: "No (Constante)",
    regimeShift: "No",
    complexity: "O(M · H · N²)",
    var95: 16.4,
    cvar95: 20.8,
    var99: 23.1,
    cvar99: 26.7,
    annualVol: 18.5,
    sharpe: 0.94,
    accentHex: "#22c55e",
    checkpoints: buildFanCheckpoints(0.145, 0.185, 1.0),
  },
  student_t: {
    id: "student_t",
    name: "Distribución t de Student Multivariada",
    shortName: "t-Student",
    tagline: "Mezcla escala-normal que preserva Σ exacta e incorpora colas pesadas estimando ν̂ = 4 + 6/κₑₓ.",
    equationHtml: "r<sub>t</sub> = μ<sub>log</sub> + √((ν − 2) / χ²<sub>ν</sub>) · L · z<sub>t</sub>",
    heavyTails: "Sí (ν ∈ [3.5, 30])",
    dynamicVol: "No (Constante)",
    regimeShift: "No",
    complexity: "O(M · H · N²) + χ²",
    var95: 18.9,
    cvar95: 26.4,
    var99: 30.8,
    cvar99: 38.2,
    annualVol: 18.7,
    sharpe: 0.89,
    accentHex: "#38bdf8",
    checkpoints: buildFanCheckpoints(0.142, 0.188, 1.24),
  },
  markov: {
    id: "markov",
    name: "Cadena de Markov (3 Regímenes)",
    shortName: "Markov",
    tagline: "Alternancia latente entre Normal, Crisis y Recuperación con suavizado de Laplace (α_L = 0.5).",
    equationHtml: "P̂<sub>ij</sub> = (n<sub>ij</sub> + α<sub>L</sub>) / (∑<sub>k</sub> n<sub>ik</sub> + 3α<sub>L</sub>)",
    heavyTails: "Parcial (Mezcla)",
    dynamicVol: "Por régimen (L⁽ˢ⁾)",
    regimeShift: "Sí (3 Estados)",
    complexity: "O(M · H · N²) · 3 L⁽ˢ⁾",
    var95: 21.2,
    cvar95: 28.9,
    var99: 33.4,
    cvar99: 40.6,
    annualVol: 21.4,
    sharpe: 0.78,
    accentHex: "#f59e0b",
    checkpoints: buildFanCheckpoints(0.132, 0.214, 1.28, 5),
  },
  garch: {
    id: "garch",
    name: "Volatilidad Dinámica CCC-GARCH(1,1)",
    shortName: "CCC-GARCH",
    tagline: "Agrupamiento de volatilidad autorregresivo con variance targeting y cero sesgo look-ahead.",
    equationHtml: "σ²<sub>i,t</sub> = ω<sub>i</sub> + α<sub>i</sub>ε²<sub>i,t−1</sub> + β<sub>i</sub>σ²<sub>i,t−1</sub>, &nbsp; Σ<sub>t</sub> = D<sub>t</sub> R D<sub>t</sub>",
    heavyTails: "Sí (Incondicional)",
    dynamicVol: "Sí (Autorregresiva)",
    regimeShift: "No",
    complexity: "MLE + O(M · H · N²)",
    var95: 20.5,
    cvar95: 27.8,
    var99: 32.6,
    cvar99: 39.9,
    annualVol: 20.8,
    sharpe: 0.82,
    accentHex: "#a78bfa",
    checkpoints: buildFanCheckpoints(0.138, 0.208, 1.26, 7),
  },
};

export const CRISIS_SCENARIOS: Record<CrisisId, CrisisScenario> = {
  gfc_2008: {
    id: "gfc_2008",
    name: "Crisis Financiera 2008",
    year: "2008",
    initialDrawdownPct: -35.0,
    annualReturnShockPct: -25.0,
    volMultiplier: 2.4,
    contagionLambda: 0.75,
    baseVar95Pct: 16.4,
    baseCvar95Pct: 20.8,
    stressedVar95Pct: 58.6,
    stressedCvar95Pct: 66.2,
    itoDriftPenaltyPct: -8.1,
    narrative:
      "Colapso sistémico del crédito bancario: las correlaciones convergen hacia +1 (λ = 0.75) anulando la diversificación tradicional.",
  },
  covid_2020: {
    id: "covid_2020",
    name: "Pandemia COVID-19",
    year: "2020",
    initialDrawdownPct: -30.0,
    annualReturnShockPct: -5.0,
    volMultiplier: 2.8,
    contagionLambda: 0.8,
    baseVar95Pct: 16.4,
    baseCvar95Pct: 20.8,
    stressedVar95Pct: 54.2,
    stressedCvar95Pct: 63.9,
    itoDriftPenaltyPct: -11.7,
    narrative:
      "Mayor multiplicador de volatilidad (2.80×) y contagio extremo (λ = 0.80), con caída abrupta seguida de rebote acelerado.",
  },
  inflation_2022: {
    id: "inflation_2022",
    name: "Inflación y Tasas",
    year: "2022",
    initialDrawdownPct: -15.0,
    annualReturnShockPct: -18.0,
    volMultiplier: 1.7,
    contagionLambda: 0.55,
    baseVar95Pct: 16.4,
    baseCvar95Pct: 20.8,
    stressedVar95Pct: 39.4,
    stressedCvar95Pct: 45.8,
    itoDriftPenaltyPct: -3.2,
    narrative:
      "Choque sostenido de tasas de interés: deterioro simultáneo de renta variable y bonos con volatilidad elevada (1.70×).",
  },
  dotcom_2000: {
    id: "dotcom_2000",
    name: "Burbuja Dot-Com",
    year: "2000",
    initialDrawdownPct: -25.0,
    annualReturnShockPct: -30.0,
    volMultiplier: 2.0,
    contagionLambda: 0.6,
    baseVar95Pct: 16.4,
    baseCvar95Pct: 20.8,
    stressedVar95Pct: 52.8,
    stressedCvar95Pct: 60.1,
    itoDriftPenaltyPct: -5.1,
    narrative:
      "Contración prolongada de valuaciones tecnológicas (−30% choque anual) con corrección estructural de deriva.",
  },
  crypto_crash: {
    id: "crypto_crash",
    name: "Colapso Cripto / Liquidez",
    year: "2022",
    initialDrawdownPct: -45.0,
    annualReturnShockPct: -20.0,
    volMultiplier: 2.6,
    contagionLambda: 0.7,
    baseVar95Pct: 16.4,
    baseCvar95Pct: 20.8,
    stressedVar95Pct: 67.4,
    stressedCvar95Pct: 74.8,
    itoDriftPenaltyPct: -9.8,
    narrative:
      "Choque inicial más severo de la batería (−45.0% drawdown) con liquidez evaporada y alta volatilidad (2.60×).",
  },
};

export function getStochasticModel(id: StochasticModelId): StochasticModelSummary {
  return STOCHASTIC_MODELS[id];
}

export function getCrisisScenario(id: CrisisId): CrisisScenario {
  return CRISIS_SCENARIOS[id];
}
