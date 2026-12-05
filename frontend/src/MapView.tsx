// The sea chart (docs/12 12.5), drawn like an old computer's sea chart: a pixel raster of
// the charted world (chartRaster.ts) with ships, sightings and courses on top.
// Pan by dragging, zoom with the wheel or a pinch, tap to select. Everything shown comes
// from the fogged API; waters the captain hasn't charted stay parchment.

import { useEffect, useRef } from "react";
import type { MapIsland, Order, OwnFleet, Party, Report } from "./api";
import {
  type Layer,
  boundary,
  fillHexes,
  parseKey,
  partyColor,
  strokeSegments,
  territory,
  wash,
  watched,
} from "./chartLayers";
import { type Raster, SIZE, buildRaster } from "./chartRaster";
import { type Hex, corners, disk, fromPixel, key, toPixel } from "./hex";
import { PX, drawSprite, flagshipOf, shipHalfWidth, shipSprite } from "./pixel";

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
  /** Which view of the chart: plain, political, intel or trade. */
  layer: Layer;
  parties: Party[];
  /** Your lookouts now (intel view). */
  lookouts: { hex: Hex; range: number }[];
  /** Trading ports, and (trade view) a price line for each, for the chosen good. */
  ports: number[];
  prices: Map<number, string>;
  /** Observer only: every fleet afloat, flying its power's colours. */
  traffic?: {
    hex: Hex;
    color: string;
    ships: number;
    warships: number;
    heading: Hex | null;
    flagship?: string | null;
    /** units in the hold, and whether it's on a trade run or freight (trade view draws the route) */
    laden?: number;
    trading?: boolean;
  }[];
}

interface Camera {
  x: number;
  y: number;
  zoom: number;
}

/** Zoom steps: whole and half pixels keep the pixel art even. */
const LEVELS = [0.5, 1, 1.5, 2, 3, 4, 5, 6];
const nearest = (z: number) => LEVELS.reduce((a, b) => (Math.abs(b - z) < Math.abs(a - z) ? b : a));
/** About ten hexes across: home waters, whatever the screen. */
const localZoom = (width: number) => nearest(Math.min(4, Math.max(1, width / (SIZE * 1.5 * 10))));
const FONT = (px: number) => `${px}px VT323, "Courier New", monospace`;

