// Little SVG drawings of every building, drawn around a base point at (0, 0) and rising
// up to about 40 units. Original, procedural art: shapes and the shared palette only.

import type { ReactNode } from "react";
import { PAL } from "./art";

const S = { stroke: PAL.ink, strokeWidth: 0.9, strokeLinejoin: "round" as const };

function House({
  x = 0,
  y = 0,
  w = 22,
  h = 13,
  wall = PAL.wall,
  roof = PAL.roofRed,
  door = true,
  window: win = true,
}: {
  x?: number;
  y?: number;
  w?: number;
  h?: number;
  wall?: string;
  roof?: string;
  door?: boolean;
  window?: boolean;
}) {
  return (
    <g transform={`translate(${x},${y})`}>
      <rect x={-w / 2} y={-h} width={w} height={h} fill={wall} {...S} />
      <rect x={w / 2 - w * 0.22} y={-h} width={w * 0.22} height={h} fill="rgba(0,0,0,0.12)" />
      <polygon points={`${-w / 2 - 3},${-h + 0.5} 0,${-h - h * 0.85} ${w / 2 + 3},${-h + 0.5}`} fill={roof} {...S} />
      {door && <rect x={-2.4} y={-7} width={4.8} height={7} fill={PAL.woodDark} />}
      {win && w > 16 && <rect x={-w / 2 + 3} y={-h + 3.5} width={4} height={4} fill="#7fb7d6" stroke={PAL.ink} strokeWidth={0.5} />}
    </g>
  );
}

function Tree({ x, y, s = 1, pine = false }: { x: number; y: number; s?: number; pine?: boolean }) {
  if (pine)
    return (
      <g transform={`translate(${x},${y}) scale(${s})`}>
        <rect x={-1} y={-4} width={2} height={4} fill={PAL.trunk} />
        <polygon points="-7,-4 0,-22 7,-4" fill={PAL.tree} {...S} />
        <polygon points="-4,-12 0,-22 3,-13" fill={PAL.treeLight} />
      </g>
    );
  return (
    <g transform={`translate(${x},${y}) scale(${s})`}>
      <rect x={-1.2} y={-6} width={2.4} height={6} fill={PAL.trunk} />
      <circle cx={0} cy={-12} r={7.5} fill={PAL.tree} {...S} />
      <circle cx={-2.5} cy={-14.5} r={3.2} fill={PAL.treeLight} />
    </g>
  );
}

function Field({ rows, color }: { rows: string; color: string }) {
  return (
    <g>
      <polygon points="-20,0 -12,-14 20,-14 12,0" fill={color} {...S} />
      {[0.2, 0.4, 0.6, 0.8].map((t) => (
        <line key={t} x1={-20 + 8 * t} y1={-14 * t} x2={12 + 8 * t} y2={-14 * t} stroke={rows} strokeWidth={1.6} />
      ))}
    </g>
  );
}

function Chimney({ x, y, h = 12, smoke = true }: { x: number; y: number; h?: number; smoke?: boolean }) {
  return (
    <g>
      <rect x={x - 2.5} y={y - h} width={5} height={h} fill={PAL.stoneDark} {...S} />
      {smoke && (
        <g fill="rgba(235,235,235,0.85)">
          <circle cx={x + 1} cy={y - h - 4} r={3} />
          <circle cx={x + 4} cy={y - h - 9} r={3.6} />
          <circle cx={x + 8} cy={y - h - 15} r={4} />
        </g>
      )}
    </g>
  );
}

function Gear({ x, y, r }: { x: number; y: number; r: number }) {
  return (
    <g>
      <circle cx={x} cy={y} r={r} fill="none" stroke={PAL.stoneDark} strokeWidth={r * 0.55} strokeDasharray={`${r * 0.5} ${r * 0.4}`} />
      <circle cx={x} cy={y} r={r * 0.7} fill={PAL.stone} {...S} />
      <circle cx={x} cy={y} r={r * 0.22} fill={PAL.ink} />
    </g>
  );
}

function Crate({ x, y, s = 6 }: { x: number; y: number; s?: number }) {
  return (
    <g>
      <rect x={x - s / 2} y={y - s} width={s} height={s} fill="#c48e4e" {...S} />
      <line x1={x - s / 2} y1={y - s} x2={x + s / 2} y2={y} stroke={PAL.woodDark} strokeWidth={0.7} />
    </g>
  );
}

function Banner({ x, y, h, color }: { x: number; y: number; h: number; color: string }) {
  return (
    <g>
      <line x1={x} y1={y} x2={x} y2={y - h} stroke={PAL.woodDark} strokeWidth={1.4} />
      <path d={`M${x},${y - h} q6,1 11,3 l-11,5 z`} fill={color} {...S} />
    </g>
  );
}

