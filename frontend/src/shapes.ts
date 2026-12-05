// Island coastlines, seeded by island id. One shape serves the sea chart and the island
// scene, so an island is recognisable in both. A shape is a field over the plane: below 1
// is land, and the value keeps rising out to sea, so the same field gives beaches (just
// under 1) and shallows (just over 1).
//
// Shapes are unions of a few wobbly ellipse "lobes", sometimes with a bay cut out of them:
// round, long ridges, crescents, twins joined by an isthmus, many-armed, and coves.

export type ShapeKind = "round" | "long" | "crescent" | "twin" | "arms" | "cove";

export interface IslandShape {
  kind: ShapeKind;
  /** < 1 on land; ~1 at the waterline; larger further out. Units: about ±1.2 across. */
  field: (u: number, v: number) => number;
  /** Half-extents of the land, in the same units. */
  ex: number;
  ey: number;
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

/** How big each size of island is drawn, in hex units (a hex is about 1.7 across). */
export const SIZE_SCALE: Record<string, number> = { islet: 0.34, small: 0.46, medium: 0.6, large: 0.76, huge: 0.98 };

interface Lobe {
  ox: number;
  oy: number;
  ax: number;
  ay: number;
  cos: number;
  sin: number;
  waves: { k: number; amp: number; ph: number }[];
}

function lobe(r: () => number, ox: number, oy: number, ax: number, ay: number, rot: number, wobble = 1): Lobe {
  return {
    ox,
    oy,
    ax,
    ay,
    cos: Math.cos(rot),
    sin: Math.sin(rot),
    waves: [2, 3, 5, 7].map((k) => ({ k, amp: ((0.14 * wobble) / k) * (0.4 + r()), ph: r() * Math.PI * 2 })),
  };
}

function lobeDist(l: Lobe, u: number, v: number): number {
  const du = u - l.ox;
  const dv = v - l.oy;
  const lu = (du * l.cos + dv * l.sin) / l.ax;
  const lv = (-du * l.sin + dv * l.cos) / l.ay;
  const a = Math.atan2(lv, lu);
  let m = 1;
  for (const w of l.waves) m += w.amp * Math.sin(w.k * a + w.ph);
  return Math.hypot(lu, lv) / m;
}

const KINDS: Record<string, ShapeKind[]> = {
  islet: ["round", "round", "long", "cove"],
  small: ["round", "long", "crescent", "cove", "twin"],
  medium: ["round", "long", "crescent", "twin", "arms", "cove"],
  large: ["long", "crescent", "twin", "arms", "arms", "cove"],
  huge: ["crescent", "twin", "arms", "arms", "long"],
};

const cache = new Map<string, IslandShape>();

export function islandShape(id: number, size: string): IslandShape {
  const ck = `${id}:${size}`;
  const hit = cache.get(ck);
  if (hit) return hit;
  const r = rng(id * 7 + 101);
  const kinds = KINDS[size] ?? KINDS.medium;
  const kind = kinds[Math.floor(r() * kinds.length)];
  const rot = r() * Math.PI * 2;
  const dir = (a: number, d: number): [number, number] => [Math.cos(rot + a) * d, Math.sin(rot + a) * d];
  const lobes: Lobe[] = [];
  const bays: Lobe[] = [];

  switch (kind) {
    case "round": {
      lobes.push(lobe(r, 0, 0, 1, 0.9 + r() * 0.2, rot, 1.3));
      const [bx, by] = dir(r() * 6, 0.7);
      lobes.push(lobe(r, bx, by, 0.45, 0.4, rot, 1));
      break;
    }
    case "long": {
      lobes.push(lobe(r, 0, 0, 1.3, 0.5 + r() * 0.15, rot, 1.2));
      const [bx, by] = dir(0, 0.9);
      lobes.push(lobe(r, bx, by, 0.5, 0.42, rot + 0.6, 1));
      break;
    }
    case "crescent": {
      lobes.push(lobe(r, 0, 0, 1.05, 1, rot, 1.1));
      const [bx, by] = dir(0, 0.62 + r() * 0.15);
      bays.push(lobe(r, bx, by, 0.62, 0.55, rot, 0.6));
      break;
    }
    case "twin": {
      const [ax, ay] = dir(0, 0.62);
      lobes.push(lobe(r, ax, ay, 0.62, 0.58, rot, 1.2));
      lobes.push(lobe(r, -ax, -ay, 0.5 + r() * 0.15, 0.48, rot + 1, 1.2));
      lobes.push(lobe(r, 0, 0, 0.66, 0.2, rot, 0.4));
      break;
    }
    case "arms": {
      lobes.push(lobe(r, 0, 0, 0.72, 0.68, rot, 1));
      const n = 2 + Math.floor(r() * 3);
      for (let i = 0; i < n; i++) {
        const a = (i / n) * Math.PI * 2 + r() * 0.6;
        const [x, y] = dir(a, 0.62);
        lobes.push(lobe(r, x, y, 0.62, 0.2 + r() * 0.1, rot + a, 0.7));
      }
      break;
    }
    case "cove": {
      lobes.push(lobe(r, 0, 0, 1, 0.85, rot, 1.2));
      const [bx, by] = dir(r() * 6, 0.95);
      bays.push(lobe(r, bx, by, 0.3, 0.28, rot, 0.5));
      break;
    }
  }
  // Sometimes a little islet off the coast.
  if (size !== "islet" && r() < 0.35) {
    const [x, y] = dir(r() * 6, 1.35 + r() * 0.2);
    lobes.push(lobe(r, x, y, 0.16 + r() * 0.08, 0.14 + r() * 0.06, r() * 6, 1));
  }
  const p1 = r() * 6;
  const p2 = r() * 6;
  const raw = (u: number, v: number) => {
    let d = Infinity;
    for (const l of lobes) d = Math.min(d, lobeDist(l, u, v));
    for (const b of bays) d = Math.max(d, 2 - lobeDist(b, u, v));
    // fine coastline roughness
    return d + 0.045 * Math.sin(6.1 * u + p1) * Math.cos(5.3 * v + p2) + 0.02 * Math.sin(13 * u + 11 * v + p2);
  };

  // Normalise: centre the land and scale it to about ±1.1 on its long side.
  let x0 = Infinity;
  let x1 = -Infinity;
  let y0 = Infinity;
  let y1 = -Infinity;
  for (let i = 0; i <= 60; i++)
    for (let j = 0; j <= 60; j++) {
      const u = -2.2 + (4.4 * i) / 60;
      const v = -2.2 + (4.4 * j) / 60;
      if (raw(u, v) < 1) {
        x0 = Math.min(x0, u);
        x1 = Math.max(x1, u);
        y0 = Math.min(y0, v);
        y1 = Math.max(y1, v);
      }
    }
  const cx = (x0 + x1) / 2;
  const cy = (y0 + y1) / 2;
  const k = 1.1 / Math.max((x1 - x0) / 2, (y1 - y0) / 2, 0.3);
  const shape: IslandShape = {
    kind,
    field: (u, v) => raw(u / k + cx, v / k + cy),
    ex: ((x1 - x0) / 2) * k,
    ey: ((y1 - y0) / 2) * k,
  };
  cache.set(ck, shape);
  return shape;
}
