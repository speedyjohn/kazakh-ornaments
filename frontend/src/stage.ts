import type { Felts, Part } from "./api";

/** Which number a part of the picture was grown from. The waves are always the same. */
export const RECUTS: Partial<Record<Part, "centre" | "border">> = {
  centre: "centre",
  border: "border",
  corner: "border",
};

const TILES = 8;

/** Shows the SVG from the server. Its classes say which felt a shape is cut from. */
export class Stage {
  private twin = false;

  constructor(
    private readonly element: HTMLElement,
    recut: (what: "centre" | "border") => void,
  ) {
    element.addEventListener("click", (event) => {
      const piece = (event.target as Element).closest<SVGElement>("[data-part]");
      const what = piece && RECUTS[piece.dataset.part as Part];
      if (what) recut(what);
    });
  }

  show(svg: string, label: string, tiled: boolean, changed: (part: Part) => boolean): void {
    const picture = new DOMParser().parseFromString(svg, "image/svg+xml").documentElement;
    picture.removeAttribute("width");
    picture.removeAttribute("height");
    picture.setAttribute("preserveAspectRatio", "xMinYMid");
    picture.setAttribute("role", "img");
    picture.setAttribute("aria-label", label);
    for (const piece of picture.querySelectorAll<SVGElement>("[data-part]")) {
      const part = piece.dataset.part as Part;
      piece.classList.toggle("recut", part in RECUTS);
      piece.classList.toggle("new", changed(part));
      for (const cord of piece.querySelectorAll(".cord")) cord.setAttribute("pathLength", "1");
    }
    this.element.classList.toggle("tiled", tiled);
    this.element.replaceChildren(picture);
    if (tiled) {
      for (let copy = 1; copy < TILES; copy++) {
        const tile = picture.cloneNode(true) as Element;
        tile.setAttribute("aria-hidden", "true");
        this.element.append(tile);
      }
    }
    if (this.twin) this.swap();
  }

  setFelts(felts: Felts): void {
    for (const [name, colour] of Object.entries(felts)) this.element.style.setProperty(`--${name}`, colour);
  }

  setTwin(twin: boolean): void {
    if (twin !== this.twin) this.swap();
    this.twin = twin;
  }

  /** Every figure becomes ground and every ground becomes figure. */
  private swap(): void {
    for (const piece of this.element.querySelectorAll("[data-part]")) {
      const ground = piece.querySelector("rect")!;
      const figure = piece.querySelector("path:not(.cord)");
      if (!figure) continue;
      const colour = ground.getAttribute("class")!;
      ground.setAttribute("class", figure.getAttribute("class")!);
      figure.setAttribute("class", colour);
    }
  }
}
