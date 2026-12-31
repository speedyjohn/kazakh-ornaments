/** What is on the screen. It lives in the address, so every ornament has a link. */
export interface Order {
  layout: "rug" | "medallion" | "border" | "pattern";
  cut: "round" | "broken";
  detail: "bold" | "medium" | "fine";
  count: number;
  centre: number;
  border: number;
  palette: string;
  twin: boolean;
}

export const FIRST: Order = {
  layout: "rug",
  cut: "round",
  detail: "medium",
  count: 3,
  centre: 218,
  border: 218,
  palette: "madder",
  twin: false,
};

const CHOICES = {
  layout: ["rug", "medallion", "border", "pattern"],
  cut: ["round", "broken"],
  detail: ["bold", "medium", "fine"],
} as const;

const SEEDS = 999_999;

export const randomSeed = () => 1 + Math.floor(Math.random() * SEEDS);

export function countLimits(layout: Order["layout"]): [number, number] | null {
  if (layout === "rug") return [1, 5];
  if (layout === "border") return [2, 12];
  return null;
}

export function withCount(order: Order, count: number): Order {
  const limits = countLimits(order.layout);
  return limits ? { ...order, count: Math.min(limits[1], Math.max(limits[0], count)) } : order;
}

/** Anybody can edit an address, so everything unknown becomes the default. */
export function fromAddress(search: string, palettes: string[]): Order {
  const query = new URLSearchParams(search);
  const choice = <T extends string>(name: string, known: readonly T[], otherwise: T) =>
    known.find((value) => value === query.get(name)) ?? otherwise;
  const number = (name: string, max: number, otherwise: number) => {
    const value = Number(query.get(name));
    return Number.isInteger(value) && value >= 1 && value <= max ? value : otherwise;
  };
  const order: Order = {
    layout: choice("layout", CHOICES.layout, FIRST.layout),
    cut: choice("cut", CHOICES.cut, FIRST.cut),
    detail: choice("detail", CHOICES.detail, FIRST.detail),
    count: number("count", 12, FIRST.count),
    centre: number("centre", SEEDS, FIRST.centre),
    border: number("border", SEEDS, FIRST.border),
    palette: choice("palette", palettes, FIRST.palette),
    twin: query.get("twin") === "true",
  };
  return withCount(order, order.count);
}

function toQuery(order: Partial<Order>): URLSearchParams {
  return new URLSearchParams(Object.entries(order).map(([name, value]) => [name, String(value)]));
}

export const toAddress = (order: Order) => `?${toQuery(order)}`;

/** Only what decides the shape. Felts and twins are just other colours. */
export function shapeQuery({ layout, cut, detail, count, centre, border }: Order): string {
  return toQuery({ layout, cut, detail, count, centre, border }).toString();
}

export function fileAddress(order: Order, width: number, lines: boolean): string {
  const query = toQuery(order);
  query.set("width", String(width));
  query.set("lines", String(lines));
  return `/api/ornament.svg?${query}`;
}
