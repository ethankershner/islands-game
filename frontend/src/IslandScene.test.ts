import { describe, expect, it } from "vitest";
import type { OwnIsland } from "./api";
import { H, W, sceneLayout } from "./IslandScene";
import { islandShape } from "./shapes";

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

const SLOTS: Record<string, number> = { islet: 4, small: 6, medium: 9, large: 12, huge: 15 };

describe("island scene layout", () => {
  it("gives every slot a plot: buildings, sites and free plots", () => {
    const L = sceneLayout(island());
    expect(L.placed).toHaveLength(9);
    expect(L.placed.filter((p) => p.item.kind === "building")).toHaveLength(3);
    expect(L.placed.filter((p) => p.item.kind === "site")).toHaveLength(1);
    expect(L.placed.filter((p) => p.item.kind === "empty")).toHaveLength(5);
  });

  it("puts the harbour nearer the coast than the other buildings", () => {
    const L = sceneLayout(island());
    const harbor = L.placed.find((p) => p.item.kind === "building" && p.item.type === "harbor")!;
    expect(harbor.spot.f).toBe(Math.max(...L.placed.map((p) => p.spot.f)));
  });

  it("fits every size and shape: plots on land, in view, never stacked", () => {
    for (const size of Object.keys(SLOTS)) {
      for (let id = 1; id <= 40; id++) {
        const n = SLOTS[size] + (size === "islet" ? 0 : 2); // a Hall upgrade or two
        const L = sceneLayout(island({ id, size, slots: `3/${n}`, projects: [] }));
        const spots = [L.hall, ...L.placed.map((p) => p.spot)];
        expect(L.placed).toHaveLength(n);
        for (const s of spots) {
          expect(s.f).toBeLessThan(1);
          expect(s.x).toBeGreaterThan(0);
          expect(s.x).toBeLessThan(W);
          expect(s.y).toBeGreaterThan(0);
          expect(s.y).toBeLessThan(H);
        }
        for (let i = 1; i < spots.length; i++)
          for (let j = i + 1; j < spots.length; j++) {
            const apart = Math.abs(spots[i].x - spots[j].x) >= 16 || Math.abs(spots[i].y - spots[j].y) >= 11;
            expect(apart).toBe(true);
          }
      }
    }
  });
});

describe("island shapes", () => {
  it("come in several kinds and are stable per island", () => {
    const kinds = new Set<string>();
    for (let id = 1; id <= 60; id++) kinds.add(islandShape(id, "large").kind);
    expect(kinds.size).toBeGreaterThanOrEqual(4);
    expect(islandShape(7, "medium").field(0.1, 0.2)).toBe(islandShape(7, "medium").field(0.1, 0.2));
  });

  it("always have land at a sensible scale", () => {
    for (const size of Object.keys(SLOTS))
      for (let id = 1; id <= 40; id++) {
        const s = islandShape(id, size);
        expect(s.ex).toBeGreaterThan(0.3);
        expect(Math.max(s.ex, s.ey)).toBeCloseTo(1.1, 1);
      }
  });
});
