// The island scene: your island drawn large, with a plot for every building slot.
// Tap the Hall, a building, a building site or a free plot to act on it in the panel;
// tap a ship in the harbour to select it. The coastline matches the sea chart's.

import type { KeyboardEvent } from "react";
import type { OwnFleet, OwnIsland, Project } from "./api";
import { COASTAL, PAL, islandShape, rng, shapePath, title } from "./art";
import { BuildingArt, Scaffold } from "./buildings";

export type PlotSel =
  | { kind: "hall" }
  | { kind: "building"; id: number }
  | { kind: "site"; id: number }
  | { kind: "empty"; index: number };

const W = 480;
const H = 340;
const CX = 240;
const CY = 150;
const R = 172; // island radius, horizontal
const SQ = 0.6; // vertical squash: we look at the island from a little above

interface Spot {
  x: number;
  y: number;
  outer: boolean;
}

type Item =
  | { kind: "building"; id: number; type: string; level: number; upgrading: Project | undefined }
  | { kind: "site"; id: number; type: string; project: Project }
  | { kind: "empty"; index: number };

/** Where the plots go: a staggered village grid inside the coastline, filled outward from
 * the Hall, so a small island's plots cluster round it and a big one's spread to the shore. */
export function layoutPlots(n: number, id: number): Spot[] {
  const shape = islandShape(id);
  const inside = (x: number, y: number, f: number) => {
    const u = (x - CX) / R;
    const v = (y - CY) / (R * SQ);
    return Math.hypot(u, v) <= f * shape.at(Math.atan2(v, u));
  };
  const cands: Spot[] = [];
  for (let row = -3; row <= 3; row++) {
    const y = CY + row * 28;
    const shift = row % 2 === 0 ? 0 : 27;
    for (let col = -5; col <= 5; col++) {
      const x = CX + col * 54 + shift;
      const hall = Math.abs(x - CX) < 50 && y > CY - 40 && y < CY + 22;
      if (hall) continue;
      // the pad's ends must be on land
      if (inside(x - 22, y, 0.88) && inside(x + 22, y, 0.88) && inside(x, y + 6, 0.88)) {
        cands.push({ x, y, outer: y > CY });
      }
    }
  }
  const d = (p: Spot) => Math.hypot(p.x - CX, (p.y - CY) * 1.5);
  cands.sort((p, q) => d(p) - d(q) || p.y - q.y || p.x - q.x);
  const spots = cands.slice(0, n);
  // Very many slots on a small coastline: put the rest on the beach, in a ring.
  for (let i = spots.length; i < n; i++) {
    const a = -Math.PI / 2 + ((i + 0.5) * 2 * Math.PI) / (n - cands.length + 1);
    const m = shape.at(a);
    spots.push({ x: CX + Math.cos(a) * R * 0.95 * m, y: CY + Math.sin(a) * R * SQ * 0.95 * m, outer: true });
  }
  return spots;
}