const ART: Record<string, (level: number) => ReactNode> = {
  housing: () => (
    <>
      <House x={-8} y={-2} w={17} h={11} roof={PAL.roofRed} />
      <House x={9} y={2} w={16} h={10} roof={PAL.roofBlue} />
    </>
  ),
  farm: () => (
    <>
      <Field rows="#c99a2e" color="#e9c75a" />
      <House x={13} y={1} w={12} h={9} wall="#c4553a" roof={PAL.roofBrown} window={false} />
    </>
  ),
  fishery: () => (
    <>
      <House x={-6} y={0} w={16} h={10} wall="#c99a62" roof={PAL.roofBrown} />
      <line x1={8} y1={0} x2={8} y2={-16} stroke={PAL.woodDark} strokeWidth={1.4} />
      <line x1={19} y1={0} x2={19} y2={-16} stroke={PAL.woodDark} strokeWidth={1.4} />
      <path d="M8,-15 Q13.5,-5 19,-15" fill="none" stroke={PAL.ink} strokeWidth={0.8} strokeDasharray="1.5 1.5" />
      <path d="M10,-6 l4,-2 l0,4 z M14,-9 l3,1.5 l-3,1.5z" fill="#8fb4c8" />
    </>
  ),
  lumber_camp: () => (
    <>
      <Tree x={-12} y={-2} pine />
      <Tree x={-2} y={-5} s={0.85} pine />
      <g>
        {[
          [8, -2],
          [14, -2],
          [11, -7],
        ].map(([x, y], i) => (
          <circle key={i} cx={x} cy={y} r={3.3} fill="#c48e4e" stroke={PAL.woodDark} strokeWidth={0.9} />
        ))}
      </g>
    </>
  ),
  quarry: () => (
    <>
      <polygon points="-18,0 -12,-14 -2,-18 6,-10 4,0" fill={PAL.stone} {...S} />
      <polygon points="2,0 8,-11 16,-8 19,0" fill={PAL.stoneDark} {...S} />
      <polygon points="-8,-4 -4,-10 1,-6 -2,-2" fill="#e2ded6" />
    </>
  ),
  mine: () => (
    <>
      <path d="M-20,0 Q-12,-24 4,-22 Q18,-18 20,0 Z" fill="#8a6a46" {...S} />
      <path d="M-6,0 L-6,-9 Q0,-15 6,-9 L6,0 Z" fill="#2b2118" />
      <rect x={-7} y={-11} width={14} height={2.2} fill={PAL.wood} />
      <rect x={9} y={-6} width={9} height={5} fill={PAL.stoneDark} {...S} />
      <circle cx={11} cy={0} r={1.6} fill={PAL.ink} />
      <circle cx={16} cy={0} r={1.6} fill={PAL.ink} />
    </>
  ),
  hemp_field: () => <Field rows="#4f7f2c" color="#8cc25a" />,
  resin_tapper: () => (
    <>
      <Tree x={-9} y={-1} pine />
      <Tree x={8} y={-3} s={0.9} pine />
      <rect x={-12} y={-6} width={4} height={4} fill="#d9a441" {...S} />
      <rect x={5} y={-7} width={4} height={4} fill="#d9a441" {...S} />
    </>
  ),
  spice_grove: () => (
    <>
      {[
        [-12, -2, "#d9622b"],
        [0, -5, "#c23b48"],
        [12, -1, "#e0a02a"],
      ].map(([x, y, c], i) => (
        <g key={i}>
          <circle cx={x as number} cy={(y as number) - 6} r={7} fill={PAL.tree} {...S} />
          {[0, 1, 2, 3].map((k) => (
            <circle key={k} cx={(x as number) - 3 + (k % 2) * 6} cy={(y as number) - 9 + Math.floor(k / 2) * 5} r={1.4} fill={c as string} />
          ))}
        </g>
      ))}
    </>
  ),
  sawmill: () => (
    <>
      <House x={-4} y={0} w={22} h={13} wall="#c99a62" roof={PAL.roofBrown} />
      <Gear x={13} y={-9} r={6.5} />
      <rect x={-20} y={-4} width={8} height={4} fill="#e0b77a" {...S} />
    </>
  ),
  weavery: () => (
    <>
      <House x={-3} y={0} w={22} h={13} roof={PAL.roofBlue} />
      <line x1={10} y1={-18} x2={22} y2={-18} stroke={PAL.woodDark} strokeWidth={1.2} />
      <path d="M12,-18 v12 q3,-2 4,0 v-12 z" fill="#8e5bb0" {...S} />
      <path d="M17,-18 v10 q2,-1.5 4,0 v-10 z" fill="#e8d9a8" {...S} />
    </>
  ),
  smelter: () => (
    <>
      <House x={-3} y={0} w={22} h={13} wall={PAL.stone} roof={PAL.stoneDark} door={false} window={false} />
      <rect x={-7} y={-7} width={8} height={6} rx={2} fill="#ff9a3c" stroke={PAL.ink} strokeWidth={0.6} />
      <Chimney x={11} y={-12} h={10} />
    </>
  ),
  workshop: () => (
    <>
      <House x={-3} y={0} w={22} h={13} wall="#e8d3a6" roof={PAL.roofRed} />
      <Gear x={13} y={-20} r={5} />
    </>
  ),
  armory: () => (
    <>
      <House x={-2} y={0} w={24} h={14} wall={PAL.stone} roof="#5b6470" />
      <g stroke="#dfe4ea" strokeWidth={1.8} strokeLinecap="round">
        <line x1={-7} y1={-27} x2={3} y2={-17} />
        <line x1={3} y1={-27} x2={-7} y2={-17} />
      </g>
    </>
  ),
  foundry: () => (
    <>
      <House x={-5} y={0} w={24} h={15} wall={PAL.stone} roof={PAL.stoneDark} window={false} />
      <Chimney x={4} y={-15} h={12} />
      <rect x={8} y={-6} width={13} height={4} rx={2} fill="#2f2f33" {...S} />
      <circle cx={11} cy={-1.5} r={2.6} fill={PAL.woodDark} />
    </>
  ),
  harbor: () => (
    <>
      <rect x={-22} y={-6} width={44} height={6} fill={PAL.wood} {...S} />
      {[-18, -8, 2, 12].map((x) => (
        <line key={x} x1={x} y1={-6} x2={x} y2={0} stroke={PAL.woodDark} strokeWidth={0.6} />
      ))}
      <path d="M-14,-6 v-18 h14" fill="none" stroke={PAL.woodDark} strokeWidth={1.8} />
      <line x1={-1} y1={-24} x2={-1} y2={-14} stroke={PAL.ink} strokeWidth={0.6} />
      <Crate x={-1} y={-8} s={6} />
      <Crate x={10} y={-6} s={5} />
    </>
  ),
  shipyard: () => (
    <>
      <polygon points="-22,0 -16,-4 22,-4 22,0" fill={PAL.wood} {...S} />
      <path d="M-16,-6 Q-12,-18 0,-18 L16,-18 Q18,-10 12,-6 Z" fill="#c99a62" {...S} />
      {[-8, -2, 4, 10].map((x) => (
        <line key={x} x1={x} y1={-18} x2={x} y2={-6} stroke={PAL.woodDark} strokeWidth={1} />
      ))}
      <line x1={2} y1={-18} x2={2} y2={-34} stroke={PAL.woodDark} strokeWidth={1.4} />
    </>
  ),
  warehouse: () => (
    <>
      <House x={-3} y={0} w={30} h={14} wall="#b9824a" roof={PAL.roofRed} window={false} />
      <rect x={-8} y={-11} width={10} height={11} fill={PAL.woodDark} />
      <Crate x={16} y={0} s={6} />
      <Crate x={19} y={-6} s={5} />
    </>
  ),
  market: () => (
    <>
      {[
        [-10, "#c4553a"],
        [10, "#3f6f9a"],
      ].map(([x, c]) => (
        <g key={x as number} transform={`translate(${x},0)`}>
          <rect x={-8} y={-8} width={16} height={8} fill="#e8d3a6" {...S} />
          <path d="M-10,-8 L-8,-16 L8,-16 L10,-8 Z" fill="#ffffff" {...S} />
          {[-6, -1, 4].map((sx) => (
            <path key={sx} d={`M${sx},-16 L${sx + 2.5},-16 L${sx + 3.6},-8 L${sx - 1},-8 Z`} fill={c as string} />
          ))}
          <circle cx={-3} cy={-5} r={1.8} fill="#e0a02a" />
          <circle cx={2} cy={-5} r={1.8} fill="#7fb04a" />
        </g>
      ))}
    </>
  ),
  counting_house: () => (
    <>
      <rect x={-14} y={-14} width={28} height={14} fill={PAL.wall} {...S} />
      <polygon points="-17,-14 0,-24 17,-14" fill={PAL.stone} {...S} />
      {[-10, -4, 4, 10].map((x) => (
        <rect key={x} x={x - 1.3} y={-13} width={2.6} height={13} fill={PAL.wallShade} />
      ))}
      <circle cx={0} cy={-31} r={6} fill={PAL.gold} stroke={PAL.goldDark} strokeWidth={1.2} />
      <text x={0} y={-28.5} fontSize={7} textAnchor="middle" fill={PAL.goldDark} fontWeight={700}>
        $
      </text>
    </>
  ),
  barracks: () => (
    <>
      <House x={-2} y={0} w={32} h={11} wall="#d8c49a" roof="#6d5a8a" />
      <Banner x={15} y={-10} h={20} color={PAL.enemy} />
    </>
  ),
  fort: () => (
    <>
      <rect x={-20} y={-12} width={40} height={12} fill={PAL.stone} {...S} />
      {[-20, -12, -4, 4, 12].map((x) => (
        <rect key={x} x={x} y={-15} width={5} height={3.5} fill={PAL.stone} {...S} />
      ))}
      <rect x={-6} y={-26} width={12} height={20} fill={PAL.stone} {...S} />
      {[-6, -1.5, 3].map((x) => (
        <rect key={x} x={x} y={-29} width={3} height={3} fill={PAL.stone} {...S} />
      ))}
      <path d="M-3,0 v-6 q3,-3 6,0 v6 z" fill={PAL.woodDark} />
      <Banner x={0} y={-29} h={10} color={PAL.gold} />
    </>
  ),
  watchtower: () => (
    <>
      <path d="M-7,0 L-4,-28 M7,0 L4,-28 M-6,-10 L6,-18 M6,-10 L-6,-18" stroke={PAL.woodDark} strokeWidth={1.6} fill="none" />
      <rect x={-8} y={-32} width={16} height={5} fill={PAL.wood} {...S} />
      <polygon points="-9,-32 0,-41 9,-32" fill={PAL.roofRed} {...S} />
      <circle cx={0} cy={-29.5} r={1.4} fill={PAL.gold} />
    </>
  ),
};

