// The island scene: your island drawn large in pixels, with a plot for every building
// slot laid out as a village round the Governor's Hall. The coastline is the same shape
// as on the sea chart. Each plot, the Hall and each docked ship has a transparent button
// over it, so it can be tapped and reached by keyboard.

import { useEffect, useRef } from "react";
import type { OwnFleet, OwnIsland, Project } from "./api";
import { COASTAL, PX, bayer, drawSprite, flagshipOf, hash, hexRgb, shipHalfWidth, shipSprite, title } from "./pixel";
import { islandShape, rng } from "./shapes";

export type PlotSel =
  | { kind: "hall" }
  | { kind: "building"; id: number }
  | { kind: "site"; id: number }
  | { kind: "empty"; index: number };

export const W = 192;
export const H = 120;
const SQ = 0.8; // vertical squash: seen from a little above

export interface Spot {
  x: number;
  y: number;
  /** shape field at the spot: higher is nearer the coast */
  f: number;
}

export type Item =
  | { kind: "building"; id: number; type: string; level: number; upgrading: Project | undefined }
  | { kind: "site"; id: number; type: string; project: Project }
  | { kind: "empty"; index: number };

export interface Layout {
  s: number;
  cx: number;
  cy: number;
  hall: Spot;
  placed: { spot: Spot; item: Item }[];
  jetty: { x: number; y: number };
  trees: { x: number; y: number; kind: string }[];
}

const SIZE_FACTOR: Record<string, number> = { islet: 0.6, small: 0.72, medium: 0.84, large: 0.94, huge: 1 };

function items(isl: OwnIsland): Item[] {
  const [used, total] = isl.slots.split("/").map(Number);
  const out: Item[] = [
    ...isl.buildings.map(
      (b): Item => ({
        kind: "building",
        id: b.id,
        type: b.type,
        level: b.level,
        upgrading: isl.projects.find((p) => p.kind === "upgrade" && p.building_id === b.id),
      }),
    ),
    ...isl.projects
      .filter((p) => p.kind === "build")
      .map((p): Item => ({ kind: "site", id: p.building_id ?? -1, type: p.target, project: p })),
  ];
  const free = Math.max(0, (total || out.length) - Math.max(used || 0, out.length));
  for (let i = 0; i < free; i++) out.push({ kind: "empty", index: i });
  return out;
}

