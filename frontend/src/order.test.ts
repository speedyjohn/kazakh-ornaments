import { describe, expect, it } from "vitest";
import { FIRST, fileAddress, fromAddress, shapeQuery, toAddress, withCount, type Order } from "./order";

const PALETTES = ["madder", "wool"];

describe("the address", () => {
  it("brings back the same ornament", () => {
    const order: Order = {
      layout: "border",
      cut: "broken",
      detail: "fine",
      count: 7,
      centre: 12,
      border: 999_999,
      palette: "wool",
      twin: true,
    };
    expect(fromAddress(toAddress(order), PALETTES)).toEqual(order);
  });

  it("falls back to the defaults for nonsense", () => {
    const search = "?layout=carpet&cut=&detail=huge&count=-3&centre=1.5&border=abc&palette=pink&twin=maybe";
    expect(fromAddress(search, PALETTES)).toEqual(FIRST);
  });

  it("keeps the number of medallions inside the limits of the shape", () => {
    expect(fromAddress("?layout=rug&count=12", PALETTES).count).toBe(5);
    expect(fromAddress("?layout=border&count=1", PALETTES).count).toBe(2);
  });
});

it("does not change the count of a shape that has none", () => {
  const order: Order = { ...FIRST, layout: "medallion" };
  expect(withCount(order, 9)).toEqual(order);
});

it("leaves colours out of the shape", () => {
  expect(shapeQuery({ ...FIRST, palette: "wool", twin: true })).toBe(shapeQuery(FIRST));
});

it("asks for a file with everything that is on the screen", () => {
  const query = new URL(fileAddress({ ...FIRST, twin: true }, 42.5, true), "http://x").searchParams;
  expect(query.get("width")).toBe("42.5");
  expect(query.get("lines")).toBe("true");
  expect(query.get("twin")).toBe("true");
  expect(query.get("palette")).toBe("madder");
});
