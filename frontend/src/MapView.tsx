// The sea chart (docs/12 12.5): a painted sea with island coastlines, ships and ports.
// Pan by dragging, zoom with the wheel or a pinch, tap to select. Drawn with Canvas 2D;
// everything shown comes from the fogged API. Waters the captain hasn't charted stay blank
// parchment. The hex grid only shows while choosing a course.

import { useEffect, useRef } from "react";
import type { MapIsland, Order, OwnFleet, Report } from "./api";
import { PAL, SIZE_RADIUS, drawShip, islandShape, ownerColor, rng, shapePath } from "./art";
import { type Hex, corners, disk, distance, fromPixel, key, neighbors, toPixel } from "./hex";

const SIZE = 16; // hex size in world pixels at zoom 1

/** A request to frame the chart: home waters, or everything charted. Bump n to re-apply. */
export interface Fit {
  n: number;
  to: "local" | "world";
}

export interface MapProps {
  radius: number;
  charted: Hex[] | null; // null: the whole sea is known
  fit: Fit;
  islands: MapIsland[];
  me: number;
  fleets: OwnFleet[];
  sightings: Report[];
  pending: Order[]; // drawn as planned courses
  tide: number;
  selected: Hex | null;
  selectedFleet: number | null;
  picking: boolean; // choosing a destination
  focus: Hex | null; // centre here when it changes
  onSelect: (h: Hex) => void;
}

interface Camera {
  x: number;
  y: number;
  zoom: number;
}

/** Cached coastline paths for one island, in world pixels. */
interface IslandArt {
  shallows: Path2D;
  beach: Path2D;
  land: Path2D;
  inner: Path2D;
  r: number;
  trees: [number, number][];
}

/** Zoom that shows about ten hexes across: home waters, whatever the screen. */
const localZoom = (width: number) => Math.min(3, Math.max(1.2, width / (SIZE * 1.5 * 10)));

const LABEL_FONT = (px: number) => `${px}px "IM Fell English SC", Georgia, serif`;

function islandArt(isl: MapIsland): IslandArt {
  const [x, y] = toPixel(isl.hex, SIZE);
  const r = SIZE * (SIZE_RADIUS[isl.size] ?? 0.6);
  const shape = islandShape(isl.id);
  const rand = rng(isl.id);
  const trees: [number, number][] = [];
  const n = { islet: 3, small: 4, medium: 6, large: 8 }[isl.size] ?? 4;
  for (let i = 0; i < n; i++) {
    const a = rand() * Math.PI * 2;
    // keep the middle clear for the town on settled islands
    const d = (isl.settled || isl.free_port ? 0.4 + rand() * 0.22 : rand() * 0.55) * r;
    trees.push([x + Math.cos(a) * d * shape.at(a), y + Math.sin(a) * d * shape.at(a)]);
  }
  return {
    shallows: new Path2D(shapePath(shape, x, y, r * 1.5, r * 1.5)),
    beach: new Path2D(shapePath(shape, x, y, r, r)),
    land: new Path2D(shapePath(shape, x, y, r * 0.8, r * 0.8)),
    inner: new Path2D(shapePath(shape, x, y, r * 0.66, r * 0.66)),
    r,
    trees,
  };
}

