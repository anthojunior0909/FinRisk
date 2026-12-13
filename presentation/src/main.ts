import "./styles/presentation.css";

import { PSEUDOCODES, SLIDE_PRESETS, TEST_SUITE_ROWS } from "./data/slidesData";
import {
  computeAmdahlMetrics,
  computeCombinatorialSpace,
  computeFrictionDrag,
  computeKupiecLR,
  getCrisisScenario,
  getStochasticModel,
  type CrisisId,
  type StochasticModelId,
} from "./lib/quantMath";
import {
  renderAmdahlCurveSvg,
  renderStochasticFanSvg,
  renderStressImpactSvg,
  renderTailHistogramSvg,
} from "./components/svgCharts";
import {
  renderAntitheticSvg,
  renderArchitectureFlowSvg,
  renderCalendarAlignSvg,
  renderConvergenceSvg,
  renderFrontierShrinkageSvg,
  renderGarchClusterSvg,
  renderGbmVsStudentSvg,
  renderKupiecScannerSvg,
  renderMarkovGraphSvg,
  renderOptAlgorithmsSvg,
  renderParallelLanesSvg,
  startSlideDiagramAnimations,
} from "./components/animatedDiagrams";
import {
  renderCheckoutAmdahlSvg,
  renderDamVarCvarSvg,
  renderDartsVsKeysSvg,
  renderEarthquakeGarchSvg,
  renderMazeVsParkSvg,
  renderRunnersCalendarSvg,
  renderWavesTsunamiSvg,
  renderWeatherMarkovSvg,
} from "./components/analogyDiagrams";
import { animatePanelRefresh, animateSlideEnter, stopAllSlideMotion } from "./motion/slideMotion";
import { SpatialPreziEngine } from "./motion/spatialCamera";
import { RiskStage, type CameraMode } from "./three/RiskStage";

const TOTAL_SLIDES = SLIDE_PRESETS.length;

function formatUsd(val: number): string {
  return `$${val.toLocaleString("en-US", { minimumFractionDigits: 0, maximumFractionDigits: 0 })}`;
}

