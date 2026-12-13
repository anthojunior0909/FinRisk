import gsap from "gsap";
import { startSlideDiagramAnimations } from "../components/animatedDiagrams";

let activeSlideTimeline: gsap.core.Timeline | null = null;
let stopActiveDiagrams: (() => void) | null = null;
let activeSlideRef: HTMLElement | null = null;

function prefersReducedMotion(): boolean {
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

function clearSlideHighlightClasses(slideEl: HTMLElement | null): void {
  if (!slideEl) return;
  slideEl.querySelectorAll(".hf-card-spotlight").forEach((el) => {
    el.classList.remove("hf-card-spotlight");
  });
  slideEl.querySelectorAll(".hf-formula-active").forEach((el) => {
    el.classList.remove("hf-formula-active");
  });
}

export function stopAllSlideMotion(): void {
  if (activeSlideTimeline) {
    activeSlideTimeline.kill();
    activeSlideTimeline = null;
  }
  if (stopActiveDiagrams) {
    stopActiveDiagrams();
    stopActiveDiagrams = null;
  }
  if (activeSlideRef) {
    const nodes = activeSlideRef.querySelectorAll<HTMLElement>("[data-anim]");
    gsap.set(nodes, { opacity: 1, x: 0, y: 0, scale: 1, clearProps: "transform" });
  }
  clearSlideHighlightClasses(activeSlideRef);
  activeSlideRef = null;
}

/**
 * Animates static SVG charts (fan charts, histograms, Amdahl curves, stress bars)
 * following HyperFrames `svg-path-draw` + `stat-bars-and-fills` rules.
 */
function animateSvgCharts(container: HTMLElement, tl: gsap.core.Timeline, startAt: number): void {
  const chartSvgs = container.querySelectorAll<SVGSVGElement>("svg.chart-svg:not(.anim-svg)");
  chartSvgs.forEach((svg) => {
    // 1. Fan chart bands wipe left-to-right (clipPath, never width)
    const polygons = svg.querySelectorAll<SVGPolygonElement>("polygon");
    if (polygons.length) {
      tl.fromTo(
        polygons,
        { clipPath: "inset(0 100% 0 0)" },
        {
          clipPath: "inset(0 0% 0 0)",
          duration: 0.72,
          stagger: 0.08,
          ease: "power2.out",
          clearProps: "clipPath",
        },
        startAt,
      );
    }

    // 2. Measured SVG stroke draw on curve paths (power2.out, never back.out)
    const paths = svg.querySelectorAll<SVGPathElement>("path");
    paths.forEach((path, idx) => {
      const len = typeof path.getTotalLength === "function" ? path.getTotalLength() * 1.04 : 320;
      const origDash = path.getAttribute("stroke-dasharray");
      // Only draw solid curves so dashed reference lines keep their dash pattern
      if (!origDash) {
        gsap.set(path, { strokeDasharray: len, strokeDashoffset: len });
        tl.to(
          path,
          {
            strokeDashoffset: 0,
            duration: 0.78,
            ease: "power2.out",
            onComplete: () => {
              path.style.strokeDasharray = "";
              path.style.strokeDashoffset = "";
            },
          },
          startAt + idx * 0.14,
        );
      } else {
        tl.fromTo(
          path,
          { opacity: 0 },
          { opacity: 1, duration: 0.45, ease: "power1.out" },
          startAt + 0.12 + idx * 0.08,
        );
      }
    });

    // 3. Bars: detect vertical histogram bars (height > width) vs horizontal bars
    const rects = Array.from(svg.querySelectorAll<SVGRectElement>("rect[fill-opacity]"));
    if (rects.length) {
      const verticalBars = rects.filter((r) => Number(r.getAttribute("height") ?? 0) >= Number(r.getAttribute("width") ?? 0));
      const horizontalBars = rects.filter((r) => Number(r.getAttribute("width") ?? 0) > Number(r.getAttribute("height") ?? 0));

      if (verticalBars.length) {
        tl.fromTo(
          verticalBars,
          { scaleY: 0, transformOrigin: "bottom center" },
          {
            scaleY: 1,
            duration: 0.56,
            stagger: 0.025,
            ease: "power3.out",
            clearProps: "transform",
          },
          startAt + 0.05,
        );
      }
      if (horizontalBars.length) {
        tl.fromTo(
          horizontalBars,
          { scaleX: 0, transformOrigin: "left center" },
          {
            scaleX: 1,
            duration: 0.58,
            stagger: 0.06,
            ease: "power3.out",
            clearProps: "transform",
          },
          startAt + 0.06,
        );
      }
    }

    // 4. Endpoint / anchor circles spring-pop after lines land
    const circles = svg.querySelectorAll<SVGCircleElement>("circle");
    if (circles.length) {
      tl.fromTo(
        circles,
        { scale: 0, transformOrigin: "center center" },
        {
          scale: 1,
          duration: 0.34,
          stagger: 0.05,
          ease: "back.out(1.7)",
          clearProps: "transform",
        },
        startAt + 0.52,
      );
    }
  });
}

/**
 * Choreographs HyperFrames-grade progressive GSAP storytelling:
 * - `waterfall-entry` overlapping arrivals (power4.out, weight-varied travel)
 * - `gradient-text-sweep` kinetic light pass across active slide titles
 * - `counting-dynamic-scale` synchronized KPI count-up + transform scale growth
 * - `stat-bars-and-fills` + `svg-path-draw` on interactive charts
 * - Guided step-by-step spotlight pass across formulas & explanation cards
 */
export function animateSlideEnter(slideEl: HTMLElement | null): void {
  stopAllSlideMotion();
  if (!slideEl) return;
  activeSlideRef = slideEl;

  const animNodes = slideEl.querySelectorAll<HTMLElement>("[data-anim]");
  const counters = slideEl.querySelectorAll<HTMLElement>("[data-counter]");

  if (prefersReducedMotion()) {
    gsap.set(animNodes, { opacity: 1, y: 0, x: 0, scale: 1, clearProps: "transform" });
    counters.forEach((el) => {
      const target = el.dataset.counter ?? "0";
      const suffix = el.dataset.suffix ?? "";
      el.textContent = `${target}${suffix}`;
    });
    return;
  }

  const kickers = slideEl.querySelectorAll<HTMLElement>('[data-anim="kicker"]');
  const titles = slideEl.querySelectorAll<HTMLElement>('[data-anim="title"]');
  const leads = slideEl.querySelectorAll<HTMLElement>('[data-anim="lead"]');
  const cards = slideEl.querySelectorAll<HTMLElement>('[data-anim="card"]');
  const formulas = slideEl.querySelectorAll<HTMLElement>('[data-anim="formula"]');
  const rows = slideEl.querySelectorAll<HTMLElement>('[data-anim="row"]');

  const tl = gsap.timeline({ defaults: { ease: "power4.out" } });

  // 1. Waterfall Entry: weight-varied overlapping arrival cascade
  if (kickers.length) {
    tl.fromTo(
      kickers,
      { opacity: 0, y: 18 },
      { opacity: 1, y: 0, duration: 0.28, ease: "power4.out", clearProps: "transform" },
      0,
    );
  }
  if (titles.length) {
    titles.forEach((t) => t.classList.add("hf-gradient-sweep"));
    tl.fromTo(
      titles,
      { opacity: 0, y: 34, backgroundPosition: "100% 50%" },
      { opacity: 1, y: 0, duration: 0.44, ease: "power4.out", clearProps: "transform" },
      0.05,
    );
    // HyperFrames `gradient-text-sweep`: linear light pass left→right (100% → 0%)
    tl.to(
      titles,
      {
        backgroundPosition: "0% 50%",
        duration: 1.55,
        ease: "none",
      },
      0.32,
    );
  }
  if (leads.length) {
    tl.fromTo(
      leads,
      { opacity: 0, y: 20 },
      { opacity: 1, y: 0, duration: 0.38, ease: "power3.out", clearProps: "transform" },
      0.14,
    );
  }
  if (cards.length) {
    tl.fromTo(
      cards,
      { opacity: 0, y: 28, scale: 0.97 },
      {
        opacity: 1,
        y: 0,
        scale: 1,
        duration: 0.44,
        stagger: 0.085,
        ease: "power3.out",
        clearProps: "transform",
      },
      0.2,
    );
  }
  if (formulas.length) {
    tl.fromTo(
      formulas,
      { opacity: 0, x: -20 },
      {
        opacity: 1,
        x: 0,
        duration: 0.42,
        stagger: 0.11,
        ease: "power3.out",
        clearProps: "transform",
      },
      0.3,
    );
  }
  if (rows.length) {
    tl.fromTo(
      rows,
      { opacity: 0, x: -14 },
      {
        opacity: 1,
        x: 0,
        duration: 0.34,
        stagger: 0.065,
        ease: "power3.out",
        clearProps: "transform",
      },
      0.34,
    );
  }

  // 2. HyperFrames `counting-dynamic-scale`: O(1) count-up synced with compositor scale 0.78 -> 1
  counters.forEach((el, idx) => {
    const targetVal = Number(el.dataset.counter ?? "0");
    const suffix = el.dataset.suffix ?? "";
    const decimals = Number(el.dataset.decimals ?? "0");
    const proxy = { val: 0 };
    const startAt = 0.22 + idx * 0.06;
    const dur = 0.95;

    tl.to(
      proxy,
      {
        val: targetVal,
        duration: dur,
        ease: "power3.out",
        onUpdate: () => {
          el.textContent = `${proxy.val.toFixed(decimals)}${suffix}`;
        },
      },
      startAt,
    );
    tl.fromTo(
      el,
      { scale: 0.78 },
      { scale: 1, duration: dur, ease: "power3.out", clearProps: "transform" },
      startAt,
    );
  });

  // 3. Progressive SVG chart reveal on slide enter
  animateSvgCharts(slideEl, tl, 0.32);

  // 4. Guided Explanatory Spotlight: gently highlights each formula & card in sequence
  // so the audience's eye follows the spoken explanation step-by-step.
  if (formulas.length > 0) {
    formulas.forEach((fEl, idx) => {
      const beatStart = 0.95 + idx * 0.75;
      tl.call(() => fEl.classList.add("hf-formula-active"), [], beatStart);
      tl.call(() => fEl.classList.remove("hf-formula-active"), [], beatStart + 0.65);
    });
  }
  if (cards.length >= 2 && cards.length <= 4) {
    const baseBeat = formulas.length > 0 ? 1.15 : 0.95;
    cards.forEach((cEl, idx) => {
      const beatStart = baseBeat + idx * 0.7;
      tl.call(() => cEl.classList.add("hf-card-spotlight"), [], beatStart);
      tl.call(() => cEl.classList.remove("hf-card-spotlight"), [], beatStart + 0.6);
    });
  }

  // 5. Launch live SVG path-drawing and synchronized readout diagram choreography
  stopActiveDiagrams = startSlideDiagramAnimations(slideEl);
  activeSlideTimeline = tl;
}

/**
 * Snappy HyperFrames refresh choreography when interactive tabs, models, or sliders change.
 */
export function animatePanelRefresh(panelEl: HTMLElement | null): void {
  if (!panelEl || prefersReducedMotion()) return;
  const tl = gsap.timeline();
  tl.fromTo(
    panelEl,
    { opacity: 0.6, y: 8 },
    {
      opacity: 1,
      y: 0,
      duration: 0.24,
      ease: "power3.out",
      clearProps: "transform",
    },
    0,
  );
  animateSvgCharts(panelEl, tl, 0.04);
}
