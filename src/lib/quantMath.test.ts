import test from "node:test";
import assert from "node:assert/strict";
import {
  CRISIS_SCENARIOS,
  STOCHASTIC_MODELS,
  computeAmdahlMetrics,
  computeCombinatorialSpace,
  computeFrictionDrag,
  computeKupiecLR,
} from "./quantMath";

test("Amdahl's Law obeys speedup monotonicity and upper bound", () => {
  const s1 = computeAmdahlMetrics(0.85, 1);
  const s4 = computeAmdahlMetrics(0.85, 4);
  const s16 = computeAmdahlMetrics(0.85, 16);

  assert.equal(s1.speedup, 1);
  assert.equal(s1.efficiencyPct, 100);
  assert.ok(s4.speedup > s1.speedup);
  assert.ok(s16.speedup > s4.speedup);
  assert.ok(s16.speedup < s16.theoreticalMax);
  assert.ok(s16.efficiencyPct < s4.efficiencyPct);
});

test("Combinatorial space C(G+N-1, N-1) computes exact grid sizes", () => {
  // N=3, delta=0.05 => G=20 => C(22, 2) = 231
  const c3 = computeCombinatorialSpace(3, 0.05);
  assert.equal(c3.gridResolution, 20);
  assert.equal(c3.totalCombinations, 231);
  assert.ok(c3.prunedEvaluations < c3.totalCombinations);

  // N=5, delta=0.05 => G=20 => C(24, 4) = 10626
  const c5 = computeCombinatorialSpace(5, 0.05);
  assert.equal(c5.totalCombinations, 10626);
  assert.ok(c5.lasVegasTypicalIter < c5.totalCombinations);
});

test("Friction drag is strictly positive with commissions/taxes and grows with frequent rebalancing", () => {
  const buyHold = computeFrictionDrag({
    capital: 10000,
    commissionBps: 15,
    taxRate: 0.15,
    horizonDays: 252,
    rebalanceEveryDays: 0,
    annualGrossReturn: 0.14,
  });
  const monthly = computeFrictionDrag({
    capital: 10000,
    commissionBps: 15,
    taxRate: 0.15,
    horizonDays: 252,
    rebalanceEveryDays: 21,
    annualGrossReturn: 0.14,
  });

  assert.ok(buyHold.netTerminal < buyHold.grossTerminal);
  assert.ok(buyHold.dragPct > 0);
  assert.ok(monthly.totalCommissions > buyHold.totalCommissions);
  assert.ok(monthly.dragPct > buyHold.dragPct);
});

test("Kupiec POF test and Basel Traffic Light classify well-calibrated vs failing models", () => {
  // 250 days, alpha=0.95 => expected 12.5 violations
  const green = computeKupiecLR(12, 250, 0.95);
  assert.equal(green.baselZone, "Verde");
  assert.ok(green.pValue > 0.05);

  const yellow = computeKupiecLR(20, 250, 0.95);
  assert.equal(yellow.baselZone, "Amarilla");

  const red = computeKupiecLR(32, 250, 0.95);
  assert.equal(red.baselZone, "Roja");
  assert.ok(red.pValue < 0.01);
});

test("Stochastic models obey VaR <= CVaR and heavier 99% tails than GBM", () => {
  const gbm = STOCHASTIC_MODELS.gbm;
  for (const model of Object.values(STOCHASTIC_MODELS)) {
    assert.ok(model.cvar95 >= model.var95, `${model.id} cvar95 >= var95`);
    assert.ok(model.cvar99 >= model.var99, `${model.id} cvar99 >= var99`);
    assert.ok(model.var99 >= model.var95, `${model.id} var99 >= var95`);
    for (const cp of model.checkpoints) {
      if (cp.month > 0) {
        assert.ok(cp.p5 < cp.p25 && cp.p25 < cp.p50 && cp.p50 < cp.p75 && cp.p75 < cp.p95);
      }
    }
  }
  assert.ok(STOCHASTIC_MODELS.student_t.cvar99 > gbm.cvar99);
  assert.ok(STOCHASTIC_MODELS.markov.cvar99 > gbm.cvar99);
  assert.ok(STOCHASTIC_MODELS.garch.cvar99 > gbm.cvar99);
});

test("Crisis scenarios preserve CVaR >= VaR and worse risk than baseline", () => {
  const scenarios = Object.values(CRISIS_SCENARIOS);
  assert.equal(scenarios.length, 5);
  for (const c of scenarios) {
    assert.ok(c.stressedCvar95Pct >= c.stressedVar95Pct);
    assert.ok(c.stressedVar95Pct > c.baseVar95Pct);
    assert.ok(c.volMultiplier > 1);
    assert.ok(c.contagionLambda > 0 && c.contagionLambda <= 1);
  }
});