/** Match buildings, building sites and free plots to spots. Docks and yards take the shore. */
export function arrange(isl: OwnIsland): { spot: Spot; item: Item }[] {
  const [used, total] = isl.slots.split("/").map(Number);
  const items: Item[] = [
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
  const free = Math.max(0, (total || items.length) - Math.max(used || 0, items.length));
  for (let i = 0; i < free; i++) items.push({ kind: "empty", index: i });

  const spots = layoutPlots(items.length, isl.id);
  const open = spots.map((_, i) => i);
  const take = (pick: (i: number) => number) => {
    const best = open.reduce((a, b) => (pick(b) > pick(a) ? b : a));
    open.splice(open.indexOf(best), 1);
    return best;
  };
  const out: { spot: Spot; item: Item }[] = [];
  const coastal = (it: Item) => it.kind !== "empty" && COASTAL.has(it.type);
  // Coastal buildings first, onto the lowest (nearest the harbour) outer spots.
  for (const it of items.filter(coastal)) out.push({ item: it, spot: spots[take((i) => (spots[i].outer ? spots[i].y : -1e9))] });
  // Everything else in ring order.
  for (const it of items.filter((x) => !coastal(x))) out.push({ item: it, spot: spots[take((i) => -i)] });
  return out;
}

function Ship({ x, y, s, flag, selected }: { x: number; y: number; s: number; flag: string; selected: boolean }) {
  return (
    <g transform={`translate(${x},${y})`}>
      {selected && <ellipse cx={0} cy={s * 0.4} rx={s * 1.6} ry={s * 0.6} fill="rgba(255,220,120,0.6)" />}
      <ellipse cx={-s * 0.2} cy={s * 0.5} rx={s * 1.2} ry={s * 0.22} fill={PAL.foam} />
      <path
        d={`M${-s},0 L${s},${-s * 0.05} Q${s * 0.85},${s * 0.5} ${s * 0.45},${s * 0.5} L${-s * 0.6},${s * 0.5} Q${-s * 0.95},${s * 0.35} ${-s},0 Z`}
        fill={PAL.wood}
        stroke={PAL.woodDark}
        strokeWidth={1.2}
      />
      <line x1={0} y1={0} x2={0} y2={-s * 1.65} stroke={PAL.woodDark} strokeWidth={1.2} />
      <path
        d={`M${-s * 0.62},${-s * 1.38} Q${s * 0.05},${-s * 1.18} ${s * 0.62},${-s * 1.38} Q${s * 0.8},${-s * 0.8} ${s * 0.62},${-s * 0.25} Q0,${-s * 0.12} ${-s * 0.62},${-s * 0.25} Q${-s * 0.4},${-s * 0.8} ${-s * 0.62},${-s * 1.38} Z`}
        fill={PAL.sail}
        stroke="#b9a77f"
        strokeWidth={0.8}
      />
      <path d={`M0,${-s * 1.65} L${s * 0.75},${-s * 1.52} L0,${-s * 1.38} Z`} fill={flag} />
    </g>
  );
}

const pressable = (fn: () => void) => ({
  role: "button",
  tabIndex: 0,
  onClick: fn,
  onKeyDown: (e: KeyboardEvent) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      fn();
    }
  },
});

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
  const shape = islandShape(isl.id);
  const placed = arrange(isl);
  const hallUp = isl.projects.find((p) => p.kind === "hall_upgrade");
  const cliffs = isl.terrain === "cliffs";

  // Waves and shoreline trees, seeded so they never jump around.
  const r = rng(isl.id * 7 + 3);
  const waves = Array.from({ length: 26 }, () => [r() * W, r() * H, 4 + r() * 5] as const).filter(
    ([x, y]) => ((x - CX) / (R * 1.25)) ** 2 + ((y - CY) / (R * SQ * 1.3)) ** 2 > 1,
  );
  const trees: [number, number][] = [];
  for (let i = 0; i < 40 && trees.length < 14; i++) {
    const a = r() * Math.PI * 2;
    const f = 0.86 + r() * 0.06;
    const m = shape.at(a);
    const p: [number, number] = [CX + Math.cos(a) * R * f * m, CY + Math.sin(a) * R * SQ * f * m];
    const clear = placed.every(({ spot }) => Math.hypot(spot.x - p[0], (spot.y - p[1]) * 1.6) > 34);
    const nearHall = Math.hypot(p[0] - CX, (p[1] - CY) * 1.6) < 40;
    if (clear && !nearHall && Math.sin(a) < 0.6) trees.push(p);
  }

  const jetty = { x: CX + R * 0.42, y: CY + R * SQ * 0.92 };
  const isSel = (k: PlotSel) => JSON.stringify(k) === JSON.stringify(plot);

  const layers: { y: number; node: JSX.Element }[] = [];
  for (const [i, t] of trees.entries())
    layers.push({
      y: t[1],
      node: (
        <g key={`t${i}`} transform={`translate(${t[0]},${t[1]})`}>
          <rect x={-1.5} y={-7} width={3} height={7} fill={PAL.trunk} />
          <circle cx={0} cy={-13} r={8} fill={PAL.tree} stroke={PAL.ink} strokeWidth={0.7} />
          <circle cx={-3} cy={-16} r={3.4} fill={PAL.treeLight} />
        </g>
      ),
    });

  for (const { spot, item } of placed) {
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
          ? `${title(item.type)} under construction`
          : "Free plot: build here";
    const selected = isSel(sel);
    layers.push({
      y: spot.y,
      node: (
        <g
          key={`${item.kind}${item.kind === "empty" ? item.index : item.id}`}
          className={`plot plot-${item.kind}${selected ? " plot-selected" : ""}`}
          transform={`translate(${spot.x.toFixed(1)},${spot.y.toFixed(1)})`}
          aria-label={label}
          {...pressable(() => onPlot(sel))}
        >
          <title>{label}</title>
          <rect x={-26} y={-46} width={52} height={56} fill="transparent" />
          <ellipse
            rx={23}
            ry={8.5}
            fill={item.kind === "empty" ? "rgba(255,255,255,0.22)" : "#c9a46a"}
            stroke={item.kind === "empty" ? "rgba(255,255,255,0.85)" : "#a88250"}
            strokeWidth={1.2}
            strokeDasharray={item.kind === "empty" ? "4 3" : undefined}
          />
          {selected && <ellipse rx={27} ry={11} fill="none" stroke={PAL.gold} strokeWidth={2.6} className="pulse" />}
          {item.kind === "building" && <BuildingArt type={item.type} level={item.level} />}
          {item.kind === "site" && <Scaffold />}
          {item.kind === "empty" && (
            <g className="plus">
              <circle cx={0} cy={-2} r={7} fill="rgba(255,255,255,0.85)" stroke={PAL.ink} strokeWidth={0.8} />
              <path d="M-3.5,-2 h7 M0,-5.5 v7" stroke={PAL.ink} strokeWidth={1.6} strokeLinecap="round" />
            </g>
          )}
          {item.kind === "building" && item.level > 1 && (
            <g>
              {Array.from({ length: item.level }, (_, k) => (
                <circle key={k} cx={(k - (item.level - 1) / 2) * 5} cy={6} r={1.9} fill={PAL.gold} stroke={PAL.goldDark} strokeWidth={0.6} />
              ))}
            </g>
          )}
          {(item.kind === "site" || (item.kind === "building" && item.upgrading)) && (
            <Sign
              text={
                item.kind === "site"
                  ? item.project.started
                    ? tides(item.project.remaining)
                    : "queued"
                  : item.upgrading!.started
                    ? `↑ ${tides(item.upgrading!.remaining)}`
                    : "↑ queued"
              }
            />
          )}
        </g>
      ),
    });
  }

  layers.push({
    y: CY + 6,
    node: (
      <g
        key="hall"
        className={`plot plot-hall${isSel({ kind: "hall" }) ? " plot-selected" : ""}`}
        transform={`translate(${CX},${CY + 6})`}
        aria-label={`Governor's Hall, level ${isl.hall_level}`}
        {...pressable(() => onPlot({ kind: "hall" }))}
      >
        <title>Governor's Hall, level {isl.hall_level}</title>
        <rect x={-30} y={-58} width={60} height={66} fill="transparent" />
        <ellipse rx={30} ry={10} fill="#d8b77e" stroke="#a88250" strokeWidth={1.2} />
        {isSel({ kind: "hall" }) && <ellipse rx={34} ry={13} fill="none" stroke={PAL.gold} strokeWidth={2.6} className="pulse" />}
        <BuildingArt type="hall" level={isl.hall_level} />
        {hallUp && <Sign text={hallUp.started ? `↑ ${tides(hallUp.remaining)}` : "↑ queued"} />}
      </g>
    ),
  });

  fleets.forEach((f, i) => {
    const x = jetty.x + 34 + i * 40;
    const y = jetty.y + 26 + (i % 2) * 8;
    layers.push({
      y: y + 100, // ships always in front of the land
      node: (
        <g key={`f${f.id}`} className="ship" aria-label={`${f.name}, in harbour`} {...pressable(() => onFleet(f.id))}>
          <title>{f.name}</title>
          <rect x={x - 22} y={y - 34} width={44} height={46} fill="transparent" />
          <Ship x={x} y={y} s={15} flag={PAL.gold} selected={f.id === selectedFleet} />
        </g>
      ),
    });
  });
  layers.sort((a, b) => a.y - b.y);

  return (
    <svg className="scene" viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="xMidYMid meet" aria-label={`${isl.name} from above`}>
      <defs>
        <radialGradient id="scene-sea" cx="50%" cy="45%" r="70%">
          <stop offset="0%" stopColor={PAL.seaLight} />
          <stop offset="100%" stopColor={PAL.seaDeep} />
        </radialGradient>
        <radialGradient id="scene-land" cx="45%" cy="35%" r="70%">
          <stop offset="0%" stopColor="#ffffff" stopOpacity={0.18} />
          <stop offset="100%" stopColor="#000000" stopOpacity={0.08} />
        </radialGradient>
      </defs>
      <rect x={-200} y={-200} width={W + 400} height={H + 400} fill="url(#scene-sea)" />
      <g stroke={PAL.wave} strokeWidth={1.6} fill="none" strokeLinecap="round">
        {waves.map(([x, y, l], i) => (
          <path key={i} d={`M${x - l},${y} q${l / 2},-3 ${l},0 q${l / 2},-3 ${l},0`} />
        ))}
      </g>
      <path d={shapePath(shape, CX, CY + 4, R * 1.16, R * SQ * 1.22)} fill={PAL.shallows} />
      <path d={shapePath(shape, CX, CY, R, R * SQ)} fill={PAL.sand} stroke={PAL.sandEdge} strokeWidth={1.5} />
      {cliffs && <path d={shapePath(shape, CX, CY, R * 0.92, R * SQ * 0.92)} fill={PAL.rock} stroke={PAL.rockDark} strokeWidth={1.5} />}
      <path
        d={shapePath(shape, CX, CY - (cliffs ? 4 : 0), R * (cliffs ? 0.84 : 0.88), R * SQ * (cliffs ? 0.84 : 0.88))}
        fill={PAL.grass[isl.terrain] ?? PAL.grass.flat}
      />
      <path d={shapePath(shape, CX, CY, R * 0.88, R * SQ * 0.88)} fill="url(#scene-land)" />
      {isl.terrain === "hilly" && (
        <g fill={PAL.grassDark.hilly} opacity={0.6}>
          <ellipse cx={CX - R * 0.5} cy={CY - R * SQ * 0.5} rx={30} ry={12} />
          <ellipse cx={CX + R * 0.45} cy={CY - R * SQ * 0.55} rx={24} ry={10} />
        </g>
      )}
      {/* a jetty where ships tie up */}
      <g>
        <rect x={jetty.x - 5} y={jetty.y - 6} width={10} height={36} fill={PAL.wood} stroke={PAL.woodDark} strokeWidth={1} />
        {[0, 8, 16, 24].map((d) => (
          <line key={d} x1={jetty.x - 5} y1={jetty.y + d} x2={jetty.x + 5} y2={jetty.y + d} stroke={PAL.woodDark} strokeWidth={0.6} />
        ))}
      </g>
      {layers.map((l) => l.node)}
    </svg>
  );
}

const tides = (n: number) => `${n} Tide${n === 1 ? "" : "s"}`;

function Sign({ text }: { text: string }) {
  const w = Math.max(18, text.length * 5.2 + 6);
  return (
    <g transform="translate(0,-30)">
      <rect x={-w / 2} y={-7} width={w} height={11} rx={2} fill={PAL.parchment} stroke={PAL.ink} strokeWidth={0.8} />
      <text x={0} y={1.5} fontSize={7.5} textAnchor="middle" fill={PAL.ink} fontWeight={700}>
        {text}
      </text>
    </g>
  );
}