export function MapView(props: MapProps) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const cam = useRef<Camera>({ x: 0, y: 0, zoom: 2.4 });
  const latest = useRef(props);
  latest.current = props;
  const draw = useRef<() => void>(() => {});
  const arts = useRef(new Map<number, IslandArt>());
  const seaCache = useRef<{ sig: string; sea: Path2D; edge: Hex[]; fringe: Hex[]; known: Set<string> } | null>(null);

  // Centre on the focus hex when it changes.
  const focusKey = props.focus ? key(props.focus) : "";
  useEffect(() => {
    if (!props.focus) return;
    const [x, y] = toPixel(props.focus, SIZE);
    cam.current.x = x;
    cam.current.y = y;
    draw.current();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [focusKey]);

  // Frame home waters, or everything charted.
  useEffect(() => {
    if (props.fit.n === 0) return;
    const el = canvas.current;
    if (!el) return;
    const p = latest.current;
    if (props.fit.to === "local") {
      const home = p.focus ?? [0, 0];
      [cam.current.x, cam.current.y] = toPixel(home, SIZE);
      cam.current.zoom = localZoom(el.clientWidth);
    } else {
      const hexes = p.charted ?? [...disk(p.radius)];
      const xs = hexes.map((h) => toPixel(h, SIZE));
      const [x0, x1] = [Math.min(...xs.map((v) => v[0])), Math.max(...xs.map((v) => v[0]))];
      const [y0, y1] = [Math.min(...xs.map((v) => v[1])), Math.max(...xs.map((v) => v[1]))];
      cam.current.x = (x0 + x1) / 2;
      cam.current.y = (y0 + y1) / 2;
      const z = Math.min(el.clientWidth / (x1 - x0 + SIZE * 10), el.clientHeight / (y1 - y0 + SIZE * 8));
      cam.current.zoom = Math.min(3, Math.max(0.35, z));
    }
    draw.current();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [props.fit.n]);

  useEffect(() => {
    const el = canvas.current;
    if (!el) return;
    const ctx = el.getContext("2d");
    if (!ctx) return;
    cam.current.zoom = localZoom(el.clientWidth);

    draw.current = () => {
      const p = latest.current;
      const dpr = window.devicePixelRatio || 1;
      const w = el.clientWidth;
      const h = el.clientHeight;
      if (el.width !== Math.round(w * dpr) || el.height !== Math.round(h * dpr)) {
        el.width = Math.round(w * dpr);
        el.height = Math.round(h * dpr);
      }
      const { x: cx, y: cy, zoom } = cam.current;
      // World-space bounds of the screen, padded, for culling.
      const pad = SIZE * 2;
      const minX = cx - w / 2 / zoom - pad;
      const maxX = cx + w / 2 / zoom + pad;
      const minY = cy - h / 2 / zoom - pad;
      const maxY = cy + h / 2 / zoom + pad;
      const inView = (x: number, y: number) => x > minX && x < maxX && y > minY && y < maxY;

      // Uncharted: old parchment with faint chart lines.
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.fillStyle = PAL.parchment;
      ctx.fillRect(0, 0, w, h);
      ctx.setTransform(dpr * zoom, 0, 0, dpr * zoom, dpr * (w / 2 - cx * zoom), dpr * (h / 2 - cy * zoom));

      ctx.strokeStyle = "rgba(120, 90, 50, 0.16)";
      ctx.lineWidth = 1 / zoom;
      ctx.beginPath();
      const gridStep = SIZE * 6;
      for (let gx = Math.floor(minX / gridStep) * gridStep; gx < maxX; gx += gridStep) {
        ctx.moveTo(gx, minY);
        ctx.lineTo(gx, maxY);
      }
      for (let gy = Math.floor(minY / gridStep) * gridStep; gy < maxY; gy += gridStep) {
        ctx.moveTo(minX, gy);
        ctx.lineTo(maxX, gy);
      }
      ctx.stroke();

      // The charted sea, one path, cached until the chart grows.
      const sig = `${p.radius}:${p.charted ? p.charted.length : "all"}`;
      if (!seaCache.current || seaCache.current.sig !== sig) {
        const hexes = p.charted ?? [...disk(p.radius)];
        const known = new Set(hexes.map(key));
        const sea = new Path2D();
        const edge: Hex[] = [];
        const fringe: Hex[] = [];
        for (const hx of hexes) {
          const [px, py] = toPixel(hx, SIZE);
          const cs = corners(px, py, SIZE + 0.5);
          sea.moveTo(cs[0][0], cs[0][1]);
          for (let i = 1; i < 6; i++) sea.lineTo(cs[i][0], cs[i][1]);
          sea.closePath();
          if (distance(hx, [0, 0]) === p.radius) edge.push(hx);
          else if (neighbors(hx).some((n) => !known.has(key(n)))) fringe.push(hx);
        }
        seaCache.current = { sig, sea, edge, fringe, known };
      }
      const known = seaCache.current.known;
      const worldR = p.radius * SIZE * 1.7;
      const grad = ctx.createRadialGradient(0, 0, worldR * 0.1, 0, 0, worldR);
      grad.addColorStop(0, PAL.seaLight);
      grad.addColorStop(1, PAL.seaDeep);
      ctx.fillStyle = grad;
      ctx.fill(seaCache.current.sea, "nonzero");

      // Waves: little white brush strokes on a fixed world grid.
      const land = new Set(p.islands.map((i) => key(i.hex)));
      if (zoom > 0.8) {
        const step = 26;
        ctx.strokeStyle = PAL.wave;
        ctx.lineWidth = 1.3;
        ctx.lineCap = "round";
        ctx.beginPath();
        for (let gx = Math.floor(minX / step); gx <= Math.ceil(maxX / step); gx++) {
          for (let gy = Math.floor(minY / step); gy <= Math.ceil(maxY / step); gy++) {
            const r = rng(gx * 7919 + gy * 104729);
            if (r() < 0.45) continue;
            const wx = gx * step + r() * step;
            const wy = gy * step + r() * step;
            const hx = fromPixel(wx, wy, SIZE);
            if (land.has(key(hx)) || !known.has(key(hx)) || distance(hx, [0, 0]) >= p.radius) continue;
            const len = 3 + r() * 3;
            ctx.moveTo(wx - len, wy);
            ctx.quadraticCurveTo(wx - len / 2, wy - 2, wx, wy);
            ctx.quadraticCurveTo(wx + len / 2, wy - 2, wx + len, wy);
          }
        }
        ctx.stroke();
      }

      // The Storm Wall: a band of dark cloud at the edge of the world.
      for (const hx of seaCache.current.edge) {
        const [px, py] = toPixel(hx, SIZE);
        if (!inView(px, py)) continue;
        const r = rng(hx[0] * 31 + hx[1] * 977);
        ctx.fillStyle = PAL.stormCloud;
        for (let i = 0; i < 4; i++) {
          ctx.beginPath();
          ctx.arc(px + (r() - 0.5) * SIZE * 1.6, py + (r() - 0.5) * SIZE * 1.6, SIZE * (0.45 + r() * 0.45), 0, Math.PI * 2);
          ctx.fill();
        }
      }

      // The edge of the known: the sea fades into parchment.
      ctx.fillStyle = "rgba(246, 231, 193, 0.75)";
      for (const hx of seaCache.current.fringe) {
        const [px, py] = toPixel(hx, SIZE);
        if (!inView(px, py)) continue;
        const r = rng(hx[0] * 131 + hx[1] * 7);
        for (const n of neighbors(hx)) {
          if (known.has(key(n))) continue;
          const [nx, ny] = toPixel(n, SIZE);
          ctx.beginPath();
          ctx.arc(px + (nx - px) * 0.42, py + (ny - py) * 0.42, SIZE * (0.5 + r() * 0.25), 0, Math.PI * 2);
          ctx.fill();
        }
      }
      if (p.charted && zoom < 1.6) {
        // a note in the margin, where the chart runs out
        ctx.globalAlpha = 0.45;
        label(ctx, "Uncharted waters", cx, minY + 40 / zoom, 13, zoom, PAL.ink, false);
        ctx.globalAlpha = 1;
      }

      // Islands.
      for (const isl of p.islands) {
        const [x, y] = toPixel(isl.hex, SIZE);
        if (!inView(x, y)) continue;
        let a = arts.current.get(isl.id);
        if (!a) {
          a = islandArt(isl);
          arts.current.set(isl.id, a);
        }
        drawIsland(ctx, isl, a, x, y, zoom, p.me);
      }

      // The hex grid, only while choosing where to sail.
      if (p.picking) {
        ctx.strokeStyle = "rgba(255, 255, 255, 0.28)";
        ctx.lineWidth = 1 / zoom;
        ctx.beginPath();
        for (const hx of disk(p.radius)) {
          const [px, py] = toPixel(hx, SIZE);
          if (!inView(px, py)) continue;
          const cs = corners(px, py, SIZE);
          ctx.moveTo(cs[0][0], cs[0][1]);
          for (let i = 1; i < 6; i++) ctx.lineTo(cs[i][0], cs[i][1]);
          ctx.closePath();
        }
        ctx.stroke();
      }

      // Planned courses: a treasure-map trail of dots ending in an X.
      const islandHex = new Map(p.islands.map((i) => [i.id, i.hex] as [number, Hex]));
      for (const o of p.pending) {
        if (o.type !== "move") continue;
        const f = p.fleets.find((x) => x.id === o.fleet);
        if (!f) continue;
        const pts: [number, number][] = [toPixel(f.hex, SIZE)];
        for (const wp of o.to as unknown[]) {
          const hx = Array.isArray(wp) ? (wp as Hex) : islandHex.get((wp as { island: number }).island);
          if (hx) pts.push(toPixel(hx, SIZE));
        }
        trail(ctx, pts, zoom, PAL.gold);
      }
      // Courses already under way.
      for (const f of p.fleets) {
        if (!f.destination) continue;
        trail(ctx, [toPixel(f.hex, SIZE), toPixel(f.destination, SIZE)], zoom, "#ffffff");
      }

      // Sightings: a fog puff for a Glimpse, dark ships for a Sighting or Full report; fading with age.
      for (const r of p.sightings) {
        const [px, py] = toPixel([r.q, r.r], SIZE);
        if (!inView(px, py)) continue;
        const age = Math.max(0, p.tide - r.tide);
        ctx.globalAlpha = Math.max(0.3, 1 - age * 0.25);
        if (r.heading) {
          const [hx2, hy2] = toPixel([r.q + r.heading[0], r.r + r.heading[1]], SIZE);
          ctx.strokeStyle = PAL.enemy;
          ctx.lineWidth = 1.5 / zoom;
          ctx.setLineDash([3 / zoom, 2 / zoom]);
          ctx.beginPath();
          ctx.moveTo(px, py);
          ctx.lineTo(px + (hx2 - px) * 0.8, py + (hy2 - py) * 0.8);
          ctx.stroke();
          ctx.setLineDash([]);
        }
        if (r.fidelity === "glimpse") {
          ctx.fillStyle = "rgba(240, 244, 246, 0.85)";
          for (const [ox, oy, rr] of [[-4, 1, 4.5], [3, -1, 5], [0, 3, 4]] as const) {
            ctx.beginPath();
            ctx.arc(px + ox, py + oy, rr, 0, Math.PI * 2);
            ctx.fill();
          }
          label(ctx, "?", px, py + 1, 9, zoom, PAL.ink, false);
        } else {
          const s = Math.max(SIZE * 0.3, 6 / zoom);
          const dir = r.heading && r.heading[0] < 0 ? -1 : 1;
          drawShip(ctx, px, py + s * 0.4, s, { flag: PAL.enemy, dark: true, facing: dir });
          if ((r.count ?? 1) > 1) badge(ctx, String(r.count), px + s * 1.1, py - s * 1.2, zoom, PAL.enemy);
        }
        ctx.globalAlpha = 1;
      }

      // Own fleets: ships flying gold pennants. Docked ships sit at the island's shore.
      const byHex = new Map<string, OwnFleet[]>();
      for (const f of p.fleets) byHex.set(key(f.hex), [...(byHex.get(key(f.hex)) ?? []), f]);
      for (const group of byHex.values()) {
        group.forEach((f, i) => {
          let [px, py] = toPixel(f.hex, SIZE);
          if (!inView(px, py)) return;
          const s = Math.max(SIZE * 0.32, 6.5 / zoom);
          if (f.docked_at) {
            const isl = arts.current.get(f.docked_at);
            const r = isl?.r ?? SIZE * 0.6;
            px += r * 0.95 + i * s * 1.6;
            py += r * 0.75;
          } else {
            px += i * s * 1.6;
          }
          const dest = f.destination ? toPixel(f.destination, SIZE)[0] : px + 1;
          drawShip(ctx, px, py, s, {
            flag: PAL.gold,
            facing: dest < px ? -1 : 1,
            glow: f.id === p.selectedFleet,
          });
        });
      }

      // Names, on parchment ribbons.
      for (const isl of p.islands) {
        const show = isl.free_port || isl.owner === p.me || (zoom > 2 && isl.settled) || zoom > 3.2;
        if (!show) continue;
        const [x, y] = toPixel(isl.hex, SIZE);
        if (!inView(x, y)) continue;
        const r = arts.current.get(isl.id)?.r ?? SIZE * 0.6;
        label(ctx, isl.name, x, y + r * 1.25 + 6 / zoom, 11, zoom, PAL.ink, true);
      }

      // Selection: a dashed gold ring (a hex while choosing a course).
      if (p.selected) {
        const [px, py] = toPixel(p.selected, SIZE);
        ctx.lineWidth = 2.5 / zoom;
        if (p.picking) {
          const cs = corners(px, py, SIZE);
          ctx.beginPath();
          ctx.moveTo(cs[0][0], cs[0][1]);
          for (let i = 1; i < 6; i++) ctx.lineTo(cs[i][0], cs[i][1]);
          ctx.closePath();
          ctx.strokeStyle = "#ffffff";
        } else {
          ctx.beginPath();
          ctx.arc(px, py, SIZE * 0.98, 0, Math.PI * 2);
          ctx.strokeStyle = PAL.gold;
          ctx.setLineDash([5 / zoom, 3 / zoom]);
        }
        ctx.stroke();
        ctx.setLineDash([]);
      }
    };

    // --- input: drag to pan, wheel or pinch to zoom, tap to select ---
    const pointers = new Map<number, { x: number; y: number }>();
    let moved = 0;
    let pinch = 0;

    const toWorld = (sx: number, sy: number): [number, number] => {
      const r = el.getBoundingClientRect();
      const { x, y, zoom } = cam.current;
      return [(sx - r.left - r.width / 2) / zoom + x, (sy - r.top - r.height / 2) / zoom + y];
    };
    const zoomAt = (sx: number, sy: number, factor: number) => {
      const before = toWorld(sx, sy);
      cam.current.zoom = Math.min(6, Math.max(0.35, cam.current.zoom * factor));
      const after = toWorld(sx, sy);
      cam.current.x += before[0] - after[0];
      cam.current.y += before[1] - after[1];
    };

    const down = (e: PointerEvent) => {
      el.setPointerCapture(e.pointerId);
      pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
      if (pointers.size === 1) moved = 0;
      if (pointers.size === 2) {
        const [a, b] = [...pointers.values()];
        pinch = Math.hypot(a.x - b.x, a.y - b.y);
      }
    };
    const move = (e: PointerEvent) => {
      const prev = pointers.get(e.pointerId);
      if (!prev) return;
      const cur = { x: e.clientX, y: e.clientY };
      pointers.set(e.pointerId, cur);
      if (pointers.size === 1) {
        const dx = cur.x - prev.x;
        const dy = cur.y - prev.y;
        moved += Math.abs(dx) + Math.abs(dy);
        cam.current.x -= dx / cam.current.zoom;
        cam.current.y -= dy / cam.current.zoom;
      } else if (pointers.size === 2) {
        moved += 100;
        const [a, b] = [...pointers.values()];
        const d = Math.hypot(a.x - b.x, a.y - b.y);
        if (pinch > 0) zoomAt((a.x + b.x) / 2, (a.y + b.y) / 2, d / pinch);
        pinch = d;
      }
      draw.current();
    };
    const up = (e: PointerEvent) => {
      const was = pointers.size;
      pointers.delete(e.pointerId);
      if (was === 1 && moved < 8) {
        const [wx, wy] = toWorld(e.clientX, e.clientY);
        latest.current.onSelect(fromPixel(wx, wy, SIZE));
      }
      if (pointers.size < 2) pinch = 0;
    };
    const wheel = (e: WheelEvent) => {
      e.preventDefault();
      zoomAt(e.clientX, e.clientY, Math.exp(-e.deltaY * 0.0015));
      draw.current();
    };

    el.addEventListener("pointerdown", down);
    el.addEventListener("pointermove", move);
    el.addEventListener("pointerup", up);
    el.addEventListener("pointercancel", up);
    el.addEventListener("wheel", wheel, { passive: false });
    const ro = new ResizeObserver(() => draw.current());
    ro.observe(el);
    // Redraw once the chart font has loaded, so labels use it.
    document.fonts?.ready.then(() => draw.current());
    draw.current();
    return () => {
      el.removeEventListener("pointerdown", down);
      el.removeEventListener("pointermove", move);
      el.removeEventListener("pointerup", up);
      el.removeEventListener("pointercancel", up);
      el.removeEventListener("wheel", wheel);
      ro.disconnect();
    };
  }, []);

  useEffect(() => draw.current());

  return <canvas ref={canvas} className="map" aria-label="Sea chart" />;
}

function drawIsland(
  ctx: CanvasRenderingContext2D,
  isl: MapIsland,
  a: IslandArt,
  x: number,
  y: number,
  zoom: number,
  me: number,
) {
  const mine = isl.owner === me;
  ctx.fillStyle = PAL.shallows;
  ctx.fill(a.shallows);
  if (mine) {
    ctx.strokeStyle = PAL.gold;
    ctx.lineWidth = 2 / zoom;
    ctx.setLineDash([4 / zoom, 3 / zoom]);
    ctx.stroke(a.shallows);
    ctx.setLineDash([]);
  }
  ctx.fillStyle = PAL.sand;
  ctx.fill(a.beach);
  ctx.strokeStyle = PAL.sandEdge;
  ctx.lineWidth = 1 / zoom;
  ctx.stroke(a.beach);
  if (isl.terrain === "cliffs") {
    ctx.fillStyle = PAL.rock;
    ctx.fill(a.land);
    ctx.strokeStyle = PAL.rockDark;
    ctx.stroke(a.land);
    ctx.fillStyle = PAL.grass.cliffs;
    ctx.fill(a.inner);
  } else {
    ctx.fillStyle = PAL.grass[isl.terrain] ?? PAL.grass.flat;
    ctx.fill(a.land);
  }

  const detail = a.r * zoom > 9;
  if (!detail) {
    if (isl.owner !== null || isl.free_port) {
      ctx.beginPath();
      ctx.arc(x, y, a.r * 0.3, 0, Math.PI * 2);
      ctx.fillStyle = isl.free_port ? "#ffffff" : mine ? PAL.gold : ownerColor(isl.owner!);
      ctx.fill();
    }
    return;
  }
  const r = a.r;
  if (isl.terrain === "hilly") {
    for (const [ox, oy, s] of [[-0.3, -0.2, 0.32], [0.18, -0.32, 0.26]] as const) {
      ctx.beginPath();
      ctx.ellipse(x + ox * r, y + oy * r, s * r, s * r * 0.7, 0, Math.PI, 0);
      ctx.fillStyle = PAL.grassDark.hilly;
      ctx.fill();
    }
  }
  for (const [tx, ty] of a.trees) {
    const s = r * 0.13;
    ctx.beginPath();
    ctx.arc(tx, ty, s, 0, Math.PI * 2);
    ctx.fillStyle = PAL.tree;
    ctx.fill();
    ctx.beginPath();
    ctx.arc(tx - s * 0.3, ty - s * 0.35, s * 0.5, 0, Math.PI * 2);
    ctx.fillStyle = PAL.treeLight;
    ctx.fill();
  }
  if (isl.free_port) {
    // a quay, a town and a lighthouse
    ctx.fillStyle = PAL.wood;
    ctx.fillRect(x + r * 0.55, y + r * 0.2, r * 0.75, r * 0.14);
    house(ctx, x - r * 0.25, y + r * 0.05, r * 0.26, PAL.roofBlue);
    house(ctx, x + r * 0.1, y + r * 0.15, r * 0.22, PAL.roofRed);
    lighthouse(ctx, x + r * 0.15, y - r * 0.2, r * 0.5);
    return;
  }
  if (isl.settled && isl.owner !== null) {
    house(ctx, x - r * 0.2, y + r * 0.12, r * 0.24, PAL.roofRed);
    house(ctx, x + r * 0.16, y + r * 0.2, r * 0.2, PAL.roofBrown);
    flag(ctx, x + r * 0.02, y - r * 0.05, r * 0.6, mine ? PAL.gold : ownerColor(isl.owner));
  } else if (isl.owner !== null) {
    flag(ctx, x, y, r * 0.55, mine ? PAL.gold : ownerColor(isl.owner));
  }
}

function house(ctx: CanvasRenderingContext2D, x: number, y: number, s: number, roof: string) {
  ctx.fillStyle = PAL.wall;
  ctx.fillRect(x - s / 2, y - s * 0.5, s, s * 0.6);
  ctx.beginPath();
  ctx.moveTo(x - s * 0.65, y - s * 0.45);
  ctx.lineTo(x, y - s * 1.05);
  ctx.lineTo(x + s * 0.65, y - s * 0.45);
  ctx.closePath();
  ctx.fillStyle = roof;
  ctx.fill();
}

function flag(ctx: CanvasRenderingContext2D, x: number, y: number, h: number, color: string) {
  ctx.strokeStyle = PAL.woodDark;
  ctx.lineWidth = h * 0.06;
  ctx.beginPath();
  ctx.moveTo(x, y);
  ctx.lineTo(x, y - h);
  ctx.stroke();
  ctx.beginPath();
  ctx.moveTo(x, y - h);
  ctx.quadraticCurveTo(x + h * 0.3, y - h * 0.95, x + h * 0.55, y - h * 0.85);
  ctx.lineTo(x, y - h * 0.6);
  ctx.closePath();
  ctx.fillStyle = color;
  ctx.fill();
}

function lighthouse(ctx: CanvasRenderingContext2D, x: number, y: number, h: number) {
  const w = h * 0.32;
  ctx.beginPath();
  ctx.moveTo(x - w / 2, y);
  ctx.lineTo(x - w * 0.32, y - h);
  ctx.lineTo(x + w * 0.32, y - h);
  ctx.lineTo(x + w / 2, y);
  ctx.closePath();
  ctx.fillStyle = "#ffffff";
  ctx.fill();
  ctx.fillStyle = PAL.roofRed;
  ctx.fillRect(x - w * 0.42, y - h * 0.45, w * 0.84, h * 0.16);
  ctx.beginPath();
  ctx.arc(x, y - h * 1.05, w * 0.4, 0, Math.PI * 2);
  ctx.fillStyle = PAL.gold;
  ctx.fill();
}

/** A dotted trail between points, ending in an X. */
function trail(ctx: CanvasRenderingContext2D, pts: [number, number][], zoom: number, color: string) {
  ctx.fillStyle = color;
  const gap = 5;
  for (let i = 1; i < pts.length; i++) {
    const [ax, ay] = pts[i - 1];
    const [bx, by] = pts[i];
    const len = Math.hypot(bx - ax, by - ay);
    for (let d = gap; d < len; d += gap) {
      ctx.beginPath();
      ctx.arc(ax + ((bx - ax) * d) / len, ay + ((by - ay) * d) / len, 1.3, 0, Math.PI * 2);
      ctx.fill();
    }
  }
  const [ex, ey] = pts[pts.length - 1];
  const s = 4;
  ctx.strokeStyle = PAL.enemy;
  ctx.lineWidth = 2.2 / Math.max(1, zoom / 2);
  ctx.lineCap = "round";
  ctx.beginPath();
  ctx.moveTo(ex - s, ey - s);
  ctx.lineTo(ex + s, ey + s);
  ctx.moveTo(ex + s, ey - s);
  ctx.lineTo(ex - s, ey + s);
  ctx.stroke();
}

/** Text at a constant screen size, optionally on a parchment ribbon. */
function label(
  ctx: CanvasRenderingContext2D,
  text: string,
  x: number,
  y: number,
  px: number,
  zoom: number,
  color: string,
  ribbon: boolean,
) {
  ctx.font = LABEL_FONT(px / zoom);
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  if (ribbon) {
    const tw = ctx.measureText(text).width;
    const pw = 5 / zoom;
    const ph = (px * 0.75) / zoom;
    ctx.beginPath();
    ctx.roundRect(x - tw / 2 - pw, y - ph, tw + pw * 2, ph * 2, 3 / zoom);
    ctx.fillStyle = "rgba(246, 231, 193, 0.92)";
    ctx.fill();
    ctx.strokeStyle = "rgba(90, 60, 30, 0.6)";
    ctx.lineWidth = 1 / zoom;
    ctx.stroke();
  }
  ctx.fillStyle = color;
  ctx.fillText(text, x, y + 0.5 / zoom);
}

function badge(ctx: CanvasRenderingContext2D, text: string, x: number, y: number, zoom: number, color: string) {
  const r = 6 / zoom;
  ctx.beginPath();
  ctx.arc(x, y, r, 0, Math.PI * 2);
  ctx.fillStyle = color;
  ctx.fill();
  ctx.strokeStyle = "#ffffff";
  ctx.lineWidth = 1.2 / zoom;
  ctx.stroke();
  ctx.font = `bold ${8 / zoom}px Georgia, serif`;
  ctx.fillStyle = "#ffffff";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(text, x, y + 0.5 / zoom);
}