/** Where everything goes. Pure, so it can be tested without a canvas. */
export function sceneLayout(isl: OwnIsland): Layout {
  const shape = islandShape(isl.id, isl.size);
  const list = items(isl);
  const cx = W / 2;
  const cy = H / 2 - 4;
  const fit = Math.min((W * 0.45) / shape.ex, (H * 0.42) / (shape.ey * SQ));
  const field = (s: number, x: number, y: number) => shape.field((x - cx) / s, (y - cy) / (s * SQ));

  let s = fit * (SIZE_FACTOR[isl.size] ?? 0.85);
  let cands: Spot[] = [];
  let hall: Spot = { x: cx, y: cy, f: 0 };
  // Grow the island a little, then pack plots tighter, then allow the beach, until it fits.
  let colStep = 20;
  let rowStep = 13;
  let landMax = 0.8;
  for (let attempt = 0; attempt < 30; attempt++) {
    const all: Spot[] = [];
    for (let row = -9; row <= 9; row++) {
      for (let col = -10; col <= 10; col++) {
        const x = Math.round(cx + col * colStep + (row % 2 === 0 ? 0 : colStep / 2));
        const y = Math.round(cy + row * rowStep);
        const f = Math.max(field(s, x - 9, y), field(s, x + 9, y), field(s, x, y + 3), field(s, x, y - 4));
        if (f < landMax && x > 10 && x < W - 10 && y > 16 && y < H - 4) all.push({ x, y, f });
      }
    }
    if (all.length > 0) {
      // The Hall goes on the deepest ground near the middle.
      const score = (c: Spot) => c.f + Math.hypot(c.x - cx, c.y - cy) * 0.004;
      hall = all.reduce((a, b) => (score(b) < score(a) ? b : a));
      cands = all.filter((c) => !(Math.abs(c.x - hall.x) < 24 && c.y - hall.y > -14 && c.y - hall.y < 11));
      if (cands.length >= list.length) break;
    }
    if (s < fit * 1.15) s *= 1.05;
    else if (colStep > 16) {
      colStep -= 1;
      rowStep = Math.max(11, rowStep - 0.5);
    } else if (s < fit * 1.5) s *= 1.05;
    else landMax = Math.min(0.97, landMax + 0.04);
  }
  // A village: the plots nearest the Hall.
  const near = (c: Spot) => Math.hypot(c.x - hall.x, (c.y - hall.y) * 1.5);
  const chosen = [...cands].sort((a, b) => near(a) - near(b)).slice(0, list.length);
  const open = [...chosen];
  const take = (best: (a: Spot, b: Spot) => number) => {
    const pick = [...open].sort(best)[0];
    open.splice(open.indexOf(pick), 1);
    return pick;
  };
  const placed: { spot: Spot; item: Item }[] = [];
  const coastal = (it: Item) => it.kind !== "empty" && COASTAL.has(it.type);
  for (const it of list.filter(coastal)) placed.push({ item: it, spot: take((a, b) => b.f - a.f) });
  for (const it of list.filter((x) => !coastal(x))) placed.push({ item: it, spot: take((a, b) => near(a) - near(b)) });

  // A jetty off the southernmost shore near the middle.
  let jetty = { x: cx + 30, y: cy + 40 };
  let lowest = -Infinity;
  for (let x = cx - W * 0.25; x <= cx + W * 0.25; x += 2) {
    for (let y = H - 1; y > cy; y--) {
      if (field(s, x, y) < 1) {
        if (y > lowest) {
          lowest = y;
          jetty = { x: Math.round(x), y };
        }
        break;
      }
    }
  }

  // Trees on the free ground.
  const r = rng(isl.id * 17 + 3);
  const trees: Layout["trees"] = [];
  const busy = [...placed.map((p) => p.spot), hall];
  const want = { islet: 5, small: 7, medium: 10, large: 13, huge: 17 }[isl.size] ?? 9;
  for (let k = 0; k < 400 && trees.length < want; k++) {
    const x = Math.round(12 + r() * (W - 24));
    const y = Math.round(14 + r() * (H - 24));
    if (field(s, x, y) > 0.78 || field(s, x - 3, y) > 0.8 || field(s, x + 3, y) > 0.8) continue;
    if (busy.some((b) => Math.abs(b.x - x) < (b === hall ? 22 : 13) && y - b.y > -16 && y - b.y < 8)) continue;
    if (Math.abs(x - jetty.x) < 8 && Math.abs(y - jetty.y) < 10) continue;
    if (trees.some((t) => Math.abs(t.x - x) < 6 && Math.abs(t.y - y) < 4)) continue;
    trees.push({ x, y, kind: isl.terrain === "hilly" && k % 4 === 0 ? "hill" : r() < 0.5 ? "pine" : "tree" });
  }
  return { s, cx, cy, hall, placed, jetty, trees };
}