/** The Governor's Hall grows with its level. */
function Hall({ level }: { level: number }) {
  return (
    <g>
      {level >= 2 && <House x={-17} y={2} w={14} h={12} roof={PAL.roofBlue} door={false} />}
      {level >= 2 && <House x={17} y={2} w={14} h={12} roof={PAL.roofBlue} door={false} />}
      <rect x={-14} y={-20} width={28} height={20} fill={PAL.wall} {...S} />
      <rect x={6} y={-20} width={8} height={20} fill="rgba(0,0,0,0.1)" />
      <polygon points="-18,-19.5 0,-34 18,-19.5" fill={PAL.roofRed} {...S} />
      <path d="M-4,0 v-9 q4,-4 8,0 v9 z" fill={PAL.woodDark} />
      <rect x={-11} y={-16} width={5} height={5} fill="#7fb7d6" stroke={PAL.ink} strokeWidth={0.5} />
      <rect x={6} y={-16} width={5} height={5} fill="#7fb7d6" stroke={PAL.ink} strokeWidth={0.5} />
      {level >= 3 && (
        <>
          <rect x={-5} y={-46} width={10} height={14} fill={PAL.wall} {...S} />
          <path d="M-7,-46 Q0,-56 7,-46 Z" fill={PAL.gold} {...S} />
        </>
      )}
      <Banner x={0} y={level >= 3 ? -54 : -34} h={12} color={PAL.gold} />
    </g>
  );
}

export function BuildingArt({ type, level = 1 }: { type: string; level?: number }) {
  if (type === "hall") return <Hall level={level} />;
  const art = ART[type];
  return <g>{art ? art(level) : <House />}</g>;
}

/** Scaffolding for a building that is going up. */
export function Scaffold() {
  return (
    <g stroke={PAL.wood} strokeWidth={1.4} fill="none">
      <rect x={-13} y={-20} width={26} height={20} strokeDasharray="0" />
      <line x1={-13} y1={-10} x2={13} y2={-10} />
      <line x1={-13} y1={0} x2={13} y2={-20} />
      <line x1={-13} y1={-20} x2={13} y2={0} />
      <rect x={-15} y={-4} width={9} height={4} fill="#e0b77a" stroke={PAL.ink} strokeWidth={0.6} />
    </g>
  );
}

/** A small framed drawing of a building, for menus. */
export function BuildingIcon({ type, size = 48 }: { type: string; size?: number }) {
  return (
    <svg viewBox="-26 -44 52 50" width={size} height={size * (50 / 52)} aria-hidden="true">
      <ellipse cx={0} cy={0} rx={23} ry={5} fill="#c9a46a" />
      <BuildingArt type={type} />
    </svg>
  );
}
