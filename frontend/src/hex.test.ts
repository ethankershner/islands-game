import { describe, expect, it } from "vitest";
import { disk, distance, fromPixel, toPixel } from "./hex";

describe("hex grid", () => {
  it("matches the backend distance", () => {
    expect(distance([0, 0], [3, -1])).toBe(3);
    expect(distance([2, -2], [-2, 2])).toBe(4);
  });

  it("round-trips pixel coordinates", () => {
    for (const h of disk(6)) {
      const [x, y] = toPixel(h, 20);
      expect(fromPixel(x + 3, y - 2, 20)).toEqual(h);
    }
  });

  it("has 3r(r+1)+1 hexes in a disk", () => {
    expect([...disk(4)].length).toBe(61);
  });
});