function paint(ctx: CanvasRenderingContext2D, isl: OwnIsland, L: Layout, fleets: OwnFleet[]) {
  const shape = islandShape(isl.id, isl.size);
  const img = ctx.createImageData(W, H);
  const d = img.data;
  const field = (x: number, y: number) => shape.field((x - L.cx) / L.s, (y - L.cy) / (L.s * SQ));
  const cls = new Uint8Array(W * H); // 0 sea, 1 shallow, 2 sand, 3 grass, 4 rock
  for (let y = 0; y < H; y++)
    for (let x = 0; x < W; x++) {
      const f = field(x + 0.5, y + 0.5);
      cls[y * W + x] =
        f < 1
          ? f > 0.88
            ? 2
            : isl.terrain === "cliffs" && f > 0.78
              ? 4
              : 3
          : f < 1.18 || (f < 1.32 && (1.32 - f) / 0.14 > bayer(x, y))
            ? 1
            : 0;
    }
  const grass = hexRgb(PX.grass[isl.terrain] ?? PX.grass.flat);
  for (let y = 0; y < H; y++)
    for (let x = 0; x < W; x++) {
      const i = y * W + x;
      const c = cls[i];
      const coast = c >= 2 && x > 0 && x < W - 1 && y > 0 && y < H - 1 && [i - 1, i + 1, i - W, i + W].some((j) => cls[j] <= 1);
      let col: string | [number, number, number];
      if (coast) col = PX.ink;
      else if (c === 0) {
        const n = (Math.sin(x * 0.07 + Math.sin(y * 0.05) * 2) * Math.cos(y * 0.06) + 1) / 2;
        col = n * 0.7 > bayer(x, y) + 0.15 ? PX.seaDeep : PX.sea;
      } else if (c === 1) col = PX.shallow;
      else if (c === 2) col = bayer(x, y) < 0.12 ? PX.sandDark : PX.sand;
      else if (c === 4) col = bayer(x, y) < 0.45 ? PX.rockDark : PX.rock;
      else col = bayer(x, y) < (isl.terrain === "hilly" ? 0.28 : 0.14) ? PX.grassDark : grass;
      const [r, g, b] = typeof col === "string" ? hexRgb(col) : col;
      d[i * 4] = r;
      d[i * 4 + 1] = g;
      d[i * 4 + 2] = b;
      d[i * 4 + 3] = 255;
    }
  // foam ticks on open water
  const foam = hexRgb(PX.foam);
  for (let y = 2; y < H - 1; y++)
    for (let x = 1; x < W - 5; x++) {
      if (hash(x, y) % 151 !== 0) continue;
      if (![0, 1, 2, 3].every((k) => cls[y * W + x + k] === 0 && cls[(y - 1) * W + x + k] === 0)) continue;
      for (const [dx, dy] of [
        [0, 0],
        [1, -1],
        [2, -1],
        [3, 0],
      ]) {
        const o = ((y + dy) * W + x + dx) * 4;
        d[o] = foam[0];
        d[o + 1] = foam[1];
        d[o + 2] = foam[2];
      }
    }
  ctx.putImageData(img, 0, 0);

  // Everything standing, back to front.
  const things: { y: number; draw: () => void }[] = [];
  for (const t of L.trees) things.push({ y: t.y, draw: () => drawSprite(ctx, t.kind, t.x, t.y) });
  for (const { spot, item } of L.placed) {
    things.push({
      y: spot.y,
      draw: () => {
        if (item.kind === "empty") {
          ctx.fillStyle = PX.ink;
          for (let k = -8; k <= 8; k += 2) {
            ctx.fillRect(spot.x + k, spot.y - 7, 1, 1);
            ctx.fillRect(spot.x + k, spot.y + 2, 1, 1);
          }
          for (let k = -7; k <= 2; k += 2) {
            ctx.fillRect(spot.x - 8, spot.y + k, 1, 1);
            ctx.fillRect(spot.x + 8, spot.y + k, 1, 1);
          }
          ctx.fillRect(spot.x - 2, spot.y - 3, 5, 1);
          ctx.fillRect(spot.x, spot.y - 5, 1, 5);
          return;
        }
        ctx.fillStyle = PX.dirt;
        ctx.fillRect(spot.x - 9, spot.y - 1, 19, 3);
        ctx.fillRect(spot.x - 8, spot.y - 2, 17, 5);
        drawSprite(ctx, item.kind === "site" ? "site" : item.type, spot.x, spot.y + 1);
      },
    });
  }
  const level = Math.min(3, Math.max(1, isl.hall_level));
  things.push({
    y: L.hall.y,
    draw: () => {
      ctx.fillStyle = PX.dirt;
      ctx.fillRect(L.hall.x - 14, L.hall.y - 2, 29, 5);
      drawSprite(ctx, `hall${level}`, L.hall.x, L.hall.y + 1);
    },
  });
  things.sort((a, b) => a.y - b.y);
  for (const t of things) t.draw();

  // The jetty and the ships tied up at it.
  drawSprite(ctx, "jetty", L.jetty.x, L.jetty.y + 9);
  fleets.forEach((f, i) => {
    const { x, y } = shipSpot(L, i);
    drawSprite(ctx, shipSprite(fleetFlagship(f)), x, y);
  });
}

const fleetFlagship = (f: OwnFleet) => flagshipOf(f.ships.map((s) => s.class));

