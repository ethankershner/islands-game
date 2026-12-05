import { describe, expect, it } from "vitest";
import type { MapIsland } from "./api";
import { boundary, territory, watched } from "./chartLayers";
import { type Hex, key } from "./hex";

const isl = (id: number, hex: Hex, party: number | null, size = "small", free_port = false): MapIsland => ({
  id,
  name: `I${id}`,
  hex,
  size,
  terrain: "flat",
  owner: party,
  owner_name: null,
  party,
  free_port,
  settled: true,
  hall_level: 1,
});

describe("territory", () => {
  it("gives each hex to the nearest held island, and none to Free Ports", () => {
    const t = territory([isl(1, [0, 0], 7), isl(2, [3, 0], 9), isl(3, [0, 3], null, "small", true)], 10, null);
    expect(t.get(key([0, 0]))).toBe(7);
    expect(t.get(key([1, 0]))).toBe(7);
    expect(t.get(key([2, 0]))).toBe(9);
    expect(t.has(key([0, 3]))).toBe(false);
  });
  it("only covers charted waters, and reaches farther from bigger islands", () => {
    const t = territory([isl(1, [0, 0], 7, "huge")], 10, [[0, 0], [3, 0]]);
    expect([...t.keys()].sort()).toEqual([key([0, 0]), key([3, 0])].sort());
  });
});

describe("sight", () => {
  it("unions the lookouts' discs and outlines the region", () => {
    const seen = watched([{ hex: [0, 0], range: 1 }]);
    expect(seen.size).toBe(7);
    const segs = boundary([...seen].map((k) => k.split(",").map(Number) as Hex), (_a, b) => seen.has(key(b)), 16);
    expect(segs.length).toBe(18); // a radius-1 disc has 18 outer edges
  });
});
