declare module "reveal.js" {
  export interface RevealOptions {
    embedded?: boolean;
    disableLayout?: boolean;
    hash?: boolean;
    history?: boolean;
    keyboard?: boolean;
    touch?: boolean;
    controls?: boolean;
    progress?: boolean;
    slideNumber?: boolean;
    overview?: boolean;
    transition?: "none" | "fade" | "slide" | "convex" | "concave" | "zoom";
    transitionSpeed?: "default" | "fast" | "slow";
  }

  export interface RevealApi {
    initialize(options?: RevealOptions): Promise<void>;
    slide(indexh: number, indexv?: number): void;
    prev(): void;
    next(): void;
    getIndices(): { h: number; v: number; f?: number };
    getCurrentSlide(): Element | null;
    on(event: string, listener: (ev: unknown) => void): void;
  }

  const Reveal: new (el: HTMLElement, options?: RevealOptions) => RevealApi;
  export default Reveal;
}
