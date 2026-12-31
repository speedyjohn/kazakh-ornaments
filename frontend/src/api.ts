export type Felts = Record<"ground" | "main" | "second" | "light" | "cord", string>;
export type Part = "centre" | "border" | "corner" | "wave" | "edge";
/** The Kazakh name, the English one and a sentence about it. */
export type Name = [string, string, string];

export interface Ornament {
  svg: string;
  names: Partial<Record<Part, Name>>;
}

async function get<T>(address: string, signal?: AbortSignal): Promise<T> {
  const response = await fetch(address, { signal });
  if (!response.ok) throw new Error(`The server answered with ${response.status}`);
  return response.json() as Promise<T>;
}

export const getPalettes = () => get<Record<string, Felts>>("/api/palettes");

export const getOrnament = (query: string, signal: AbortSignal) =>
  get<Ornament>(`/api/ornament?${query}`, signal);
