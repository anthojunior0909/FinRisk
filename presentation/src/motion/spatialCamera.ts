import gsap from "gsap";
import { SLIDE_PRESETS } from "../data/slidesData";

export interface SpatialIsland {
  id: string;
  label: string;
  cx: number;
  cy: number;
  rx: number;
  ry: number;
  color: string;
}

export interface SpatialStation {
  index: number;
  x: number;
  y: number;
  rotate: number;
  islandId: string;
}

export interface CameraHudState {
  scale: number;
  worldX: number;
  worldY: number;
  freeExploring: boolean;
}

export const STATION_W = 1320;
export const STATION_MIN_H = 600;

export const SPATIAL_ISLANDS: SpatialIsland[] = [
  { id: "nucleo", label: "I · Núcleo FinRisk", cx: 0, cy: -80, rx: 1720, ry: 1120, color: "#22c55e" },
  { id: "algoritmos", label: "II · Algoritmos y Datos", cx: -3750, cy: -1850, rx: 1680, ry: 740, color: "#38bdf8" },
  { id: "modelos", label: "III · Modelos Estocásticos", cx: 3850, cy: -1850, rx: 1760, ry: 1140, color: "#a78bfa" },
  { id: "riesgo", label: "IV · Riesgo y Validación", cx: 4200, cy: 1050, rx: 1680, ry: 740, color: "#f59e0b" },
  { id: "optimizacion", label: "V · Optimización y Estrés", cx: 200, cy: 2650, rx: 2380, ry: 800, color: "#f43f5e" },
  { id: "paralelismo", label: "VI · Paralelismo y Cierre", cx: -3950, cy: 1480, rx: 1880, ry: 1320, color: "#10b981" },
];

/**
 * 20 spatial stations arranged across 6 thematic islands with generous widescreen spacing.
 */
export const SPATIAL_STATIONS: SpatialStation[] = [
  // Isla I: Núcleo FinRisk (0..3)
  { index: 0, x: -780, y: -560, rotate: 0, islandId: "nucleo" },
  { index: 1, x: 780, y: -560, rotate: 1.8, islandId: "nucleo" },
  { index: 2, x: 780, y: 440, rotate: -1.8, islandId: "nucleo" },
  { index: 3, x: -780, y: 440, rotate: 1.5, islandId: "nucleo" },

  // Isla II: Algoritmos y Datos (4..5)
  { index: 4, x: -2970, y: -1850, rotate: -3.5, islandId: "algoritmos" },
  { index: 5, x: -4530, y: -1850, rotate: -1.5, islandId: "algoritmos" },

  // Isla III: Modelos Estocásticos (6..9)
  { index: 6, x: 3070, y: -2360, rotate: 3, islandId: "modelos" },
  { index: 7, x: 4630, y: -2360, rotate: 4, islandId: "modelos" },
  { index: 8, x: 4630, y: -1320, rotate: 1.8, islandId: "modelos" },
  { index: 9, x: 3070, y: -1320, rotate: -1.8, islandId: "modelos" },

  // Isla IV: Riesgo y Validación (10..11)
  { index: 10, x: 3420, y: 1050, rotate: 2.5, islandId: "riesgo" },
  { index: 11, x: 4980, y: 1050, rotate: -2, islandId: "riesgo" },

  // Isla V: Optimización y Estrés (12..14)
  { index: 12, x: 1760, y: 2650, rotate: 1.8, islandId: "optimizacion" },
  { index: 13, x: 200, y: 2720, rotate: 0, islandId: "optimizacion" },
  { index: 14, x: -1360, y: 2650, rotate: -2, islandId: "optimizacion" },

  // Isla VI: Paralelismo, Arquitectura y Cierre (15..19)
  { index: 15, x: -3170, y: 2220, rotate: -3, islandId: "paralelismo" },
  { index: 16, x: -4730, y: 2220, rotate: -1.5, islandId: "paralelismo" },
  { index: 17, x: -4730, y: 1200, rotate: 1.8, islandId: "paralelismo" },
  { index: 18, x: -3170, y: 1200, rotate: -1.5, islandId: "paralelismo" },
  { index: 19, x: -3950, y: 200, rotate: 0, islandId: "paralelismo" },
];

const WORLD_BOUNDS = {
  minX: -5650,
  maxX: 5850,
  minY: -3050,
  maxY: 3350,
};

