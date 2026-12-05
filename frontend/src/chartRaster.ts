// Paints the known world as one pixel raster: charted sea, the parchment beyond it, the
// Storm Wall, and every charted island with its beach, inked coast, trees and town.
// Built once per change of the map (a Tide, or newly charted waters), then blitted.

import type { MapIsland } from "./api";
import { type Hex, SQRT3, distance, fromPixel, toPixel } from "./hex";
import { PX, bayer, drawSprite, hash, hexRgb, ownerColor } from "./pixel";
import { SIZE_SCALE, islandShape, rng } from "./shapes";

export const SIZE = 16; // hex size (centre to corner) in world pixels = raster pixels

const OFF = 96;
const SPAN = OFF * 2 + 1;
const hk = (q: number, r: number) => (q + OFF) * SPAN + (r + OFF);

export interface IslandPlace {
  x: number;
  y: number;
  /** pixels per shape unit */
  s: number;
  ex: number;
  ey: number;
}

export interface Raster {
  canvas: HTMLCanvasElement;
  ox: number; // world x of the raster's left edge
  oy: number;
  places: Map<number, IslandPlace>;
}

// pixel classes
const PARCH = 0;
const SEA = 1;
const STORM = 2;
const SHALLOW = 3;
const SAND = 4;
const GRASS = 5;
const ROCK = 6;
const COAST = 7;
const EDGE = 8;

export function islandPlace(isl: MapIsland): IslandPlace {
  const [x, y] = toPixel(isl.hex, SIZE);
  const shape = islandShape(isl.id, isl.size);
  const jitter = 0.9 + rng(isl.id * 13 + 5)() * 0.22;
  const s = SIZE * (SIZE_SCALE[isl.size] ?? 0.6) * jitter;
  return { x, y, s, ex: shape.ex, ey: shape.ey };
}

