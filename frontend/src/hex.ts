// Flat-top hex grid in axial coordinates, matching backend/src/tidewatch/hexgrid.py.

export type Hex = [number, number];

export const SQRT3 = Math.sqrt(3);

export function distance(a: Hex, b: Hex): number {
  const dq = a[0] - b[0];
  const dr = a[1] - b[1];
  return (Math.abs(dq) + Math.abs(dr) + Math.abs(dq + dr)) / 2;
}

/** Centre of a hex in world pixels, for hexes of the given size (centre to corner). */
export function toPixel(h: Hex, size: number): [number, number] {
  return [size * 1.5 * h[0], size * SQRT3 * (h[1] + h[0] / 2)];
}

export function round(q: number, r: number): Hex {
  const s = -q - r;
  let rq = Math.round(q);
  let rr = Math.round(r);
  const rs = Math.round(s);
  const dq = Math.abs(rq - q);
  const dr = Math.abs(rr - r);
  const ds = Math.abs(rs - s);
  if (dq > dr && dq > ds) rq = -rr - rs;
  else if (dr > ds) rr = -rq - rs;
  return [rq + 0, rr + 0]; // +0 turns -0 into 0
}

/** The hex under a world-pixel point. */
export function fromPixel(x: number, y: number, size: number): Hex {
  const q = ((2 / 3) * x) / size;
  const r = ((-1 / 3) * x + (SQRT3 / 3) * y) / size;
  return round(q, r);
}

export function corners(cx: number, cy: number, size: number): [number, number][] {
  const out: [number, number][] = [];
  for (let i = 0; i < 6; i++) {
    const a = (Math.PI / 3) * i;
    out.push([cx + size * Math.cos(a), cy + size * Math.sin(a)]);
  }
  return out;
}

export function* disk(radius: number, center: Hex = [0, 0]): Generator<Hex> {
  for (let dq = -radius; dq <= radius; dq++) {
    const lo = Math.max(-radius, -dq - radius);
    const hi = Math.min(radius, -dq + radius);
    for (let dr = lo; dr <= hi; dr++) yield [center[0] + dq, center[1] + dr];
  }
}

const DIRECTIONS: Hex[] = [[1, 0], [1, -1], [0, -1], [-1, 0], [-1, 1], [0, 1]];

export function neighbors(h: Hex): Hex[] {
  return DIRECTIONS.map(([dq, dr]) => [h[0] + dq, h[1] + dr] as Hex);
}

export const key = (h: Hex): string => `${h[0]},${h[1]}`;
