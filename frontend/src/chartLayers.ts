// Overlays for the sea chart's views: territorial waters for the political chart, watched
// and unwatched waters for the intel chart. Pure helpers (tested) plus a few drawing ones.

import type { MapIsland, Party } from "./api";
import { type Hex, corners, disk, distance, key, toPixel } from "./hex";
import { PX, bayer, ownerColor } from "./pixel";

export type Layer = "chart" | "political" | "intel" | "trade";

/** How far an island's territorial waters reach, in hexes, by size. */
export const REACH: Record<string, number> = { islet: 1, small: 1, medium: 2, large: 2, huge: 3 };

/**
 * Which party holds each charted hex: the nearest held island within its reach (ties go to
 * the lower island id). Free Ports hold no waters.
 */
export function territory(islands: MapIsland[], radius: number, charted: Hex[] | null): Map<string, number> {
  const known = charted ? new Set(charted.map(key)) : null;
  const best = new Map<string, { party: number; d: number; id: number }>();
  for (const isl of islands) {
    if (isl.party === null || isl.free_port) continue;
    for (const h of disk(REACH[isl.size] ?? 1, isl.hex)) {
      const k = key(h);
      if (distance(h, [0, 0]) > radius || (known && !known.has(k))) continue;
      const d = distance(h, isl.hex);
      const cur = best.get(k);
      if (!cur || d < cur.d || (d === cur.d && isl.id < cur.id)) best.set(k, { party: isl.party, d, id: isl.id });
    }
  }
  return new Map([...best].map(([k, v]) => [k, v.party]));
}

/** Hexes some lookout of yours is watching right now. */
export function watched(lookouts: { hex: Hex; range: number }[]): Set<string> {
  const out = new Set<string>();
  for (const l of lookouts) for (const h of disk(l.range, l.hex)) out.add(key(h));
  return out;
}

/** For each of the six neighbour directions, the two corners of the shared edge. */
const EDGE: [number, number][] = [
  [0, 1],
  [5, 0],
  [4, 5],
  [3, 4],
  [2, 3],
  [1, 2],
];
const DIRS: Hex[] = [
  [1, 0],
  [1, -1],
  [0, -1],
  [-1, 0],
  [-1, 1],
  [0, 1],
];

/** Edges of a region of hexes where `inside` differs across the edge, as world-pixel segments. */
export function boundary(
  hexes: Iterable<Hex>,
  same: (a: Hex, b: Hex) => boolean,
  size: number,
): [number, number, number, number][] {
  const out: [number, number, number, number][] = [];
  for (const h of hexes) {
    const [cx, cy] = toPixel(h, size);
    const cs = corners(cx, cy, size);
    DIRS.forEach(([dq, dr], i) => {
      if (same(h, [h[0] + dq, h[1] + dr])) return;
      const [a, b] = EDGE[i];
      out.push([cs[a][0], cs[a][1], cs[b][0], cs[b][1]]);
    });
  }
  return out;
}

export const parseKey = (k: string): Hex => k.split(",").map(Number) as Hex;

/** A party's colour: gold for you, otherwise a steady hue per party. */
export function partyColor(p: Pick<Party, "id" | "relation"> | undefined, id: number): string {
  if (p?.relation === "you") return PX.gold;
  return ownerColor(id);
}

const patterns = new Map<string, CanvasPattern>();

/** A dithered wash of one colour (density 0..1) that tiles in world pixels. */
export function wash(ctx: CanvasRenderingContext2D, color: string, density: number): CanvasPattern {
  const k = `${color}|${density}`;
  const hit = patterns.get(k);
  if (hit) return hit;
  const c = document.createElement("canvas");
  c.width = c.height = 4;
  const g = c.getContext("2d")!;
  g.fillStyle = color;
  for (let y = 0; y < 4; y++) for (let x = 0; x < 4; x++) if (density > bayer(x, y)) g.fillRect(x, y, 1, 1);
  const p = ctx.createPattern(c, "repeat")!;
  patterns.set(k, p);
  return p;
}

/** Fill a set of hexes with one style. */
export function fillHexes(ctx: CanvasRenderingContext2D, hexes: Iterable<Hex>, size: number, style: string | CanvasPattern) {
  ctx.beginPath();
  for (const h of hexes) {
    const [cx, cy] = toPixel(h, size);
    const cs = corners(cx, cy, size + 0.3);
    ctx.moveTo(cs[0][0], cs[0][1]);
    for (let i = 1; i < 6; i++) ctx.lineTo(cs[i][0], cs[i][1]);
    ctx.closePath();
  }
  ctx.fillStyle = style;
  ctx.fill();
}

export function strokeSegments(
  ctx: CanvasRenderingContext2D,
  segs: [number, number, number, number][],
  color: string,
  width: number,
  dash: number[] = [],
) {
  ctx.beginPath();
  for (const [x0, y0, x1, y1] of segs) {
    ctx.moveTo(x0, y0);
    ctx.lineTo(x1, y1);
  }
  ctx.setLineDash(dash);
  ctx.strokeStyle = color;
  ctx.lineWidth = width;
  ctx.stroke();
  ctx.setLineDash([]);
}
