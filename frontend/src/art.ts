// Procedural art shared by the sea chart (canvas) and the island scene (SVG).
// Everything is drawn from code and seeded by ids, so an island looks the same every time
// and in both views. No image assets.

/** The painted palette. One theme: a sunny sea chart on parchment and wood. */
export const PAL = {
  seaDeep: "#2c7ba0",
  seaLight: "#4fb0cf",
  shallows: "rgba(150, 228, 222, 0.75)",
  foam: "rgba(255, 255, 255, 0.55)",
  wave: "rgba(255, 255, 255, 0.32)",
  storm: "#26323b",
  stormCloud: "rgba(70, 84, 96, 0.85)",
  sand: "#efd89c",
  sandEdge: "#d9bb73",
  grass: { flat: "#86b84e", hilly: "#77a446", cliffs: "#8aa65a" } as Record<string, string>,
  grassDark: { flat: "#5f8f36", hilly: "#557f31", cliffs: "#607a3b" } as Record<string, string>,
  rock: "#9b8c74",
  rockDark: "#6d604d",
  tree: "#3f7a32",
  treeLight: "#5c9a45",
  trunk: "#6b4423",
  wall: "#f3e6c8",
  wallShade: "#d9c7a0",
  roofRed: "#c4553a",
  roofBlue: "#3f6f9a",
  roofBrown: "#8a5a32",
  wood: "#9a6638",
  woodDark: "#5e3a1c",
  stone: "#b7b1a5",
  stoneDark: "#857f74",
  gold: "#f2c14e",
  goldDark: "#a8741a",
  ink: "#3a2a18",
  enemy: "#b8322a",
  sail: "#fbf3dc",
  parchment: "#f6e7c1",
};

/** A stable flag colour per captain, so rivals are told apart. */
export function ownerColor(id: number): string {
  const hue = (id * 137.508) % 360;
  return `hsl(${hue.toFixed(0)} 60% 48%)`;
}

/** Small deterministic PRNG (mulberry32). */
export function rng(seed: number): () => number {
  let a = (seed * 2654435761) >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** Relative island radius by size, as a fraction of a hex's size. */
export const SIZE_RADIUS: Record<string, number> = { islet: 0.48, small: 0.62, medium: 0.76, large: 0.9 };

export interface Shape {
  /** Radius multiplier at angle a (radians), around 1. */
  at: (a: number) => number;
}

/** The coastline of an island: a wobbly circle, seeded by its id. */
export function islandShape(id: number): Shape {
  const r = rng(id + 17);
  const waves = [2, 3, 4, 5].map((k) => ({ k, amp: (0.16 / k) * (0.5 + r()), phase: r() * Math.PI * 2 }));
  return {
    at: (a) => 1 + waves.reduce((s, w) => s + w.amp * Math.sin(w.k * a + w.phase), 0),
  };
}

/** A smooth closed SVG path through points around a shape (usable by canvas via Path2D). */
export function shapePath(shape: Shape, cx: number, cy: number, rx: number, ry: number, n = 32): string {
  const pts: [number, number][] = [];
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2;
    const m = shape.at(a);
    pts.push([cx + Math.cos(a) * rx * m, cy + Math.sin(a) * ry * m]);
  }
  const mid = (p: [number, number], q: [number, number]) => [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2];
  const f = (v: number) => v.toFixed(2);
  const start = mid(pts[n - 1], pts[0]);
  let d = `M${f(start[0])},${f(start[1])}`;
  for (let i = 0; i < n; i++) {
    const p = pts[i];
    const m = mid(p, pts[(i + 1) % n]);
    d += ` Q${f(p[0])},${f(p[1])} ${f(m[0])},${f(m[1])}`;
  }
  return d + " Z";
}

/** Draw a little sailing ship centred on (x, y), s ≈ half its length. */
export function drawShip(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  s: number,
  opts: { flag: string; dark?: boolean; facing?: 1 | -1; glow?: boolean },
) {
  const dir = opts.facing ?? 1;
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(dir, 1);
  if (opts.glow) {
    ctx.beginPath();
    ctx.ellipse(0, s * 0.35, s * 1.5, s * 0.6, 0, 0, Math.PI * 2);
    ctx.fillStyle = "rgba(255, 220, 120, 0.55)";
    ctx.fill();
  }
  // wake
  ctx.beginPath();
  ctx.ellipse(-s * 0.2, s * 0.5, s * 1.15, s * 0.22, 0, 0, Math.PI * 2);
  ctx.fillStyle = PAL.foam;
  ctx.fill();
  // hull
  ctx.beginPath();
  ctx.moveTo(-s, 0);
  ctx.lineTo(s, -s * 0.05);
  ctx.quadraticCurveTo(s * 0.85, s * 0.5, s * 0.45, s * 0.5);
  ctx.lineTo(-s * 0.6, s * 0.5);
  ctx.quadraticCurveTo(-s * 0.95, s * 0.35, -s, 0);
  ctx.closePath();
  ctx.fillStyle = opts.dark ? "#3a3634" : PAL.wood;
  ctx.fill();
  ctx.lineWidth = Math.max(0.6, s * 0.1);
  ctx.strokeStyle = opts.dark ? "#1c1a19" : PAL.woodDark;
  ctx.stroke();
  // mast
  ctx.beginPath();
  ctx.moveTo(0, 0);
  ctx.lineTo(0, -s * 1.65);
  ctx.stroke();
  // sail, bellied with the wind
  ctx.beginPath();
  ctx.moveTo(-s * 0.62, -s * 1.38);
  ctx.quadraticCurveTo(s * 0.05, -s * 1.18, s * 0.62, -s * 1.38);
  ctx.quadraticCurveTo(s * 0.8, -s * 0.8, s * 0.62, -s * 0.25);
  ctx.quadraticCurveTo(0, -s * 0.12, -s * 0.62, -s * 0.25);
  ctx.quadraticCurveTo(-s * 0.4, -s * 0.8, -s * 0.62, -s * 1.38);
  ctx.closePath();
  ctx.fillStyle = opts.dark ? "#77736d" : PAL.sail;
  ctx.fill();
  ctx.lineWidth = Math.max(0.4, s * 0.06);
  ctx.strokeStyle = opts.dark ? "#2a2826" : "#b9a77f";
  ctx.stroke();
  // pennant
  ctx.beginPath();
  ctx.moveTo(0, -s * 1.65);
  ctx.lineTo(s * 0.75, -s * 1.52);
  ctx.lineTo(0, -s * 1.38);
  ctx.closePath();
  ctx.fillStyle = opts.flag;
  ctx.fill();
  ctx.restore();
}

/** Which building types sit by the water in the island scene. */
export const COASTAL = new Set(["harbor", "shipyard", "fishery"]);

export const nice = (s: string) => s.replace(/_/g, " ");
export const title = (s: string) => nice(s).replace(/\b\w/g, (c) => c.toUpperCase());
