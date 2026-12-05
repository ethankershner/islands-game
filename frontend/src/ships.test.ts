import { describe, expect, it } from "vitest";
import { SHIP_ORDER, flagshipOf, shipHalfWidth, shipSprite } from "./pixel";
import { shipKind } from "./ships";

const def = (o: Partial<Record<string, number>>) =>
  ({ speed: "3", hull: 60, guns: 2, cargo: 20, crew: 10, marines: 0, colonists: 0, bombard: 0, upkeep: "1", role: "", shipyard_level: 1, cost: {}, build_time: 3, ...o }) as never;

describe("ship sprites", () => {
  it("draw a fleet as its biggest ship", () => {
    expect(flagshipOf(["sloop", "frigate", "merchantman"])).toBe("frigate");
    expect(flagshipOf(["ship_of_the_line", "galleon"])).toBe("ship_of_the_line");
    expect(flagshipOf([])).toBeUndefined();
  });

  it("fall back to the generic ship for an unknown or unseen class", () => {
    expect(shipSprite(undefined)).toBe("ship");
    expect(shipSprite("dragon_boat")).toBe("ship");
    expect(shipSprite("galleon")).toBe("galleon");
  });

  it("grow with the ship", () => {
    const widths = SHIP_ORDER.filter((c) => c !== "corsair").map((c) => shipHalfWidth(c));
    expect(widths).toEqual([...widths].sort((a, b) => a - b));
    expect(shipHalfWidth("ship_of_the_line")).toBeGreaterThan(shipHalfWidth("sloop") * 2);
  });
});

describe("shipKind", () => {
  it("names what a class is for", () => {
    expect(shipKind(def({ guns: 10 }))).toBe("warship");
    expect(shipKind(def({ cargo: 150 }))).toBe("trader");
    expect(shipKind(def({ colonists: 40 }))).toBe("settler ship");
    expect(shipKind(def({ bombard: 30, guns: 6 }))).toBe("siege ship");
    expect(shipKind(def({}))).toBe("scout");
    expect(shipKind(undefined)).toBe("ship");
  });
});
