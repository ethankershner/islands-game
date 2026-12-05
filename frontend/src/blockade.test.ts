import { describe, expect, it } from "vitest";
import type { BlockadeSummary, BlockadeTide } from "./api";
import { hullColor, verdict } from "./blockade";

const base: BlockadeSummary = {
  id: 1,
  island: 2,
  island_name: "Cormouth",
  hex: [0, 0],
  attacker: 3,
  attacker_name: "Ada",
  defender: 4,
  defender_name: "Bram",
  start: 1,
  end: null,
  outcome: null,
  winner: null,
  winner_name: null,
  progress: 40,
  leading: "attacker",
  tribute: null,
  attack_power: 100,
  defence_power: 20,
  ships_a: 2,
  ships_d: 0,
};
const tide = (over: Partial<BlockadeTide>): BlockadeTide => ({
  t: 5,
  progress: 40,
  gain: 6,
  contested: false,
  food: 0,
  pop: 30,
  happiness: 20,
  fort: 0,
  fort_guns: 0,
  attack_power: 100,
  defence_power: 20,
  ships: [],
  events: [],
  ...over,
});

describe("blockade view", () => {
  it("says who is winning and why", () => {
    const v = verdict(base, tide({}));
    expect(v).toContain("Ada is winning");
    expect(v).toContain("40%");
    expect(v).toContain("starving");
    expect(v).toContain("fort is silenced");
    expect(verdict({ ...base, leading: "defender" }, tide({ contested: true, food: 50, fort: null }))).toContain(
      "Bram is holding out",
    );
  });
  it("says how it ended", () => {
    expect(verdict({ ...base, end: 20, outcome: "taken", winner_name: "Ada" })).toContain("surrendered to Ada");
    expect(verdict({ ...base, end: 9, outcome: "broken" })).toContain("broke the blockade");
    expect(verdict({ ...base, end: 9, outcome: "lifted", tribute: 120 })).toContain("120 gold");
  });
  it("colours hull from sound to sinking", () => {
    expect(hullColor(1)).not.toBe(hullColor(0.1));
    expect(hullColor(0.6)).toBe(hullColor(0.5));
  });
});