export function MapView(props: MapProps) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const cam = useRef<Camera>({ x: 0, y: 0, zoom: 3 });
  const latest = useRef(props);
  latest.current = props;
  const draw = useRef<() => void>(() => {});
  const raster = useRef<{ sig: string; r: Raster } | null>(null);
  const terr = useRef<{ sig: string; byParty: Map<number, Hex[]>; segs: Map<number, [number, number, number, number][]> } | null>(null);
  const sight = useRef<{ sig: string; fog: Hex[]; edge: [number, number, number, number][] } | null>(null);

  // Centre on the focus hex when it changes.
  const focusKey = props.focus ? key(props.focus) : "";
  useEffect(() => {
    if (!props.focus) return;
    [cam.current.x, cam.current.y] = toPixel(props.focus, SIZE);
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
      [cam.current.x, cam.current.y] = toPixel(p.focus ?? [0, 0], SIZE);
      cam.current.zoom = localZoom(el.clientWidth);
    } else {
      const pts = (p.charted ?? [...disk(p.radius)]).map((h) => toPixel(h, SIZE));
      const [x0, x1] = [Math.min(...pts.map((v) => v[0])), Math.max(...pts.map((v) => v[0]))];
      const [y0, y1] = [Math.min(...pts.map((v) => v[1])), Math.max(...pts.map((v) => v[1]))];
      cam.current.x = (x0 + x1) / 2;
      cam.current.y = (y0 + y1) / 2;
      const z = Math.min(el.clientWidth / (x1 - x0 + SIZE * 10), el.clientHeight / (y1 - y0 + SIZE * 8));
      cam.current.zoom = [...LEVELS].reverse().find((l) => l <= z) ?? LEVELS[0];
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
      const sig = `${p.radius}|${p.charted?.length ?? "all"}|${p.islands.map((i) => `${i.id}:${i.owner}:${i.settled ? 1 : 0}`).join(",")}`;
      if (!raster.current || raster.current.sig !== sig) {
        raster.current = { sig, r: buildRaster(p.radius, p.charted, p.islands, p.me) };
      }
      const R = raster.current.r;
      const { x: cx, y: cy, zoom } = cam.current;
      const z = zoom * dpr;
      // Whole device pixels for the offset, so art pixels stay square and steady.
      const tx = Math.round(dpr * (w / 2) - cx * z);
      const ty = Math.round(dpr * (h / 2) - cy * z);
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.imageSmoothingEnabled = false;
      ctx.fillStyle = PX.parchment;
      ctx.fillRect(0, 0, el.width, el.height);
      ctx.setTransform(z, 0, 0, z, tx, ty);
      ctx.imageSmoothingEnabled = false;
      ctx.drawImage(R.canvas, R.ox, R.oy);

      // Political view: each power's territorial waters, washed in its colour and bordered.
      if (p.layer === "political") {
        if (!terr.current || terr.current.sig !== sig) {
          const t = territory(p.islands, p.radius, p.charted);
          const byParty = new Map<number, Hex[]>();
          for (const [k, party] of t) byParty.set(party, [...(byParty.get(party) ?? []), parseKey(k)]);
          const segs = new Map<number, [number, number, number, number][]>();
          for (const [party, hexes] of byParty) segs.set(party, boundary(hexes, (_a, b) => t.get(key(b)) === party, SIZE));
          terr.current = { sig, byParty, segs };
        }
        for (const [party, hexes] of terr.current.byParty) {
          const info = p.parties.find((x) => x.id === party);
          const col = partyColor(info, party);
          if (zoom >= 2) fillHexes(ctx, hexes, SIZE, wash(ctx, col, 0.25));
          else {
            // Zoomed out, a dither pattern shimmers or vanishes: a flat tint reads better.
            ctx.globalAlpha = 0.3;
            fillHexes(ctx, hexes, SIZE, col);
            ctx.globalAlpha = 1;
          }
          strokeSegments(ctx, terr.current.segs.get(party) ?? [], col, 2);
          if (info?.relation === "war") strokeSegments(ctx, terr.current.segs.get(party) ?? [], PX.enemy, 1, [3, 3]);
        }
      }

      // Intel view: charted waters no lookout of yours watches now are fogged; the edge of
      // what you watch is a dashed red line.
      if (p.layer === "intel") {
        const ssig = `${sig}|${p.lookouts.map((l) => `${l.hex}:${l.range}`).join(";")}`;
        if (!sight.current || sight.current.sig !== ssig) {
          const seen = watched(p.lookouts);
          const all = p.charted ?? [...disk(p.radius)];
          const fog = all.filter((h) => !seen.has(key(h)));
          const inside = [...seen].map(parseKey).filter((h) => Math.abs(h[0]) <= p.radius + 8);
          const edge = boundary(inside, (_a, b) => seen.has(key(b)), SIZE);
          sight.current = { sig: ssig, fog, edge };
        }
        fillHexes(ctx, sight.current.fog, SIZE, wash(ctx, PX.ink, 0.35));
        strokeSegments(ctx, sight.current.edge, PX.enemy, 1.5, [4, 3]);
      }

      // Trade view: a gold coin over every Exchange.
      if (p.layer === "trade") {
        for (const isl of p.islands) {
          if (!p.ports.includes(isl.id)) continue;
          const pl = R.places.get(isl.id);
          if (pl) drawSprite(ctx, "coin", pl.x + pl.ex * pl.s * 0.6, pl.y - pl.ey * pl.s * 0.6);
        }
      }

      const pad = SIZE * 2;
      const minX = cx - w / 2 / zoom - pad;
      const maxX = cx + w / 2 / zoom + pad;
      const minY = cy - h / 2 / zoom - pad;
      const maxY = cy + h / 2 / zoom + pad;
      const inView = (x: number, y: number) => x > minX && x < maxX && y > minY && y < maxY;
      const toScreen = (x: number, y: number): [number, number] => [(x * z + tx) / dpr, (y * z + ty) / dpr];

      // The hex grid, only while choosing where to sail.
      if (p.picking) {
        ctx.strokeStyle = "rgba(58, 36, 16, 0.35)";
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

      // Planned courses: a dotted trail ending in an X; courses under way in soft ink.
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
        trail(ctx, pts, PX.ink, true);
      }
      for (const f of p.fleets) {
        if (f.destination) trail(ctx, [toPixel(f.hex, SIZE), toPixel(f.destination, SIZE)], PX.inkSoft, true);
      }

      // Sightings: a cloud with "?" for a Glimpse, a dark ship for a Sighting or Full report.
      const labels: [string, number, number, string][] = [];
      for (const r of p.sightings) {
        const [px, py] = toPixel([r.q, r.r], SIZE);
        if (!inView(px, py)) continue;
        const age = Math.max(0, p.tide - r.tide);
        ctx.globalAlpha = p.layer === "intel" ? 1 : Math.max(0.35, 1 - age * 0.25);
        if (p.layer === "intel") labels.push([age === 0 ? "now" : `${age}T ago`, px, py + 11, age === 0 ? PX.enemy : PX.inkSoft]);
        if (r.fidelity === "glimpse") {
          drawSprite(ctx, "cloud", px, py + 3);
          labels.push(["?", px, py - 1, PX.ink]);
        } else {
          const flip = !!r.heading && r.heading[0] < 0;
          const cls = r.flagship ?? flagshipOf((r.ships ?? []).map((s) => s.class));
          drawSprite(ctx, shipSprite(cls), px, py + 5, { dark: true, flag: PX.enemy, flip });
          if ((r.count ?? 1) > 1) labels.push([`×${r.count}`, px + shipHalfWidth(cls) + 3, py - 7, PX.enemy]);
        }
        ctx.globalAlpha = 1;
      }

      // Observer, trade view: each voyage as a dotted line in its power's colour to where it's
      // bound, so goods can be seen flowing between islands and Free Ports.
      if (p.layer === "trade") {
        for (const t of p.traffic ?? []) {
          if (!t.trading || !t.heading) continue;
          const a = toPixel(t.hex, SIZE);
          const b = toPixel(t.heading, SIZE);
          if (!inView(a[0], a[1]) && !inView(b[0], b[1])) continue;
          ctx.save();
          ctx.strokeStyle = t.color;
          ctx.globalAlpha = 0.85;
          ctx.lineWidth = Math.max(1, 2 / zoom);
          ctx.setLineDash([5 / zoom, 3 / zoom]);
          ctx.beginPath();
          ctx.moveTo(a[0], a[1]);
          ctx.lineTo(b[0], b[1]);
          ctx.stroke();
          ctx.setLineDash([]);
          ctx.fillStyle = t.color; // the port it's bound for
          ctx.fillRect(Math.round(b[0]) - 2, Math.round(b[1]) - 2, 4, 4);
          ctx.restore();
        }
      }

      // Observer: every fleet afloat, in its power's colours; warfleets dark-hulled.
      // Fleets sharing a hex sit side by side, each as its biggest ship.
      const along = new Map<string, number>();
      for (const t of p.traffic ?? []) {
        const [cx, py] = toPixel(t.hex, SIZE);
        if (!inView(cx, py)) continue;
        const k = key(t.hex);
        const half = shipHalfWidth(t.flagship);
        const px = cx + (along.get(k) ?? 0);
        along.set(k, (along.get(k) ?? 0) + half * 2 + 6);
        const flip = !!t.heading && toPixel(t.heading, SIZE)[0] < cx;
        drawSprite(ctx, shipSprite(t.flagship), px, py + 5, { flag: t.color, dark: t.warships > 0, flip });
        if (t.ships > 1) labels.push([`×${t.ships}`, px + shipHalfWidth(t.flagship) + 3, py - 7, PX.ink]);
        // A laden ship carries a crate on the trade view.
        if (p.layer === "trade" && (t.laden ?? 0) > 0) drawSprite(ctx, "crate", px, py - 9);
      }

      // Own ships, gold pennants. Docked ships sit just off their island's shore.
      const byHex = new Map<string, OwnFleet[]>();
      for (const f of p.fleets) byHex.set(key(f.hex), [...(byHex.get(key(f.hex)) ?? []), f]);
      for (const group of byHex.values()) {
        // Each fleet is drawn as its biggest ship, side by side: a ship of the line dwarfs a sloop.
        let along = 0;
        group.forEach((f) => {
          const cls = flagshipOf(f.ships.map((s) => s.class));
          const half = shipHalfWidth(cls);
          let [px, py] = toPixel(f.hex, SIZE);
          if (!inView(px, py)) return;
          const place = f.docked_at ? R.places.get(f.docked_at) : undefined;
          if (place) {
            px += place.ex * place.s * 0.7 + 4 + along + half - 6;
            py += place.ey * place.s * 0.8 + 6;
          } else {
            px += along;
            py += 4;
          }
          along += half * 2 + 2;
          const destX = f.destination ? toPixel(f.destination, SIZE)[0] : px + 1;
          drawSprite(ctx, shipSprite(cls), px, py, { flip: destX < px });
          if (f.ships.length > 1) labels.push([`×${f.ships.length}`, px + half + 3, py - 7, PX.ink]);
          if (f.id === p.selectedFleet) brackets(ctx, px, py - 6, half + 2, 9);
        });
      }

      // Blockades: a dashed red ring of ships round the island, crossed swords above.
      for (const isl of p.islands) {
        if (!isl.blockade) continue;
        const [px, py] = toPixel(isl.hex, SIZE);
        if (!inView(px, py)) continue;
        ctx.save();
        ctx.setLineDash([4 / zoom, 3 / zoom]);
        ctx.strokeStyle = PX.enemy;
        ctx.lineWidth = 2 / zoom;
        ctx.beginPath();
        ctx.arc(px, py, SIZE * 0.92, 0, Math.PI * 2);
        ctx.stroke();
        ctx.restore();
        labels.push(["⚔", px, py - SIZE * 0.95, PX.enemy]);
      }

      // Selection: ink brackets round the hex (a hex outline while choosing a course).
      if (p.selected) {
        const [px, py] = toPixel(p.selected, SIZE);
        if (p.picking) {
          const cs = corners(px, py, SIZE);
          ctx.beginPath();
          ctx.moveTo(cs[0][0], cs[0][1]);
          for (let i = 1; i < 6; i++) ctx.lineTo(cs[i][0], cs[i][1]);
          ctx.closePath();
          ctx.strokeStyle = PX.ink;
          ctx.lineWidth = 2 / zoom;
          ctx.stroke();
        } else {
          brackets(ctx, px, py, SIZE, SIZE * 0.9);
        }
      }

      // Text in screen space, so it stays crisp: island names on parchment slips.
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      // Your own islands first, then Free Ports, then the rest; a name that would overlap
      // one already drawn is left off until you zoom in.
      const rank = (i: MapIsland) => (i.owner === p.me ? 0 : i.free_port ? 1 : 2);
      const drawn: [number, number, number, number][] = [];
      for (const isl of [...p.islands].sort((a, b) => rank(a) - rank(b))) {
        let text = isl.name;
        let sub: string | undefined;
        let swatch: string | undefined;
        if (p.layer === "political") {
          if (isl.party === null && !isl.free_port) continue;
          if (isl.party !== null) {
            const info = p.parties.find((x) => x.id === isl.party);
            swatch = partyColor(info, isl.party);
            text = info?.name ?? isl.owner_name ?? isl.name;
            if (zoom >= 3) sub = isl.name;
          }
        } else if (p.layer === "trade") {
          if (!p.ports.includes(isl.id)) continue;
          sub = p.prices.get(isl.id);
        } else {
          const show = isl.free_port || isl.owner === p.me || (zoom >= 2 && isl.settled) || zoom >= 4;
          if (!show) continue;
        }
        const pl = R.places.get(isl.id);
        if (!pl || !inView(pl.x, pl.y)) continue;
        const [sx, sy] = toScreen(pl.x, pl.y + pl.ey * pl.s + 3);
        const box = slipBox(ctx, text, sx, sy + 9, sub, !!swatch);
        if (drawn.some(([l, t, r, b]) => box[0] < r + 4 && box[2] > l - 4 && box[1] < b + 2 && box[3] > t - 2)) continue;
        drawn.push(box);
        slip(ctx, text, sx, sy + 9, sub, swatch);
      }
      ctx.font = FONT(18);
      for (const [t, x, y, c] of labels) {
        const [sx, sy] = toScreen(x, y);
        ctx.fillStyle = c;
        ctx.fillText(t, sx, sy);
      }
      if (p.charted && zoom <= 1) {
        ctx.font = FONT(20);
        ctx.fillStyle = PX.inkSoft;
        ctx.fillText("~ Uncharted waters ~", w / 2, 60);
      }
    };

    // --- input: drag to pan, wheel or pinch to zoom, tap to select ---
    const pointers = new Map<number, { x: number; y: number }>();
    let moved = 0;
    let pinch = 0;
    let pinched = false;

    const toWorld = (sx: number, sy: number): [number, number] => {
      const r = el.getBoundingClientRect();
      const { x, y, zoom } = cam.current;
      return [(sx - r.left - r.width / 2) / zoom + x, (sy - r.top - r.height / 2) / zoom + y];
    };
    const zoomTo = (sx: number, sy: number, zoom: number) => {
      const before = toWorld(sx, sy);
      cam.current.zoom = Math.min(6, Math.max(0.5, zoom));
      const after = toWorld(sx, sy);
      cam.current.x += before[0] - after[0];
      cam.current.y += before[1] - after[1];
    };

    const down = (e: PointerEvent) => {
      el.setPointerCapture(e.pointerId);
      pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
      if (pointers.size === 1) {
        moved = 0;
        pinched = false;
      }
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
        pinched = true;
        const [a, b] = [...pointers.values()];
        const d = Math.hypot(a.x - b.x, a.y - b.y);
        if (pinch > 0) zoomTo((a.x + b.x) / 2, (a.y + b.y) / 2, (cam.current.zoom * d) / pinch);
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
      if (pointers.size === 0 && pinched) {
        // settle on an even zoom step after a pinch
        zoomTo(e.clientX, e.clientY, nearest(cam.current.zoom));
        draw.current();
      }
    };
    const wheel = (e: WheelEvent) => {
      e.preventDefault();
      const i = LEVELS.indexOf(nearest(cam.current.zoom));
      const next = LEVELS[Math.min(LEVELS.length - 1, Math.max(0, i + (e.deltaY < 0 ? 1 : -1)))];
      zoomTo(e.clientX, e.clientY, next);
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

/** A dotted trail of square dots between points, ending in an X. */
function trail(ctx: CanvasRenderingContext2D, pts: [number, number][], color: string, cross: boolean) {
  ctx.fillStyle = color;
  for (let i = 1; i < pts.length; i++) {
    const [ax, ay] = pts[i - 1];
    const [bx, by] = pts[i];
    const len = Math.hypot(bx - ax, by - ay);
    for (let d = 6; d < len - 3; d += 5) {
      ctx.fillRect(Math.round(ax + ((bx - ax) * d) / len) - 1, Math.round(ay + ((by - ay) * d) / len) - 1, 2, 2);
    }
  }
  if (!cross) return;
  const [ex, ey] = pts[pts.length - 1].map(Math.round);
  ctx.fillStyle = PX.enemy;
  for (let k = -3; k <= 3; k++) {
    ctx.fillRect(ex + k, ey + k, 1, 1);
    ctx.fillRect(ex + k, ey - k, 1, 1);
  }
}

/** Four ink corner brackets round a point. */
function brackets(ctx: CanvasRenderingContext2D, x: number, y: number, hw: number, hh: number) {
  x = Math.round(x);
  y = Math.round(y);
  ctx.fillStyle = PX.ink;
  const L = 4;
  for (const [sx, sy] of [
    [-1, -1],
    [1, -1],
    [-1, 1],
    [1, 1],
  ]) {
    const cx = x + sx * hw;
    const cy = y + sy * hh;
    ctx.fillRect(sx < 0 ? cx : cx - L + 1, cy, L, 1);
    ctx.fillRect(cx, sy < 0 ? cy : cy - L + 1, 1, L);
  }
}

function slipSize(ctx: CanvasRenderingContext2D, text: string, sub?: string, swatch = false): [number, number] {
  ctx.font = FONT(18);
  let w = Math.ceil(ctx.measureText(text).width) + 10 + (swatch ? 12 : 0);
  if (sub) {
    ctx.font = FONT(16);
    w = Math.max(w, Math.ceil(ctx.measureText(sub).width) + 10);
  }
  return [w, sub ? 30 : 16];
}

function slipBox(
  ctx: CanvasRenderingContext2D,
  text: string,
  x: number,
  y: number,
  sub?: string,
  swatch = false,
): [number, number, number, number] {
  const [w, h] = slipSize(ctx, text, sub, swatch);
  return [x - w / 2, y - 8, x + w / 2, y - 8 + h];
}

/** A parchment name slip with an ink border, in screen pixels; optionally a colour swatch
 *  before the name and a second, smaller line. */
function slip(ctx: CanvasRenderingContext2D, text: string, x: number, y: number, sub?: string, swatch?: string) {
  const [w, h] = slipSize(ctx, text, sub, !!swatch);
  const l = Math.round(x - w / 2);
  const t = Math.round(y - 8);
  ctx.fillStyle = PX.ink;
  ctx.fillRect(l - 1, t - 1, w + 2, h + 2);
  ctx.fillStyle = PX.parchment;
  ctx.fillRect(l, t, w, h);
  let tx = x;
  if (swatch) {
    ctx.fillStyle = PX.ink;
    ctx.fillRect(l + 4, t + 3, 10, 10);
    ctx.fillStyle = swatch;
    ctx.fillRect(l + 5, t + 4, 8, 8);
    tx += 6;
  }
  ctx.font = FONT(18);
  ctx.fillStyle = PX.ink;
  ctx.fillText(text, tx, y + 1);
  if (sub) {
    ctx.font = FONT(16);
    ctx.fillStyle = PX.inkSoft;
    ctx.fillText(sub, x, y + 15);
  }
}