const MIN_ZOOM = 0.08;
const MAX_ZOOM = 2.2;

function prefersReducedMotion(): boolean {
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

function cameraTransformFor(
  nx: number,
  ny: number,
  scale: number,
  worldRotDeg: number,
  vw: number,
  vh: number,
  dockBottomOffset: number,
): { x: number; y: number; scale: number; rotation: number } {
  const cx = vw / 2;
  const cy = (vh - dockBottomOffset) / 2;
  const rad = (worldRotDeg * Math.PI) / 180;
  const cos = Math.cos(rad);
  const sin = Math.sin(rad);
  return {
    x: cx - scale * (nx * cos - ny * sin),
    y: cy - scale * (nx * sin + ny * cos),
    scale,
    rotation: worldRotDeg,
  };
}

export interface SpatialEngineCallbacks {
  onBeforeMove?: (fromIndex: number, toIndex: number) => void;
  onArrive?: (index: number, slideEl: HTMLElement) => void;
  onOverviewChange?: (isOverview: boolean) => void;
  onCameraUpdate?: (state: CameraHudState) => void;
}

export class SpatialPreziEngine {
  private viewportEl: HTMLElement;
  private worldEl: HTMLElement;
  private constellationEl: HTMLElement | null;
  private miniMapEl: HTMLElement | null;
  private sections: HTMLElement[];
  private stationHeights: number[] = [];
  private callbacks: SpatialEngineCallbacks;

  private currentIndex = 0;
  private overviewMode = false;
  private freeExploring = false;
  private activeFlight: gsap.core.Timeline | null = null;

  // Live world camera state (synced with GSAP and pointer/wheel controls)
  private cam = { x: 0, y: 0, scale: 1, rotation: 0 };

  // Pointer drag state for Infinite Canvas panning
  private isDragging = false;
  private dragMoved = false;
  private dragStartX = 0;
  private dragStartY = 0;
  private dragOriginCamX = 0;
  private dragOriginCamY = 0;
  private spaceHeld = false;

  private onResizeBound: () => void;
  private onKeyDownSpace: (e: KeyboardEvent) => void;
  private onKeyUpSpace: (e: KeyboardEvent) => void;

  constructor(
    viewportEl: HTMLElement,
    worldEl: HTMLElement,
    sections: HTMLElement[],
    callbacks: SpatialEngineCallbacks = {},
  ) {
    this.viewportEl = viewportEl;
    this.worldEl = worldEl;
    this.constellationEl = document.getElementById("prezi-constellation");
    this.miniMapEl = document.getElementById("prezi-minimap-svg");
    this.sections = sections;
    this.callbacks = callbacks;

    this.initStations();
    this.measureAndCenterStations();
    this.renderConstellation();
    this.bindStationClicks();
    this.bindInfiniteCanvasControls();

    // Re-measure once fonts finish loading so tall slides (4, 9, 17) get exact height
    if (document.fonts && document.fonts.ready) {
      void document.fonts.ready.then(() => {
        this.measureAndCenterStations();
        if (!this.overviewMode && !this.freeExploring) {
          this.applyStationCamera(this.currentIndex, this.currentIndex, true);
        }
      });
    }

    this.onResizeBound = () => {
      this.measureAndCenterStations();
      if (this.overviewMode) {
        this.applyOverviewCamera(true);
      } else if (!this.freeExploring) {
        this.applyStationCamera(this.currentIndex, this.currentIndex, true);
      }
    };
    window.addEventListener("resize", this.onResizeBound);

    this.onKeyDownSpace = (e: KeyboardEvent) => {
      if (e.code === "Space") {
        const tag = (e.target as HTMLElement | null)?.tagName;
        if (tag !== "INPUT" && tag !== "TEXTAREA" && tag !== "SELECT") {
          this.spaceHeld = true;
          this.viewportEl.classList.add("is-space-pan");
        }
      }
    };
    this.onKeyUpSpace = (e: KeyboardEvent) => {
      if (e.code === "Space") {
        this.spaceHeld = false;
        this.viewportEl.classList.remove("is-space-pan");
      }
    };
    window.addEventListener("keydown", this.onKeyDownSpace);
    window.addEventListener("keyup", this.onKeyUpSpace);
  }

  private initStations(): void {
    this.sections.forEach((sec, idx) => {
      const st = SPATIAL_STATIONS[idx];
      if (!st) return;
      sec.classList.add("prezi-station");
      sec.dataset.stationIndex = String(idx);
      sec.dataset.stationBadge = String(idx + 1).padStart(2, "0");
      sec.style.width = `${STATION_W}px`;
      sec.style.minHeight = `${STATION_MIN_H}px`;
      sec.style.left = `${st.x - STATION_W / 2}px`;
      sec.style.transform = `rotate(${st.rotate}deg)`;
    });
  }

  /**
   * Measures each station's true DOM height and vertically centers it around (st.x, st.y)
   * so tall slides (4, 9, 17, etc.) are never shifted downward or clipped.
   */
  public measureAndCenterStations(): void {
    this.stationHeights = this.sections.map((sec, idx) => {
      const st = SPATIAL_STATIONS[idx];
      const measured = Math.max(STATION_MIN_H, Math.ceil(sec.offsetHeight || sec.scrollHeight || STATION_MIN_H));
      if (st) {
        sec.style.top = `${st.y - measured / 2}px`;
      }
      return measured;
    });
  }

  private getFitScaleFor(index: number): number {
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    const padX = vw < 768 ? 14 : 28;
    const padY = vw < 768 ? 88 : 94;
    const actualH = this.stationHeights[index] ?? STATION_MIN_H;
    const sx = (vw - padX) / STATION_W;
    const sy = (vh - padY) / actualH;
    return Math.max(0.3, Math.min(sx, sy, 1.55));
  }

  private emitCameraHud(): void {
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    const dockOffset = vw < 768 ? 64 : 76;
    const cx = vw / 2;
    const cy = (vh - dockOffset) / 2;
    const rad = (-this.cam.rotation * Math.PI) / 180;
    const dx = (cx - this.cam.x) / Math.max(this.cam.scale, 0.01);
    const dy = (cy - this.cam.y) / Math.max(this.cam.scale, 0.01);
    const worldX = dx * Math.cos(rad) - dy * Math.sin(rad);
    const worldY = dx * Math.sin(rad) + dy * Math.cos(rad);

    this.callbacks.onCameraUpdate?.({
      scale: this.cam.scale,
      worldX: Math.round(worldX),
      worldY: Math.round(worldY),
      freeExploring: this.freeExploring || this.overviewMode,
    });
  }

  private setWorldImmediate(next: { x: number; y: number; scale: number; rotation: number }): void {
    this.cam = { ...next };
    this.worldEl.style.transform = `translate3d(${next.x.toFixed(2)}px, ${next.y.toFixed(2)}px, 0) rotate(${next.rotation.toFixed(3)}deg) scale(${next.scale.toFixed(4)})`;
    this.emitCameraHud();
  }

  private bindStationClicks(): void {
    this.sections.forEach((sec, idx) => {
      sec.addEventListener("click", (e) => {
        if (this.dragMoved) return;
        if (!this.overviewMode && !this.freeExploring && idx === this.currentIndex) return;
        // Allow clicking interactive controls inside an active station even if slightly zoomed
        if (
          idx === this.currentIndex &&
          !this.overviewMode &&
          (e.target as HTMLElement).closest("button, input, select, a, label")
        ) {
          return;
        }
        e.preventDefault();
        e.stopPropagation();
        this.goTo(idx, false);
      });
    });
  }

  private bindInfiniteCanvasControls(): void {
    // 1. Free Drag Panning on background (or anywhere when holding Space)
    this.viewportEl.addEventListener("pointerdown", (e) => {
      if (e.button !== 0) return;
      const target = e.target as HTMLElement;
      const insideActiveInteractive =
        !this.overviewMode &&
        !this.spaceHeld &&
        Boolean(target.closest(".prezi-station.is-active button, .prezi-station.is-active input, .prezi-station.is-active select, .prezi-station.is-active a, .prezi-station.is-active .table-scroll"));
      if (insideActiveInteractive) return;

      // Only pan from background, overview mode, or Space+drag
      const onStation = Boolean(target.closest(".prezi-station.is-active"));
      if (onStation && !this.overviewMode && !this.freeExploring && !this.spaceHeld) return;

      if (this.activeFlight) {
        this.activeFlight.kill();
        this.activeFlight = null;
      }

      this.isDragging = true;
      this.dragMoved = false;
      this.dragStartX = e.clientX;
      this.dragStartY = e.clientY;
      this.dragOriginCamX = this.cam.x;
      this.dragOriginCamY = this.cam.y;
      this.viewportEl.classList.add("is-panning");
      this.viewportEl.setPointerCapture?.(e.pointerId);
    });

    this.viewportEl.addEventListener("pointermove", (e) => {
      if (!this.isDragging) return;
      const dx = e.clientX - this.dragStartX;
      const dy = e.clientY - this.dragStartY;
      if (!this.dragMoved && Math.hypot(dx, dy) > 5) {
        this.dragMoved = true;
        if (!this.freeExploring) {
          this.freeExploring = true;
          this.updateStationClasses();
        }
      }
      if (this.dragMoved) {
        this.setWorldImmediate({
          ...this.cam,
          x: this.dragOriginCamX + dx,
          y: this.dragOriginCamY + dy,
        });
      }
    });

    const endDrag = () => {
      if (!this.isDragging) return;
      this.isDragging = false;
      this.viewportEl.classList.remove("is-panning");
      window.setTimeout(() => {
        this.dragMoved = false;
      }, 40);
    };
    this.viewportEl.addEventListener("pointerup", endDrag);
    this.viewportEl.addEventListener("pointercancel", endDrag);

    // 2. Smooth Zoom-to-Cursor with Mouse Wheel
    this.viewportEl.addEventListener(
      "wheel",
      (e) => {
        const target = e.target as HTMLElement;
        // Let inner scrollable tables scroll normally when zoomed into a slide
        const scrollTable = target.closest<HTMLElement>(".table-scroll");
        if (scrollTable && scrollTable.scrollHeight > scrollTable.clientHeight + 2 && !e.ctrlKey) {
          return;
        }
        e.preventDefault();
        if (this.activeFlight) {
          this.activeFlight.kill();
          this.activeFlight = null;
        }
        const zoomFactor = e.deltaY < 0 ? 1.12 : 1 / 1.12;
        this.zoomAtPoint(zoomFactor, e.clientX, e.clientY);
      },
      { passive: false },
    );

    // 3. Double-click empty canvas toggles Overview Map
    this.viewportEl.addEventListener("dblclick", (e) => {
      const target = e.target as HTMLElement;
      if (target.closest(".prezi-station")) return;
      this.toggleOverview();
    });
  }

  public zoomAtPoint(factor: number, screenX: number, screenY: number): void {
    const oldScale = this.cam.scale;
    const newScale = Math.max(MIN_ZOOM, Math.min(MAX_ZOOM, oldScale * factor));
    if (Math.abs(newScale - oldScale) < 1e-4) return;

    const ratio = newScale / oldScale;
    const newX = screenX - (screenX - this.cam.x) * ratio;
    const newY = screenY - (screenY - this.cam.y) * ratio;

    this.freeExploring = true;
    if (newScale <= 0.22 && !this.overviewMode) {
      this.overviewMode = true;
      this.callbacks.onOverviewChange?.(true);
    } else if (newScale > 0.3 && this.overviewMode) {
      this.overviewMode = false;
      this.callbacks.onOverviewChange?.(false);
    }

    this.setWorldImmediate({
      x: newX,
      y: newY,
      scale: newScale,
      rotation: this.cam.rotation,
    });
    this.updateStationClasses();
  }

  public zoomBy(factor: number): void {
    this.zoomAtPoint(factor, window.innerWidth / 2, window.innerHeight / 2);
  }

  public refitCurrent(): void {
    this.measureAndCenterStations();
    this.overviewMode = false;
    this.freeExploring = false;
    this.callbacks.onOverviewChange?.(false);
    this.updateStationClasses();
    this.applyStationCamera(this.currentIndex, this.currentIndex, false);
  }

  private renderConstellation(): void {
    if (!this.constellationEl) return;
    const gridMinX = -9500;
    const gridMinY = -6500;
    const gridW = 19000;
    const gridH = 13500;

    const islandsSvg = SPATIAL_ISLANDS.map(
      (isl) => `
      <g class="prezi-island-group" data-island="${isl.id}">
        <ellipse cx="${isl.cx}" cy="${isl.cy}" rx="${isl.rx}" ry="${isl.ry}"
          fill="${isl.color}" fill-opacity="0.038"
          stroke="${isl.color}" stroke-opacity="0.3" stroke-width="6" stroke-dasharray="26 16" />
        <text x="${isl.cx}" y="${isl.cy - isl.ry + 74}" text-anchor="middle"
          fill="${isl.color}" fill-opacity="0.78" font-size="72" font-weight="700"
          font-family="Bricolage Grotesque, Fira Sans, sans-serif" letter-spacing="3">${isl.label}</text>
      </g>
    `,
    ).join("");

    const pathsSvg = SPATIAL_STATIONS.slice(0, -1)
      .map((from, i) => {
        const to = SPATIAL_STATIONS[i + 1];
        const mx = (from.x + to.x) / 2;
        const my = (from.y + to.y) / 2;
        const dx = to.x - from.x;
        const dy = to.y - from.y;
        const cx = mx - dy * 0.14;
        const cy = my + dx * 0.14;
        const crossIsland = from.islandId !== to.islandId;
        const color = SLIDE_PRESETS[i + 1]?.accentHex ?? "#22c55e";
        return `
          <path class="prezi-route-base" data-route-idx="${i}"
            d="M ${from.x} ${from.y} Q ${cx.toFixed(0)} ${cy.toFixed(0)} ${to.x} ${to.y}"
            fill="none" stroke="${color}" stroke-opacity="${crossIsland ? "0.28" : "0.18"}"
            stroke-width="${crossIsland ? "9" : "5"}" stroke-dasharray="${crossIsland ? "26 14" : "12 10"}" />
          <path class="prezi-route-pulse" data-pulse-idx="${i}"
            d="M ${from.x} ${from.y} Q ${cx.toFixed(0)} ${cy.toFixed(0)} ${to.x} ${to.y}"
            fill="none" stroke="${color}" stroke-opacity="0.95"
            stroke-width="${crossIsland ? "12" : "8"}" opacity="0" />
        `;
      })
      .join("");

    this.constellationEl.innerHTML = `
      <svg class="prezi-constellation-svg"
        style="left:${gridMinX}px; top:${gridMinY}px; width:${gridW}px; height:${gridH}px;"
        viewBox="${gridMinX} ${gridMinY} ${gridW} ${gridH}" aria-hidden="true">
        <defs>
          <pattern id="hf-infinite-grid" width="140" height="140" patternUnits="userSpaceOnUse">
            <circle cx="70" cy="70" r="2.2" fill="rgba(148,163,184,0.16)" />
          </pattern>
        </defs>
        <rect x="${gridMinX}" y="${gridMinY}" width="${gridW}" height="${gridH}" fill="url(#hf-infinite-grid)" />
        ${islandsSvg}
        ${pathsSvg}
      </svg>
    `;
  }

  private renderMiniMap(): void {
    if (!this.miniMapEl) return;
    const w = WORLD_BOUNDS.maxX - WORLD_BOUNDS.minX;
    const h = WORLD_BOUNDS.maxY - WORLD_BOUNDS.minY;

    const islandDots = SPATIAL_ISLANDS.map(
      (isl) =>
        `<ellipse cx="${isl.cx}" cy="${isl.cy}" rx="${isl.rx}" ry="${isl.ry}" fill="${isl.color}" fill-opacity="0.08" stroke="${isl.color}" stroke-opacity="0.32" stroke-width="70" />`,
    ).join("");

    const pathPts = SPATIAL_STATIONS.map((s) => `${s.x},${s.y}`).join(" ");
    const visitedPts = SPATIAL_STATIONS.slice(0, this.currentIndex + 1)
      .map((s) => `${s.x},${s.y}`)
      .join(" ");

    const stationDots = SPATIAL_STATIONS.map((s) => {
      const isActive = s.index === this.currentIndex;
      const isVisited = s.index < this.currentIndex;
      const fill = isActive ? "#22c55e" : isVisited ? "#38bdf8" : "#64748b";
      const r = isActive ? 240 : 125;
      return `<circle cx="${s.x}" cy="${s.y}" r="${r}" fill="${fill}" />`;
    }).join("");

    this.miniMapEl.innerHTML = `
      <svg viewBox="${WORLD_BOUNDS.minX} ${WORLD_BOUNDS.minY} ${w} ${h}" class="minimap-svg" aria-hidden="true">
        ${islandDots}
        <polyline points="${pathPts}" fill="none" stroke="rgba(148,163,184,0.28)" stroke-width="80" />
        <polyline points="${visitedPts}" fill="none" stroke="#22c55e" stroke-width="100" />
        ${stationDots}
      </svg>
    `;
  }

  private pulseRoute(routeIdx: number): void {
    if (!this.constellationEl || prefersReducedMotion()) return;
    const pulse = this.constellationEl.querySelector<SVGPathElement>(
      `[data-pulse-idx="${routeIdx}"]`,
    );
    if (!pulse) return;
    const len = typeof pulse.getTotalLength === "function" ? pulse.getTotalLength() : 1400;
    gsap.killTweensOf(pulse);
    gsap.set(pulse, { strokeDasharray: len, strokeDashoffset: len, opacity: 1 });
    gsap.to(pulse, {
      strokeDashoffset: 0,
      duration: 0.78,
      ease: "power2.out",
      onComplete: () => {
        gsap.to(pulse, { opacity: 0, duration: 0.45, ease: "power1.out" });
      },
    });
  }

  private updateStationClasses(): void {
    const currStation = SPATIAL_STATIONS[this.currentIndex];
    const showAllClickable = this.overviewMode || this.freeExploring;
    this.viewportEl.classList.toggle("is-overview", this.overviewMode);
    this.viewportEl.classList.toggle("is-free-canvas", this.freeExploring);

    this.sections.forEach((sec, idx) => {
      const isActive = !this.overviewMode && idx === this.currentIndex;
      const isSameIsland = SPATIAL_STATIONS[idx]?.islandId === currStation?.islandId;
      sec.classList.toggle("is-active", isActive);
      sec.classList.toggle("is-same-island", !isActive && isSameIsland);
      sec.setAttribute("aria-hidden", String(!isActive && !showAllClickable));
    });
    this.renderMiniMap();
  }

  private applyStationCamera(prevIdx: number, index: number, immediate: boolean): void {
    const target = SPATIAL_STATIONS[index];
    const prev = SPATIAL_STATIONS[prevIdx];
    if (!target) return;

    this.measureAndCenterStations();

    const vw = window.innerWidth;
    const vh = window.innerHeight;
    const fitScale = this.getFitScaleFor(index);
    const dockOffset = vw < 768 ? 58 : 66;
    const endCam = cameraTransformFor(target.x, target.y, fitScale, -target.rotate, vw, vh, dockOffset);

    if (this.activeFlight) {
      this.activeFlight.kill();
      this.activeFlight = null;
    }

    if (immediate || prefersReducedMotion()) {
      this.setWorldImmediate(endCam);
      this.callbacks.onArrive?.(index, this.sections[index]);
      return;
    }

    const crossIsland = prev && prev.islandId !== target.islandId;
    const dist = prev ? Math.hypot(target.x - prev.x, target.y - prev.y) : 0;

    if (Math.abs(index - prevIdx) === 1) {
      this.pulseRoute(Math.min(index, prevIdx));
    }

    // Recover current world focus point so flights from free-pan or overview stay silky smooth
    const cx = vw / 2;
    const cy = (vh - dockOffset) / 2;
    const rad0 = (-this.cam.rotation * Math.PI) / 180;
    const d0x = (cx - this.cam.x) / Math.max(this.cam.scale, 0.01);
    const d0y = (cy - this.cam.y) / Math.max(this.cam.scale, 0.01);
    const startWx = d0x * Math.cos(rad0) - d0y * Math.sin(rad0);
    const startWy = d0x * Math.sin(rad0) + d0y * Math.cos(rad0);
    const startScale = this.cam.scale;
    const startRot = this.cam.rotation;
    const endRot = -target.rotate;

    // Single C-infinity continuous flight curve (zero midpoint velocity kink)
    const isLongJump = crossIsland || dist > 1800;
    const duration = prevIdx === index ? 0.65 : isLongJump ? 1.28 : 0.96;
    const zoomDip = prevIdx === index ? 0.0 : isLongJump ? 0.44 : 0.14;
    const arcLiftX = (target.y - startWy) * (isLongJump ? -0.08 : -0.03);
    const arcLiftY = (target.x - startWx) * (isLongJump ? 0.08 : 0.03);

    const driver = { t: 0 };
    const tl = gsap.timeline({
      onComplete: () => {
        this.activeFlight = null;
        this.setWorldImmediate(endCam);
        this.callbacks.onArrive?.(index, this.sections[index]);
      },
    });

    tl.to(driver, {
      t: 1,
      duration,
      ease: "power2.inOut",
      onUpdate: () => {
        const u = driver.t;
        const arc = Math.sin(Math.PI * u);
        const wx = startWx + (target.x - startWx) * u + arcLiftX * arc;
        const wy = startWy + (target.y - startWy) * u + arcLiftY * arc;
        const baseScale = startScale + (fitScale - startScale) * u;
        const sc = Math.max(MIN_ZOOM, baseScale * (1 - zoomDip * arc));
        const rot = startRot + (endRot - startRot) * u;
        this.setWorldImmediate(cameraTransformFor(wx, wy, sc, rot, vw, vh, dockOffset));
      },
    });

    this.activeFlight = tl;
  }

  private applyOverviewCamera(immediate: boolean): void {
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    const worldW = WORLD_BOUNDS.maxX - WORLD_BOUNDS.minX;
    const worldH = WORLD_BOUNDS.maxY - WORLD_BOUNDS.minY;
    const centerX = (WORLD_BOUNDS.minX + WORLD_BOUNDS.maxX) / 2;
    const centerY = (WORLD_BOUNDS.minY + WORLD_BOUNDS.maxY) / 2;
    const scale = Math.min((vw - 48) / worldW, (vh - 110) / worldH);
    const endCam = cameraTransformFor(centerX, centerY, scale, 0, vw, vh, 72);

    if (this.activeFlight) {
      this.activeFlight.kill();
      this.activeFlight = null;
    }

    if (immediate || prefersReducedMotion()) {
      this.setWorldImmediate(endCam);
      return;
    }

    const proxy = { ...this.cam };
    const tl = gsap.timeline({
      onComplete: () => {
        this.activeFlight = null;
        this.setWorldImmediate(endCam);
      },
    });
    tl.to(proxy, {
      ...endCam,
      duration: 0.82,
      ease: "power3.inOut",
      onUpdate: () => this.setWorldImmediate(proxy),
    });
    this.activeFlight = tl;
  }

  public getIndex(): number {
    return this.currentIndex;
  }

  public getCurrentSlide(): HTMLElement | null {
    return this.sections[this.currentIndex] ?? null;
  }

  public isOverview(): boolean {
    return this.overviewMode;
  }

  public goTo(index: number, immediate = false): void {
    const safeIdx = Math.max(0, Math.min(this.sections.length - 1, index));
    const prevIdx = this.currentIndex;
    const wasOverview = this.overviewMode;
    this.overviewMode = false;
    this.freeExploring = false;
    this.currentIndex = safeIdx;

    if (wasOverview) {
      this.callbacks.onOverviewChange?.(false);
    }
    this.callbacks.onBeforeMove?.(prevIdx, safeIdx);
    this.updateStationClasses();
    this.applyStationCamera(prevIdx, safeIdx, immediate);

    if (window.location.hash !== `#/${safeIdx}`) {
      window.history.replaceState(null, "", `#/${safeIdx}`);
    }
  }

  public next(): void {
    if (this.overviewMode || this.freeExploring) {
      this.goTo(this.currentIndex, false);
      return;
    }
    if (this.currentIndex < this.sections.length - 1) {
      this.goTo(this.currentIndex + 1, false);
    }
  }

  public prev(): void {
    if (this.overviewMode || this.freeExploring) {
      this.goTo(this.currentIndex, false);
      return;
    }
    if (this.currentIndex > 0) {
      this.goTo(this.currentIndex - 1, false);
    }
  }

  public setOverview(active: boolean): void {
    if (this.overviewMode === active && !this.freeExploring) return;
    this.overviewMode = active;
    this.freeExploring = false;
    this.updateStationClasses();
    this.callbacks.onOverviewChange?.(active);
    if (active) {
      this.applyOverviewCamera(false);
    } else {
      this.applyStationCamera(this.currentIndex, this.currentIndex, false);
    }
  }

  public toggleOverview(): void {
    this.setOverview(!this.overviewMode);
  }

  public dispose(): void {
    if (this.activeFlight) this.activeFlight.kill();
    window.removeEventListener("resize", this.onResizeBound);
    window.removeEventListener("keydown", this.onKeyDownSpace);
    window.removeEventListener("keyup", this.onKeyUpSpace);
  }
}