function formatUsdExact(val: number): string {
  return `$${val.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

function renderContagionMatrixHtml(lambda: number): string {
  const baseCorr = [
    [1.0, 0.42, 0.18],
    [0.42, 1.0, 0.25],
    [0.18, 0.25, 1.0],
  ];
  const labels = ["SPY", "AAPL", "BTC"];
  const cells: string[] = [
    `<div class="corr-cell corr-head">R_est</div>`,
    ...labels.map((l) => `<div class="corr-cell corr-head">${l}</div>`),
  ];

  for (let i = 0; i < 3; i++) {
    cells.push(`<div class="corr-cell corr-head">${labels[i]}</div>`);
    for (let j = 0; j < 3; j++) {
      const val = i === j ? 1.0 : (1 - lambda) * baseCorr[i][j] + lambda;
      const heatAlpha = i === j ? 0.18 : Math.min(0.65, Math.max(0.16, val * 0.62));
      const bg = i === j ? "rgba(56,189,248,0.16)" : `rgba(239,68,68,${heatAlpha.toFixed(2)})`;
      cells.push(
        `<div class="corr-cell tabular-nums" style="background:${bg}">${val.toFixed(2)}</div>`,
      );
    }
  }
  return cells.join("");
}

function initPresentation(): void {
  const stageContainer = document.getElementById("three-stage");
  const viewportEl = document.getElementById("prezi-viewport");
  const worldEl = document.getElementById("prezi-world");
  const deckEl = document.getElementById("finrisk-deck");
  if (!stageContainer || !viewportEl || !worldEl || !deckEl) return;

  const sections = Array.from(deckEl.querySelectorAll<HTMLElement>(":scope > section"));
  if (sections.length === 0) return;

  // 1. Mount SVG diagrams with Analogy / Technical toggle on the 8 core conceptual slides
  const mountHtml = (id: string, html: string) => {
    const el = document.getElementById(id);
    if (el) el.innerHTML = html;
  };

  const dualCleanups = new Map<string, () => void>();
  const dualModes = new Map<string, "analogy" | "tech">();

  const mountDualDiagram = (
    id: string,
    getAnalogyHtml: () => string,
    getTechHtml: () => string,
    defaultMode: "analogy" | "tech" = "analogy",
  ) => {
    const container = document.getElementById(id);
    if (!container) return;

    dualModes.set(id, defaultMode);
    container.innerHTML = `
      <div class="mode-switch-bar" role="group" aria-label="Cambiar entre analogía animada y vista técnica">
        <button type="button" class="mode-switch-btn" data-mode="analogy" aria-pressed="${defaultMode === "analogy"}">💡 Analogía Animada</button>
        <button type="button" class="mode-switch-btn" data-mode="tech" aria-pressed="${defaultMode === "tech"}">📐 Vista Técnica</button>
      </div>
      <div class="dual-svg-host">${defaultMode === "analogy" ? getAnalogyHtml() : getTechHtml()}</div>
    `;

    const host = container.querySelector<HTMLElement>(".dual-svg-host");
    const btns = container.querySelectorAll<HTMLButtonElement>(".mode-switch-btn");

    const applyMode = (mode: "analogy" | "tech", animate: boolean) => {
      if (!host) return;
      dualModes.set(id, mode);
      btns.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.mode === mode)));
      dualCleanups.get(id)?.();
      host.innerHTML = mode === "analogy" ? getAnalogyHtml() : getTechHtml();
      dualCleanups.set(id, startSlideDiagramAnimations(host));
      if (animate) animatePanelRefresh(host);
    };

    btns.forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        const mode = btn.dataset.mode as "analogy" | "tech";
        if (mode && mode !== dualModes.get(id)) {
          applyMode(mode, true);
        }
      });
    });
  };

  mountDualDiagram("convergence-anim-chart", renderDartsVsKeysSvg, renderConvergenceSvg);
  mountDualDiagram("calendar-anim-chart", renderRunnersCalendarSvg, renderCalendarAlignSvg);
  mountDualDiagram("gbm-student-anim-chart", renderWavesTsunamiSvg, renderGbmVsStudentSvg);
  mountDualDiagram("markov-anim-chart", renderWeatherMarkovSvg, renderMarkovGraphSvg);
  mountDualDiagram("garch-anim-chart", renderEarthquakeGarchSvg, renderGarchClusterSvg);
  mountHtml("antithetic-anim-chart", renderAntitheticSvg());
  mountHtml("kupiec-scanner-chart", renderKupiecScannerSvg());
  mountHtml("frontier-anim-chart", renderFrontierShrinkageSvg());
  mountDualDiagram("opt-algos-anim-chart", renderMazeVsParkSvg, renderOptAlgorithmsSvg);
  mountDualDiagram("parallel-lanes-chart", renderCheckoutAmdahlSvg, renderParallelLanesSvg);
  mountHtml("arch-flow-chart", renderArchitectureFlowSvg());

  // 2. Initialize Three.js 3D Artist stage
  const stage = new RiskStage(stageContainer, SLIDE_PRESETS[0]);

  // 3. UI Chrome references
  const prevBtn = document.getElementById("prev-slide-btn") as HTMLButtonElement | null;
  const nextBtn = document.getElementById("next-slide-btn") as HTMLButtonElement | null;
  const dockCounter = document.getElementById("dock-counter");
  const dockChapter = document.getElementById("dock-chapter-label");
  const dockFill = document.getElementById("dock-progress-fill");
  const dockWrap = document.getElementById("control-dock");
  const dockCollapseBtn = document.getElementById("dock-collapse-btn") as HTMLButtonElement | null;
  const cameraModeBtn = document.getElementById("camera-mode-btn") as HTMLButtonElement | null;
  const replayBtn = document.getElementById("replay-anim-btn") as HTMLButtonElement | null;
  const autoplayBtn = document.getElementById("autoplay-btn") as HTMLButtonElement | null;
  const mapOverviewBtn = document.getElementById("map-overview-btn") as HTMLButtonElement | null;
  const miniMapBtn = document.getElementById("prezi-minimap-btn") as HTMLButtonElement | null;
  const zoomInBtn = document.getElementById("zoom-in-btn") as HTMLButtonElement | null;
  const zoomOutBtn = document.getElementById("zoom-out-btn") as HTMLButtonElement | null;
  const zoomFitBtn = document.getElementById("zoom-fit-btn") as HTMLButtonElement | null;
  const canvasCoordsEl = document.getElementById("canvas-coords");
  const overviewDialog = document.getElementById("overview-dialog") as HTMLDialogElement | null;
  const overviewGrid = document.getElementById("overview-grid");

  // 4. Initialize Prezi-style Infinite Canvas Spatial Engine
  const spatial = new SpatialPreziEngine(viewportEl, worldEl, sections, {
    onBeforeMove: (_from, to) => {
      syncChrome(to);
    },
    onArrive: (_idx, slideEl) => {
      animateSlideEnter(slideEl);
    },
    onOverviewChange: (isOv) => {
      if (mapOverviewBtn) {
        mapOverviewBtn.setAttribute("aria-pressed", String(isOv));
        mapOverviewBtn.textContent = isOv ? "✦ Volver (M)" : "✦ Mapa (M)";
      }
      if (miniMapBtn) {
        miniMapBtn.setAttribute("aria-pressed", String(isOv));
      }
    },
    onCameraUpdate: (hud) => {
      if (zoomFitBtn) {
        zoomFitBtn.textContent = `${Math.round(hud.scale * 100)}%`;
      }
      if (canvasCoordsEl) {
        canvasCoordsEl.textContent = `${hud.worldX}, ${hud.worldY}`;
      }
    },
  });

  // Populate fallback 20-Slide Overview Grid
  if (overviewGrid) {
    overviewGrid.innerHTML = SLIDE_PRESETS.map(
      (p) => `
        <button type="button" class="overview-card" data-overview-index="${p.index}">
          <span class="overview-chapter">${p.chapter}</span>
          <span class="overview-title">${p.title}</span>
        </button>
      `,
    ).join("");

    overviewGrid.addEventListener("click", (e) => {
      const target = (e.target as HTMLElement).closest<HTMLButtonElement>("[data-overview-index]");
      if (!target) return;
      const idx = Number(target.dataset.overviewIndex ?? "0");
      spatial.goTo(idx);
      overviewDialog?.close();
    });
  }

  function openPreziMap(): void {
    spatial.toggleOverview();
  }

  // Auto-stepping pseudocode timer (active only when Slide 19 is visible)
  let pseudoTimer = 0;
  let activePseudoIdx = 0;
  let activePseudoStep = 0;

  function stopPseudoTimer(): void {
    window.clearInterval(pseudoTimer);
    pseudoTimer = 0;
  }

  function startPseudoTimer(): void {
    stopPseudoTimer();
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    pseudoTimer = window.setInterval(() => {
      const item = PSEUDOCODES[activePseudoIdx];
      activePseudoStep = (activePseudoStep + 1) % item.lines.length;
      renderPseudoStep(false);
    }, 2200);
  }

  // Autoplay deck timer
  let autoplayTimer = 0;
  let autoplayOn = false;

  function setAutoplay(enabled: boolean): void {
    autoplayOn = enabled;
    window.clearInterval(autoplayTimer);
    autoplayTimer = 0;
    if (autoplayBtn) {
      autoplayBtn.setAttribute("aria-pressed", String(enabled));
      autoplayBtn.textContent = enabled ? "Auto: On" : "Auto: Off";
    }
    if (enabled) {
      autoplayTimer = window.setInterval(() => {
        const idx = spatial.getIndex();
        if (idx < TOTAL_SLIDES - 1) spatial.next();
        else setAutoplay(false);
      }, 6500);
    }
  }

  function syncChrome(slideIndex: number): void {
    const safeIdx = Math.max(0, Math.min(TOTAL_SLIDES - 1, slideIndex));
    const preset = SLIDE_PRESETS[safeIdx];
    document.body.dataset.slideIndex = String(safeIdx);

    if (dockCounter) {
      dockCounter.textContent = `${String(safeIdx + 1).padStart(2, "0")} / ${String(TOTAL_SLIDES).padStart(2, "0")}`;
    }
    if (dockChapter) {
      dockChapter.textContent = preset.chapter;
    }
    if (dockFill) {
      dockFill.style.width = `${((safeIdx + 1) / TOTAL_SLIDES) * 100}%`;
    }
    if (prevBtn) prevBtn.disabled = safeIdx === 0;
    if (nextBtn) nextBtn.disabled = safeIdx === TOTAL_SLIDES - 1;

    if (safeIdx === 18) {
      startPseudoTimer();
    } else {
      stopPseudoTimer();
    }

    stage.setSlidePreset(preset);
  }

  // 5. Interactive Slide 9: Stochastic Models
  let activeModelId: StochasticModelId = "garch";
  const modelBtns = document.querySelectorAll<HTMLButtonElement>("[data-model]");
  const modelDetailPanel = document.getElementById("model-detail-panel");

  function renderModelView(modelId: StochasticModelId, animate: boolean): void {
    activeModelId = modelId;
    const m = getStochasticModel(modelId);
    modelBtns.forEach((btn) =>
      btn.setAttribute("aria-pressed", String(btn.dataset.model === modelId)),
    );

    const setEl = (id: string, text: string, html = false) => {
      const el = document.getElementById(id);
      if (!el) return;
      if (html) el.innerHTML = text;
      else el.textContent = text;
    };

    setEl("model-name", m.name);
    setEl("model-tagline", m.tagline);
    setEl("model-equation", m.equationHtml, true);
    setEl("model-complexity", m.complexity);
    setEl("model-var95", `${m.var95.toFixed(1)}%`);
    setEl("model-cvar99", `${m.cvar99.toFixed(1)}%`);
    setEl("model-sharpe", m.sharpe.toFixed(2));
    setEl("model-fan-chart", renderStochasticFanSvg(m), true);

    if (animate) {
      animatePanelRefresh(modelDetailPanel);
      spatial.measureAndCenterStations();
      const turb =
        modelId === "gbm" ? 0.58 : modelId === "student_t" ? 0.85 : modelId === "markov" ? 1.08 : 0.96;
      const crisis = modelId === "markov" ? 0.35 : modelId === "garch" ? 0.2 : 0.05;
      stage.setMoodOverride(m.accentHex, turb, crisis);
    }
  }

  modelBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      const id = btn.dataset.model as StochasticModelId;
      if (id && id !== activeModelId) renderModelView(id, true);
    });
  });
  renderModelView("garch", false);

  // 6. Interactive Slide 10: Real Market Frictions
  const rebalanceBtns = document.querySelectorAll<HTMLButtonElement>("[data-rebalance]");
  const frictionPanel = document.getElementById("friction-panel");

  function renderFrictionView(rebalanceDays: number, animate: boolean): void {
    rebalanceBtns.forEach((btn) =>
      btn.setAttribute("aria-pressed", String(Number(btn.dataset.rebalance) === rebalanceDays)),
    );
    const res = computeFrictionDrag({
      capital: 10_000,
      commissionBps: 15,
      taxRate: 0.15,
      horizonDays: 252,
      rebalanceEveryDays: rebalanceDays,
      annualGrossReturn: 0.14,
    });
    const setText = (id: string, val: string) => {
      const el = document.getElementById(id);
      if (el) el.textContent = val;
    };
    setText("fric-gross", formatUsd(res.grossTerminal));
    setText("fric-net", formatUsd(res.netTerminal));
    setText("fric-comm", formatUsdExact(res.totalCommissions));
    setText("fric-tax", formatUsdExact(res.taxPaid));
    setText("fric-drag", `${res.dragPct.toFixed(2)} %`);
    if (animate) animatePanelRefresh(frictionPanel);
  }

  rebalanceBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      renderFrictionView(Number(btn.dataset.rebalance ?? "63"), true);
    });
  });
  renderFrictionView(63, false);

  // 7. Interactive Slide 11: VaR / CVaR (with Analogy Dam vs Histogram toggle)
  const alphaBtns = document.querySelectorAll<HTMLButtonElement>("[data-alpha]");
  const varPanel = document.getElementById("var-panel");
  let activeAlpha: 0.95 | 0.99 = 0.95;

  mountDualDiagram(
    "tail-hist-chart",
    renderDamVarCvarSvg,
    () => renderTailHistogramSvg(activeAlpha),
    "analogy",
  );

  function renderVarView(alpha: 0.95 | 0.99, animate: boolean): void {
    activeAlpha = alpha;
    alphaBtns.forEach((btn) =>
      btn.setAttribute("aria-pressed", String(Number(btn.dataset.alpha) === alpha)),
    );
    const tailEl = document.getElementById("tail-hist-chart");
    if (tailEl && (animate || dualModes.get("tail-hist-chart") === "tech")) {
      const host = tailEl.querySelector<HTMLElement>(".dual-svg-host");
      const btns = tailEl.querySelectorAll<HTMLButtonElement>(".mode-switch-btn");
      if (host) {
        dualModes.set("tail-hist-chart", "tech");
        btns.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.mode === "tech")));
        dualCleanups.get("tail-hist-chart")?.();
        host.innerHTML = renderTailHistogramSvg(alpha);
      }
    }
    if (animate) animatePanelRefresh(varPanel);
  }

  alphaBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      const val = Number(btn.dataset.alpha) === 0.99 ? 0.99 : 0.95;
      renderVarView(val, true);
    });
  });
  renderVarView(0.95, false);

  // 8. Interactive Slide 12: Kupiec Backtesting
  const violationBtns = document.querySelectorAll<HTMLButtonElement>("[data-violations]");
  const kupiecPanel = document.getElementById("kupiec-panel");

  function renderKupiecView(violations: number, animate: boolean): void {
    violationBtns.forEach((btn) =>
      btn.setAttribute("aria-pressed", String(Number(btn.dataset.violations) === violations)),
    );
    const res = computeKupiecLR(violations, 250, 0.95);
    const countsEl = document.getElementById("kupiec-counts");
    const lrEl = document.getElementById("kupiec-lr");
    const pvalEl = document.getElementById("kupiec-pval");
    const zoneEl = document.getElementById("kupiec-zone");

    if (countsEl) countsEl.textContent = `${res.violations} / ${res.expectedViolations.toFixed(1)}`;
    if (lrEl) lrEl.textContent = res.lrPof.toFixed(3);
    if (pvalEl) pvalEl.textContent = res.pValue < 0.001 ? "< 0.001" : res.pValue.toFixed(3);
    if (zoneEl) {
      zoneEl.classList.remove("zone-verde", "zone-amarilla", "zone-roja");
      if (res.baselZone === "Verde") {
        zoneEl.classList.add("zone-verde");
        zoneEl.textContent = "Zona Verde · Calibrado";
      } else if (res.baselZone === "Amarilla") {
        zoneEl.classList.add("zone-amarilla");
        zoneEl.textContent = "Zona Amarilla · Revisar colas";
      } else {
        zoneEl.classList.add("zone-roja");
        zoneEl.textContent = "Zona Roja · Subestimación severa";
      }
    }
    if (animate) animatePanelRefresh(kupiecPanel);
  }

  violationBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      renderKupiecView(Number(btn.dataset.violations ?? "12"), true);
    });
  });
  renderKupiecView(12, false);

  // 9. Interactive Slide 14: Optimization Combinatorial Comparison
  const assetBtns = document.querySelectorAll<HTMLButtonElement>("[data-assets]");
  const optPanel = document.getElementById("opt-panel");

  function renderOptimizationView(assets: number, animate: boolean): void {
    assetBtns.forEach((btn) =>
      btn.setAttribute("aria-pressed", String(Number(btn.dataset.assets) === assets)),
    );
    const c = computeCombinatorialSpace(assets, 0.05);
    const setText = (id: string, val: string) => {
      const el = document.getElementById(id);
      if (el) el.textContent = val;
    };
    setText("opt-total", c.totalCombinations.toLocaleString("en-US"));
    setText(
      "opt-pruned",
      `${c.prunedEvaluations.toLocaleString("en-US")} nodos (−${c.pruningRatePct.toFixed(0)}%)`,
    );
    setText("opt-lv", `${c.lasVegasTypicalIter.toLocaleString("en-US")} iteraciones`);
    setText(
      "opt-rec",
      assets <= 3
        ? "Backtracking exacto (ms)"
        : assets === 5
          ? "Equilibrio óptimo / velocidad"
          : "Las Vegas MCMC (escalable)",
    );
    if (animate) animatePanelRefresh(optPanel);
  }

  assetBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      renderOptimizationView(Number(btn.dataset.assets ?? "5"), true);
    });
  });
  renderOptimizationView(5, false);

  // 10. Interactive Slide 15: 5 Historical Crises + Contagion Matrix
  let activeCrisisId: CrisisId = "gfc_2008";
  const crisisBtns = document.querySelectorAll<HTMLButtonElement>("[data-crisis]");
  const crisisPanel = document.getElementById("crisis-detail-panel");

  function renderCrisisView(crisisId: CrisisId, animate: boolean): void {
    activeCrisisId = crisisId;
    const c = getCrisisScenario(crisisId);
    crisisBtns.forEach((btn) =>
      btn.setAttribute("aria-pressed", String(btn.dataset.crisis === crisisId)),
    );
    const setEl = (id: string, val: string, html = false) => {
      const el = document.getElementById(id);
      if (!el) return;
      if (html) el.innerHTML = val;
      else el.textContent = val;
    };
    setEl("crisis-name", `${c.name} (${c.year})`);
    setEl("crisis-narrative", c.narrative);
    setEl("crisis-dd", `${c.initialDrawdownPct.toFixed(1)}%`);
    setEl("crisis-shock", `${c.annualReturnShockPct.toFixed(1)}%`);
    setEl("crisis-vol", `${c.volMultiplier.toFixed(2)}×`);
    setEl("crisis-lambda", c.contagionLambda.toFixed(2));
    setEl("crisis-impact-chart", renderStressImpactSvg(c), true);
    setEl("crisis-corr-matrix", renderContagionMatrixHtml(c.contagionLambda), true);

    if (animate) {
      animatePanelRefresh(crisisPanel);
      const sev = Math.min(1.0, Math.abs(c.initialDrawdownPct) / 45);
      stage.setMoodOverride("#ef4444", 1.15 + sev * 0.55, 0.72 + sev * 0.28);
    }
  }

  crisisBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      const id = btn.dataset.crisis as CrisisId;
      if (id && id !== activeCrisisId) renderCrisisView(id, true);
    });
  });
  renderCrisisView("gfc_2008", false);

  // 11. Interactive Slide 16: Amdahl's Law
  let parallelFraction = 0.85;
  let workerCount = 8;
  const fractionBtns = document.querySelectorAll<HTMLButtonElement>("[data-fraction]");
  const workerBtns = document.querySelectorAll<HTMLButtonElement>("[data-workers]");
  const amdahlPanel = document.getElementById("amdahl-panel");

  function renderAmdahlView(animate: boolean): void {
    fractionBtns.forEach((btn) =>
      btn.setAttribute("aria-pressed", String(Number(btn.dataset.fraction) === parallelFraction)),
    );
    workerBtns.forEach((btn) =>
      btn.setAttribute("aria-pressed", String(Number(btn.dataset.workers) === workerCount)),
    );
    const m = computeAmdahlMetrics(parallelFraction, workerCount);
    const chartEl = document.getElementById("amdahl-chart");
    if (chartEl) chartEl.innerHTML = renderAmdahlCurveSvg(parallelFraction, workerCount);
    const setText = (id: string, val: string) => {
      const el = document.getElementById(id);
      if (el) el.textContent = val;
    };
    setText("amdahl-speedup", `${m.speedup.toFixed(2)}×`);
    setText("amdahl-eff", `${m.efficiencyPct.toFixed(1)}%`);
    setText("amdahl-max", `${m.theoreticalMax.toFixed(2)}×`);
    if (animate) animatePanelRefresh(amdahlPanel);
  }

  fractionBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      parallelFraction = Number(btn.dataset.fraction ?? "0.85");
      renderAmdahlView(true);
    });
  });
  workerBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      workerCount = Number(btn.dataset.workers ?? "8");
      renderAmdahlView(true);
    });
  });
  renderAmdahlView(false);

  // 12. Interactive Slide 19: Animated Step-by-Step Pseudocodes
  const pseudoBtns = document.querySelectorAll<HTMLButtonElement>("[data-pseudo]");
  const pseudoLinesEl = document.getElementById("pseudo-lines");
  const pseudoCaptionEl = document.getElementById("pseudo-caption");

  function renderPseudoStep(animate: boolean): void {
    const item = PSEUDOCODES[activePseudoIdx];
    const lineBtns = pseudoLinesEl?.querySelectorAll<HTMLButtonElement>(".pseudo-line");
    lineBtns?.forEach((btn, idx) => {
      btn.classList.toggle("is-active", idx === activePseudoStep);
    });
    if (pseudoCaptionEl) {
      pseudoCaptionEl.textContent = item.lines[activePseudoStep]?.note ?? "";
    }
    const counterEl = document.getElementById("pseudo-step-counter");
    if (counterEl) counterEl.textContent = `${activePseudoStep + 1} / ${item.lines.length}`;
    if (animate) animatePanelRefresh(pseudoCaptionEl);
  }

  function renderPseudoCode(pseudoIdx: number, animate: boolean): void {
    activePseudoIdx = pseudoIdx;
    activePseudoStep = 0;
    const item = PSEUDOCODES[pseudoIdx];

    pseudoBtns.forEach((btn) =>
      btn.setAttribute("aria-pressed", String(btn.dataset.pseudo === item.id)),
    );

    const titleEl = document.getElementById("pseudo-title");
    const subEl = document.getElementById("pseudo-subtitle");
    const compEl = document.getElementById("pseudo-complexity");
    if (titleEl) titleEl.textContent = item.title;
    if (subEl) subEl.textContent = item.subtitle;
    if (compEl) compEl.textContent = item.complexity;

    if (pseudoLinesEl) {
      pseudoLinesEl.innerHTML = item.lines
        .map(
          (l, idx) => `
            <button type="button" class="pseudo-line ${idx === 0 ? "is-active" : ""}" data-step-idx="${idx}">
              ${l.code}
            </button>
          `,
        )
        .join("");
    }
    renderPseudoStep(animate);
    if (animate) animatePanelRefresh(document.getElementById("pseudo-panel"));
  }

  pseudoLinesEl?.addEventListener("click", (e) => {
    const btn = (e.target as HTMLElement).closest<HTMLButtonElement>("[data-step-idx]");
    if (!btn) return;
    activePseudoStep = Number(btn.dataset.stepIdx ?? "0");
    renderPseudoStep(true);
    startPseudoTimer();
  });

  pseudoBtns.forEach((btn, idx) => {
    btn.addEventListener("click", () => {
      renderPseudoCode(idx, true);
      startPseudoTimer();
    });
  });

  document.getElementById("pseudo-prev-step")?.addEventListener("click", () => {
    const len = PSEUDOCODES[activePseudoIdx].lines.length;
    activePseudoStep = (activePseudoStep - 1 + len) % len;
    renderPseudoStep(true);
    startPseudoTimer();
  });

  document.getElementById("pseudo-next-step")?.addEventListener("click", () => {
    const len = PSEUDOCODES[activePseudoIdx].lines.length;
    activePseudoStep = (activePseudoStep + 1) % len;
    renderPseudoStep(true);
    startPseudoTimer();
  });

  renderPseudoCode(0, false);

  // 13. Interactive Slide 20: Conclusions (1-6), Full 38/38 QA Suite (Tables 9-10) & APA References
  const closingBtns = document.querySelectorAll<HTMLButtonElement>("[data-closing]");
  const closingPanel = document.getElementById("closing-view-panel");

  function renderClosingTab(tab: "conclusiones" | "pruebas" | "referencias", animate: boolean): void {
    closingBtns.forEach((btn) =>
      btn.setAttribute("aria-pressed", String(btn.dataset.closing === tab)),
    );
    if (!closingPanel) return;

    if (tab === "conclusiones") {
      closingPanel.innerHTML = `
        <div class="grid-2">
          <article class="panel">
            <ul class="bullet-list">
              <li><strong>1. Complementariedad Exacto vs. Las Vegas:</strong> Backtracking espectral garantiza el óptimo en malla con N bajo; Las Vegas Hit-and-Run escala órdenes de magnitud más rápido en alta dimensión.</li>
              <li><strong>2. Superioridad en colas extremas:</strong> t-Student, Markov y CCC-GARCH revelan VaR/CVaR al 99 % realistas frente a la subestimación gaussiana del GBM.</li>
              <li><strong>3. Validación out-of-sample y Shrinkage:</strong> Kupiec POF y Basilea auditan calibración real, mientras James–Stein y Ledoit–Wolf estabilizan los pesos de Markowitz.</li>
            </ul>
          </article>
          <article class="panel">
            <ul class="bullet-list">
              <li><strong>4. Rigurosidad numérica comprobada:</strong> eliminar doble corrección Itô, look-ahead en GARCH, desalineación 252/365 y deriva de Jensen en Stress Test blindó el motor.</li>
              <li><strong>5. Paralelismo bajo Ley de Amdahl:</strong> NumPy vectorizado + SeedSequence.spawn(P) acelera Monte Carlo confirmando rendimientos decrecientes por fases secuenciales.</li>
              <li><strong>6. Calidad de ingeniería integral:</strong> 38 pruebas automatizadas aprobadas, 0 advertencias ruff y compilación limpia en TypeScript estricto.</li>
            </ul>
          </article>
        </div>
      `;
    } else if (tab === "pruebas") {
      const rowsHtml = TEST_SUITE_ROWS.map(
        (r) => `
          <tr>
            <td class="tabular-nums">${r.module}</td>
            <td class="zone-verde tabular-nums">${r.count}</td>
            <td>${r.verified}</td>
          </tr>
        `,
      ).join("");
      closingPanel.innerHTML = `
        <article class="panel">
          <div class="meta-line">
            <span class="zone-verde">ruff check backend: 0 errores</span>
            <span class="meta-sep">·</span>
            <span class="zone-verde">pytest -v: 38 / 38 aprobadas (~7.9 s)</span>
            <span class="meta-sep">·</span>
            <span class="zone-verde">tsc -b &amp;&amp; vite build: limpio</span>
          </div>
          <div class="table-scroll">
            <table class="data-table">
              <thead>
                <tr>
                  <th>Módulo de pruebas (Tabla 10)</th>
                  <th>Tests</th>
                  <th>Propiedades matemáticas y funcionales verificadas</th>
                </tr>
              </thead>
              <tbody>${rowsHtml}</tbody>
            </table>
          </div>
        </article>
      `;
    } else {
      closingPanel.innerHTML = `
        <article class="panel">
          <h3 class="panel-title">Referencias bibliográficas verificadas (APA 7.ª ed.)</h3>
          <ul class="bullet-list">
            <li>Cormen, T. H., Leiserson, C. E., Rivest, R. L., &amp; Stein, C. (2022). <em>Introduction to Algorithms</em> (4th ed.). MIT Press.</li>
            <li>Glasserman, P. (2004). <em>Monte Carlo Methods in Financial Engineering</em>. Springer.</li>
            <li>Jorion, P. (2007). <em>Value at Risk: The New Benchmark for Managing Financial Risk</em> (3rd ed.). McGraw-Hill.</li>
            <li>Motwani, R., &amp; Raghavan, P. (1995). <em>Randomized Algorithms</em>. Cambridge University Press.</li>
          </ul>
        </article>
      `;
    }

    if (animate) {
      animatePanelRefresh(closingPanel);
      spatial.measureAndCenterStations();
    }
  }

  closingBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      const tab = btn.dataset.closing as "conclusiones" | "pruebas" | "referencias";
      if (tab) renderClosingTab(tab, true);
    });
  });
  renderClosingTab("conclusiones", false);

  // 14. Wire Prezi Spatial Navigation & Playback Controls
  prevBtn?.addEventListener("click", () => spatial.prev());
  nextBtn?.addEventListener("click", () => spatial.next());

  document.getElementById("start-deck-btn")?.addEventListener("click", () => spatial.goTo(1));
  document.getElementById("restart-deck-btn")?.addEventListener("click", () => spatial.goTo(0));
  mapOverviewBtn?.addEventListener("click", openPreziMap);
  miniMapBtn?.addEventListener("click", openPreziMap);
  zoomInBtn?.addEventListener("click", () => spatial.zoomBy(1.22));
  zoomOutBtn?.addEventListener("click", () => spatial.zoomBy(1 / 1.22));
  zoomFitBtn?.addEventListener("click", () => spatial.refitCurrent());
  document.getElementById("cover-overview-btn")?.addEventListener("click", openPreziMap);
  document.getElementById("finale-overview-btn")?.addEventListener("click", openPreziMap);
  document.getElementById("close-overview-btn")?.addEventListener("click", () => {
    overviewDialog?.close();
  });

  replayBtn?.addEventListener("click", () => {
    animateSlideEnter(spatial.getCurrentSlide());
  });

  autoplayBtn?.addEventListener("click", () => {
    setAutoplay(!autoplayOn);
  });

  function toggleDock(): void {
    if (!dockWrap || !dockCollapseBtn) return;
    const collapsed = dockWrap.classList.toggle("is-collapsed");
    dockCollapseBtn.setAttribute("aria-expanded", String(!collapsed));
    dockCollapseBtn.textContent = collapsed ? "▴ Mostrar barra (H)" : "▾ Ocultar barra (H)";
  }
  dockCollapseBtn?.addEventListener("click", toggleDock);

  const cameraModes: CameraMode[] = ["auto", "orbit", "paused"];
  const cameraLabels: Record<CameraMode, string> = {
    auto: "3D: Auto",
    orbit: "3D: Órbita",
    paused: "3D: Pausa",
  };
  cameraModeBtn?.addEventListener("click", () => {
    const curr = stage.getCameraMode();
    const next = cameraModes[(cameraModes.indexOf(curr) + 1) % cameraModes.length];
    stage.setCameraMode(next);
    cameraModeBtn.textContent = cameraLabels[next];
  });

  window.addEventListener("keydown", (e) => {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    const tag = (e.target as HTMLElement | null)?.tagName;
    if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;

    const key = e.key.toLowerCase();
    if (e.key === "ArrowRight" || e.key === "PageDown") {
      e.preventDefault();
      spatial.next();
    } else if (e.key === "ArrowLeft" || e.key === "PageUp") {
      e.preventDefault();
      spatial.prev();
    } else if (e.key === " " && tag !== "BUTTON") {
      e.preventDefault();
      spatial.next();
    } else if (e.key === "Home") {
      e.preventDefault();
      spatial.goTo(0);
    } else if (e.key === "End") {
      e.preventDefault();
      spatial.goTo(TOTAL_SLIDES - 1);
    } else if (e.key === "Escape") {
      if (overviewDialog?.open) overviewDialog.close();
      else if (spatial.isOverview()) spatial.setOverview(false);
    } else if (key === "h") {
      toggleDock();
    } else if (key === "m" || key === "o") {
      openPreziMap();
    } else if (key === "c") {
      spatial.refitCurrent();
    } else if (e.key === "+" || e.key === "=") {
      spatial.zoomBy(1.22);
    } else if (e.key === "-" || e.key === "_") {
      spatial.zoomBy(1 / 1.22);
    } else if (key === "r") {
      animateSlideEnter(spatial.getCurrentSlide());
    } else if (key === "f") {
      if (!document.fullscreenElement) {
        void document.documentElement.requestFullscreen?.();
      } else {
        void document.exitFullscreen?.();
      }
    }
  });

  // 15. Initial Station Launch (reads #/N from URL hash if present)
  const readHashIndex = (): number => {
    const hashMatch = window.location.hash.match(/#\/?(\d+)/);
    const parsed = hashMatch ? Number(hashMatch[1]) : 0;
    return Number.isFinite(parsed) ? parsed : 0;
  };
  spatial.goTo(readHashIndex(), true);

  window.addEventListener("hashchange", () => {
    const idx = readHashIndex();
    if (idx !== spatial.getIndex()) {
      spatial.goTo(idx, false);
    }
  });

  window.addEventListener("beforeunload", () => {
    stopPseudoTimer();
    setAutoplay(false);
    stopAllSlideMotion();
    spatial.dispose();
    stage.dispose();
  });
}

initPresentation();
