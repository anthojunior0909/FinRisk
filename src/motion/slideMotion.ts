import gsap from "gsap";
import { startSlideDiagramAnimations } from "../components/animatedDiagrams";

let activeSlideTimeline: gsap.core.Timeline | null = null;
let stopActiveDiagrams: (() => void) | null = null;

function prefersReducedMotion(): boolean {
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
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
}

/**
 * Choreographs progressive GSAP content storytelling (staggered concepts, formulas, rows,
 * KPI counters, SVG path-drawing, and looping explanatory diagram motion) for the active slide.
 */
export function animateSlideEnter(slideEl: HTMLElement | null): void {
  stopAllSlideMotion();
  if (!slideEl) return;

  const animNodes = slideEl.querySelectorAll<HTMLElement>("[data-anim]");
  const counters = slideEl.querySelectorAll<HTMLElement>("[data-counter]");

  if (prefersReducedMotion()) {
    gsap.set(animNodes, { opacity: 1, y: 0, x: 0, clearProps: "transform" });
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

  const tl = gsap.timeline({ defaults: { ease: "power3.out" } });

  if (kickers.length) {
    tl.fromTo(
      kickers,
      { opacity: 0, y: 12 },
      { opacity: 1, y: 0, duration: 0.34, clearProps: "transform" },
      0,
    );
  }
  if (titles.length) {
    tl.fromTo(
      titles,
      { opacity: 0, y: 20 },
      { opacity: 1, y: 0, duration: 0.48, clearProps: "transform" },
      0.06,
    );
  }
  if (leads.length) {
    tl.fromTo(
      leads,
      { opacity: 0, y: 14 },
      { opacity: 1, y: 0, duration: 0.42, clearProps: "transform" },
      0.16,
    );
  }
  if (cards.length) {
    tl.fromTo(
      cards,
      { opacity: 0, y: 22 },
      {
        opacity: 1,
        y: 0,
        duration: 0.46,
        stagger: 0.1,
        clearProps: "transform",
      },
      0.22,
    );
  }
  if (formulas.length) {
    tl.fromTo(
      formulas,
      { opacity: 0, x: -14 },
      {
        opacity: 1,
        x: 0,
        duration: 0.42,
        stagger: 0.12,
        clearProps: "transform",
      },
      0.34,
    );
  }
  if (rows.length) {
    tl.fromTo(
      rows,
      { opacity: 0, x: -10 },
      {
        opacity: 1,
        x: 0,
        duration: 0.36,
        stagger: 0.08,
        clearProps: "transform",
      },
      0.38,
    );
  }

  // Smooth GSAP counter roll-up on KPI figures
  counters.forEach((el, idx) => {
    const targetVal = Number(el.dataset.counter ?? "0");
    const suffix = el.dataset.suffix ?? "";
    const decimals = Number(el.dataset.decimals ?? "0");
    const proxy = { val: 0 };

    tl.to(
      proxy,
      {
        val: targetVal,
        duration: 0.52,
        ease: "power2.out",
        onUpdate: () => {
          el.textContent = `${proxy.val.toFixed(decimals)}${suffix}`;
        },
      },
      0.18 + idx * 0.05,
    );
  });

  // Launch live SVG path-drawing and diagram choreography
  stopActiveDiagrams = startSlideDiagramAnimations(slideEl);
  activeSlideTimeline = tl;
}

/**
 * Snappy micro-transition (<= 220ms) when interactive tabs or scenario controls update.
 */
export function animatePanelRefresh(panelEl: HTMLElement | null): void {
  if (!panelEl || prefersReducedMotion()) return;
  gsap.fromTo(
    panelEl,
    { opacity: 0.5, y: 7 },
    {
      opacity: 1,
      y: 0,
      duration: 0.22,
      ease: "power2.out",
      clearProps: "transform",
    },
  );
  // Also gently animate bars/paths inside refreshed SVG charts
  const bars = panelEl.querySelectorAll<SVGRectElement>("svg rect[fill-opacity]");
  if (bars.length) {
    gsap.fromTo(
      bars,
      { scaleX: 0.15, transformOrigin: "left center" },
      { scaleX: 1, duration: 0.32, stagger: 0.03, ease: "power2.out" },
    );
  }
}