export function buildRaster(radius: number, charted: Hex[] | null, islands: MapIsland[], me: number): Raster {
  const xMax = Math.ceil(SIZE * 1.5 * (radius + 3) + SIZE);
  const yMax = Math.ceil(SIZE * SQRT3 * (radius + 3) + SIZE);
  const W = xMax * 2;
  const H = yMax * 2;
  const ox = -xMax;
  const oy = -yMax;

  const known = new Uint8Array(SPAN * SPAN);
  if (charted) for (const [q, r] of charted) known[hk(q, r)] = 1;
  const isKnown = (q: number, r: number) =>
    charted === null ? distance([q, r], [0, 0]) <= radius : Math.abs(q) < OFF && Math.abs(r) < OFF && known[hk(q, r)] === 1;

  // 1. Sea, parchment or storm, with a ragged hand-drawn edge between known and unknown.
  const cls = new Uint8Array(W * H);
  const terr = new Uint8Array(W * H);
  for (let py = 0; py < H; py++) {
    const y = oy + py + 0.5;
    for (let px = 0; px < W; px++) {
      const x = ox + px + 0.5;
      const jx = 3.5 * Math.sin(y * 0.19 + Math.sin(x * 0.11) * 2);
      const jy = 3.5 * Math.cos(x * 0.17 + Math.sin(y * 0.13) * 2);
      const h = fromPixel(x + jx, y + jy, SIZE);
      const d = distance(h, [0, 0]);
      let c = PARCH;
      if (d > radius) {
        // the Storm Wall, but only where it borders charted water
        const k = radius / d;
        const inner = fromPixel((x + jx) * k, (y + jy) * k, SIZE);
        if (d <= radius + 2 && isKnown(inner[0], inner[1])) c = STORM;
      } else if (isKnown(h[0], h[1])) c = SEA;
      cls[py * W + px] = c;
    }
  }

  // 2. Islands, from their shapes.
  const places = new Map<number, IslandPlace>();
  const tcode: Record<string, number> = { flat: 0, hilly: 1, cliffs: 2 };
  for (const isl of islands) {
    const p = islandPlace(isl);
    places.set(isl.id, p);
    const shape = islandShape(isl.id, isl.size);
    const rx = (p.ex * 1.5 + 0.2) * p.s;
    const ry = (p.ey * 1.5 + 0.2) * p.s;
    const t = tcode[isl.terrain] ?? 0;
    for (let py = Math.max(0, Math.floor(p.y - ry - oy)); py < Math.min(H, Math.ceil(p.y + ry - oy)); py++) {
      for (let px = Math.max(0, Math.floor(p.x - rx - ox)); px < Math.min(W, Math.ceil(p.x + rx - ox)); px++) {
        const u = (ox + px + 0.5 - p.x) / p.s;
        const v = (oy + py + 0.5 - p.y) / p.s;
        const f = shape.field(u, v);
        const i = py * W + px;
        if (f < 1) {
          cls[i] = f > 0.84 ? SAND : t === 2 && f > 0.72 ? ROCK : GRASS;
          terr[i] = t;
        } else if (f < 1.4 && cls[i] === SEA) {
          if (f < 1.22 || (1.4 - f) / 0.18 > bayer(px, py)) cls[i] = SHALLOW;
        }
      }
    }
  }

  // 3. Ink: coastlines, and the dashed edge of the known world.
  const out = new Uint8Array(cls);
  for (let py = 1; py < H - 1; py++) {
    for (let px = 1; px < W - 1; px++) {
      const i = py * W + px;
      const c = cls[i];
      const n = [cls[i - 1], cls[i + 1], cls[i - W], cls[i + W]];
      if ((c === SAND || c === ROCK || c === GRASS) && n.some((m) => m === SEA || m === SHALLOW || m === PARCH))
        out[i] = COAST;
      else if ((c === SEA || c === STORM) && n.some((m) => m === PARCH)) out[i] = EDGE;
    }
  }

  // 4. Colour, with ordered dithering.
  const canvas = document.createElement("canvas");
  canvas.width = W;
  canvas.height = H;
  const ctx = canvas.getContext("2d")!;
  const img = ctx.createImageData(W, H);
  const data = img.data;
  const rgb = (h: string) => hexRgb(h);
  const C = {
    parch: rgb(PX.parchment),
    parchDark: rgb(PX.parchmentDark),
    line: rgb(PX.parchmentLine),
    sea: rgb(PX.sea),
    deep: rgb(PX.seaDeep),
    shallow: rgb(PX.shallow),
    sand: rgb(PX.sand),
    sandDark: rgb(PX.sandDark),
    grass: [rgb(PX.grass.flat), rgb(PX.grass.hilly), rgb(PX.grass.cliffs)],
    grassDark: rgb(PX.grassDark),
    rock: rgb(PX.rock),
    rockDark: rgb(PX.rockDark),
    storm: rgb(PX.storm),
    stormLight: rgb(PX.stormLight),
    ink: rgb(PX.ink),
    inkSoft: rgb(PX.inkSoft),
    foam: rgb(PX.foam),
  };
  for (let py = 0; py < H; py++) {
    const wy = oy + py;
    for (let px = 0; px < W; px++) {
      const wx = ox + px;
      const i = py * W + px;
      let col: [number, number, number];
      switch (out[i]) {
        case PARCH:
          col =
            (wx % 96 === 0 || wy % 96 === 0) && (wx + wy) % 2 === 0
              ? C.line
              : hash(px, py) % 61 === 0
                ? C.parchDark
                : C.parch;
          break;
        case SEA: {
          const n = (Math.sin(wx * 0.045 + Math.sin(wy * 0.03) * 2) * Math.cos(wy * 0.04) + 1) / 2;
          col = n * 0.7 > bayer(px, py) + 0.15 ? C.deep : C.sea;
          break;
        }
        case STORM:
          col = (px + py * 2) % 9 === 0 || bayer(px, py) < 0.25 ? C.stormLight : C.storm;
          break;
        case SHALLOW:
          col = C.shallow;
          break;
        case SAND:
          col = bayer(px, py) < 0.12 ? C.sandDark : C.sand;
          break;
        case GRASS:
          col = bayer(px, py) < (terr[i] === 1 ? 0.3 : 0.15) ? C.grassDark : C.grass[terr[i]];
          break;
        case ROCK:
          col = bayer(px, py) < 0.45 ? C.rockDark : C.rock;
          break;
        case COAST:
          col = C.ink;
          break;
        default: // EDGE
          col = (px + py) % 3 !== 0 ? C.inkSoft : C.sea;
      }
      const o = i * 4;
      data[o] = col[0];
      data[o + 1] = col[1];
      data[o + 2] = col[2];
      data[o + 3] = 255;
    }
  }
  // Waves: little foam ticks on open sea.
  for (let py = 2; py < H - 2; py++) {
    for (let px = 2; px < W - 6; px++) {
      if (hash(px, py) % 173 !== 0) continue;
      const ok = [0, 1, 2, 3].every((k) => out[py * W + px + k] === SEA && out[(py - 1) * W + px + k] === SEA);
      if (!ok) continue;
      for (const [dx, dy] of [
        [0, 0],
        [1, -1],
        [2, -1],
        [3, 0],
      ]) {
        const o = ((py + dy) * W + px + dx) * 4;
        data[o] = C.foam[0];
        data[o + 1] = C.foam[1];
        data[o + 2] = C.foam[2];
      }
    }
  }
  ctx.putImageData(img, 0, 0);

  // 5. Trees, towns, flags and lighthouses.
  for (const isl of islands) {
    const p = places.get(isl.id)!;
    const shape = islandShape(isl.id, isl.size);
    const r = rng(isl.id * 31 + 7);
    const spots: [number, number][] = [];
    const taken: [number, number][] = [];
    for (let k = 0; k < 80 && spots.length < 24; k++) {
      const u = (r() * 2 - 1) * p.ex;
      const v = (r() * 2 - 1) * p.ey;
      if (shape.field(u, v) < 0.62) spots.push([p.x + u * p.s - ox, p.y + v * p.s - oy]);
    }
    const free = (x: number, y: number, d: number) => taken.every(([a, b]) => Math.abs(a - x) > d || Math.abs(b - y) > d * 0.8);
    const place = (name: string, d: number, opts?: { flag?: string }) => {
      const at = spots.find(([x, y]) => free(x, y, d));
      if (!at) return;
      taken.push(at);
      drawSprite(ctx, name, at[0], at[1] + 2, opts);
    };
    const mine = isl.owner === me;
    if (isl.free_port) {
      // a lighthouse on the shore nearest the bottom, and a town
      place("lighthouse", 8);
      place("tinyhouse", 5);
      place("tinyhouse2", 5);
      place("tinyhouse", 5);
    } else if (isl.owner !== null) {
      place("flag", 5, { flag: mine ? PX.gold : ownerColor(isl.owner) });
      if (isl.settled) {
        place("tinyhouse", 5);
        if (isl.size !== "islet") place("tinyhouse2", 5);
      }
    }
    if (isl.terrain === "hilly" && isl.size !== "islet") place("hill", 9);
    const trees = { islet: 1, small: 2, medium: 3, large: 5, huge: 7 }[isl.size] ?? 2;
    const small = isl.size === "islet" || isl.size === "small";
    for (let k = 0; k < trees; k++) place(small ? "shrub" : r() < 0.5 ? "tree" : "pine", 5);
  }

  return { canvas, ox, oy, places };
}
