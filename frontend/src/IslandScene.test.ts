import { describe, expect, it } from "vitest";
import type { OwnIsland } from "./api";
import { arrange, layoutPlots } from "./IslandScene";

const island = (over: Partial<OwnIsland> = {}): OwnIsland => ({
  id: 43,
  name: "Fenisle",
  hex: [0, 0],
  size: "medium",
  terrain: "hilly",
  hall_level: 1,
  pop: 50,
  housing_cap: 80,
  happiness: 65,
  treasury: "600",
  slots: "4/9",
  storage_cap: "500",
  storage: {},
  buildings: [
    { id: 1, type: "housing", level: 1, workers: 0 },
    { id: 2, type: "farm", level: 2, workers: 10 },
    { id: 3, type: "harbor", level: 1, workers: 4 },
  ],
  build_queue: [],
  ship_queue: [],
  projects: [{ kind: "build", target: "sawmill", building_id: 9, level: 1, remaining: 2, started: true }],
  deposits: {},
  ...over,
});

describe("island scene layout", () => {
  it("gives every slot a plot: buildings, sites and free plots", () => {
    const placed = arrange(island());
    expect(placed).toHaveLength(9);
    expect(placed.filter((p) => p.item.kind === "building")).toHaveLength(3);
    expect(placed.filter((p) => p.item.kind === "site")).toHaveLength(1);
    expect(placed.filter((p) => p.item.kind === "empty")).toHaveLength(5);
  });

  it("puts the harbour on the shore nearest the jetty", () => {
    const placed = arrange(island());
    const harbor = placed.find((p) => p.item.kind === "building" && p.item.type === "harbor")!;
    const outer = placed.filter((p) => p.spot.outer);
    expect(harbor.spot.outer).toBe(true);
    expect(harbor.spot.y).toBe(Math.max(...outer.map((p) => p.spot.y)));
  });

  it("never stacks two plots on one spot, even on a large island", () => {
    for (const n of [4, 6, 9, 12, 16]) {
      const spots = layoutPlots(n, 7);
      expect(spots).toHaveLength(n);
      for (let i = 0; i < n; i++)
        for (let j = i + 1; j < n; j++)
          expect(Math.hypot(spots[i].x - spots[j].x, spots[i].y - spots[j].y)).toBeGreaterThan(30);
    }
  });
});