/** Where the i-th docked fleet ties up: spaced for the biggest class (a ship of the line is 23 wide). */
export function shipSpot(L: Layout, i: number) {
  return { x: Math.min(W - 12, L.jetty.x + 16 + i * 24), y: Math.min(H - 2, L.jetty.y + 12 + (i % 2) * 3) };
}

const pct = (v: number, of: number) => `${(v / of) * 100}%`;
const tides = (n: number) => `${n} Tide${n === 1 ? "" : "s"}`;

export function IslandScene({
  isl,
  fleets,
  plot,
  selectedFleet,
  onPlot,
  onFleet,
}: {
  isl: OwnIsland;
  fleets: OwnFleet[]; // docked here
  plot: PlotSel | null;
  selectedFleet: number | null;
  onPlot: (p: PlotSel) => void;
  onFleet: (id: number) => void;
}) {
  const ref = useRef<HTMLCanvasElement>(null);
  const L = sceneLayout(isl);
  const sig = JSON.stringify([isl.id, isl.size, isl.terrain, isl.hall_level, isl.slots, isl.buildings, isl.projects, fleets.map(fleetFlagship)]);
  useEffect(() => {
    const ctx = ref.current?.getContext("2d");
    if (ctx) paint(ctx, isl, L, fleets);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sig]);

  const same = (a: PlotSel) => JSON.stringify(a) === JSON.stringify(plot);
  const hot = (key: string, sel: PlotSel, label: string, x: number, y: number, w: number, h: number) => (
    <button
      key={key}
      className={`hot${same(sel) ? " on" : ""}`}
      style={{ left: pct(x - w / 2, W), top: pct(y - h, H), width: pct(w, W), height: pct(h, H) }}
      aria-label={label}
      title={label}
      onClick={() => onPlot(sel)}
    />
  );
  const signs: { x: number; y: number; text: string }[] = [];
  for (const { spot, item } of L.placed) {
    if (item.kind === "site")
      signs.push({ x: spot.x, y: spot.y - 18, text: item.project.started ? tides(item.project.remaining) : "queued" });
    if (item.kind === "building" && item.upgrading)
      signs.push({
        x: spot.x,
        y: spot.y - 22,
        text: item.upgrading.started ? `↑ ${tides(item.upgrading.remaining)}` : "↑ queued",
      });
  }
  const hallUp = isl.projects.find((p) => p.kind === "hall_upgrade");
  if (hallUp) signs.push({ x: L.hall.x, y: L.hall.y - 30, text: hallUp.started ? `↑ ${tides(hallUp.remaining)}` : "↑ queued" });

  return (
    <div className="scene-wrap">
      <div className="scene-box">
        <canvas ref={ref} width={W} height={H} className="scene" aria-label={`${isl.name} from above`} />
        {L.placed.map(({ spot, item }) => {
          const sel: PlotSel =
            item.kind === "building"
              ? { kind: "building", id: item.id }
              : item.kind === "site"
                ? { kind: "site", id: item.id }
                : { kind: "empty", index: item.index };
          const label =
            item.kind === "building"
              ? `${title(item.type)}, level ${item.level}`
              : item.kind === "site"
                ? `${title(item.type)}, being built`
                : "Free plot: build here";
          return hot(`${item.kind}${item.kind === "empty" ? item.index : item.id}`, sel, label, spot.x, spot.y + 4, 22, 22);
        })}
        {hot("hall", { kind: "hall" }, `Governor's Hall, level ${isl.hall_level}`, L.hall.x, L.hall.y + 4, 30, 28)}
        {fleets.map((f, i) => {
          const { x, y } = shipSpot(L, i);
          const half = shipHalfWidth(fleetFlagship(f));
          return (
            <button
              key={f.id}
              className={`hot${f.id === selectedFleet ? " on" : ""}`}
              style={{ left: pct(x - half - 1, W), top: pct(y - 15, H), width: pct(half * 2 + 2, W), height: pct(16, H) }}
              aria-label={`${f.name}, in harbour`}
              title={f.name}
              onClick={() => onFleet(f.id)}
            />
          );
        })}
        {signs.map((s, i) => (
          <span key={i} className="sign" style={{ left: pct(s.x, W), top: pct(s.y, H) }}>
            {s.text}
          </span>
        ))}
      </div>
    </div>
  );
}
