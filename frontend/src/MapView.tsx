// The hex map (docs/12 12.5): pan by dragging, zoom with the wheel or a pinch, tap a hex
// to select it. Drawn with Canvas 2D; everything shown comes from the fogged API.

import { useEffect, useRef } from "react";
import type { MapIsland, Order, OwnFleet, Report } from "./api";
import { type Hex, corners, disk, fromPixel, key, toPixel } from "./hex";

const SIZE = 16; // hex size in world pixels at zoom 1

export interface MapProps {
  radius: number;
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

function css(name: string): string {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}

/** A stable colour per captain, so rivals are told apart. */
function ownerColor(id: number): string {
  const hue = (id * 137.508) % 360;
  return `hsl(${hue.toFixed(0)} 45% 52%)`;
}

export function MapView(props: MapProps) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const cam = useRef<Camera>({ x: 0, y: 0, zoom: 1.4 });
  const latest = useRef(props);
  latest.current = props;
  const draw = useRef<() => void>(() => {});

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

  useEffect(() => {
    const el = canvas.current;
    if (!el) return;
    const ctx = el.getContext("2d");
    if (!ctx) return;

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
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.fillStyle = css("--storm");
      ctx.fillRect(0, 0, w, h);
      ctx.setTransform(dpr * zoom, 0, 0, dpr * zoom, dpr * (w / 2 - cx * zoom), dpr * (h / 2 - cy * zoom));

      const hexPath = (hx: Hex, inset = 0) => {
        const [px, py] = toPixel(hx, SIZE);
        const cs = corners(px, py, SIZE - inset);
        ctx.beginPath();
        ctx.moveTo(cs[0][0], cs[0][1]);
        for (let i = 1; i < 6; i++) ctx.lineTo(cs[i][0], cs[i][1]);
        ctx.closePath();
      };

      // Sea within the Storm Wall.
      const sea = css("--sea");
      const grid = css("--grid");
      ctx.lineWidth = 1 / zoom;
      for (const hx of disk(p.radius)) {
        hexPath(hx);
        ctx.fillStyle = sea;
        ctx.fill();
        if (zoom > 0.9) {
          ctx.strokeStyle = grid;
          ctx.stroke();
        }
      }

      // Islands.
      const font = (px: number) => `${px / zoom}px system-ui, sans-serif`;
      for (const isl of p.islands) {
        hexPath(isl.hex, 1.5);
        ctx.fillStyle = isl.free_port
          ? css("--port")
          : isl.owner === p.me
            ? css("--mine")
            : isl.owner !== null
              ? ownerColor(isl.owner)
              : css("--land");
        ctx.fill();
        if (isl.owner === p.me) {
          ctx.lineWidth = 2.5 / zoom;
          ctx.strokeStyle = css("--mine-edge");
          ctx.stroke();
        }
      }

      // Sightings: solid for Full, ringed for Sighting, faint "?" for a Glimpse; fading with age.
      for (const r of p.sightings) {
        const [px, py] = toPixel([r.q, r.r], SIZE);
        const age = Math.max(0, p.tide - r.tide);
        ctx.globalAlpha = Math.max(0.25, 1 - age * 0.25);
        ctx.strokeStyle = css("--enemy");
        ctx.fillStyle = css("--enemy");
        ctx.lineWidth = 2 / zoom;
        ctx.beginPath();
        ctx.arc(px, py, SIZE * 0.45, 0, Math.PI * 2);
        if (r.fidelity === "full") ctx.fill();
        else {
          if (r.fidelity === "glimpse") ctx.setLineDash([3 / zoom, 3 / zoom]);
          ctx.stroke();
          ctx.setLineDash([]);
        }
        if (r.heading) {
          const [hx2, hy2] = toPixel([r.q + r.heading[0], r.r + r.heading[1]], SIZE);
          ctx.beginPath();
          ctx.moveTo(px, py);
          ctx.lineTo(px + (hx2 - px) * 0.7, py + (hy2 - py) * 0.7);
          ctx.stroke();
        }
        ctx.fillStyle = r.fidelity === "full" ? css("--sea") : css("--enemy");
        ctx.font = font(10);
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(r.fidelity === "glimpse" ? "?" : String(r.count ?? "?"), px, py);
        ctx.globalAlpha = 1;
      }

      // Planned courses (move orders not yet resolved).
      const islandHex = new Map(p.islands.map((i) => [i.id, i.hex] as [number, Hex]));
      for (const o of p.pending) {
        if (o.type !== "move") continue;
        const f = p.fleets.find((x) => x.id === o.fleet);
        if (!f) continue;
        let [lx, ly] = toPixel(f.hex, SIZE);
        ctx.strokeStyle = css("--accent");
        ctx.lineWidth = 2 / zoom;
        ctx.setLineDash([6 / zoom, 4 / zoom]);
        ctx.beginPath();
        ctx.moveTo(lx, ly);
        for (const w of o.to as unknown[]) {
          const hx = Array.isArray(w) ? (w as Hex) : islandHex.get((w as { island: number }).island);
          if (!hx) continue;
          [lx, ly] = toPixel(hx, SIZE);
          ctx.lineTo(lx, ly);
        }
        ctx.stroke();
        ctx.setLineDash([]);
      }

      // Own fleets, with a line to their destination; a number when several share a hex.
      const stacked = new Map<string, number>();
      for (const f of p.fleets) stacked.set(key(f.hex), (stacked.get(key(f.hex)) ?? 0) + 1);
      for (const f of p.fleets) {
        const [px, py] = toPixel(f.hex, SIZE);
        if (f.destination) {
          const [dx, dy] = toPixel(f.destination, SIZE);
          ctx.strokeStyle = css("--route");
          ctx.lineWidth = 1.5 / zoom;
          ctx.setLineDash([4 / zoom, 3 / zoom]);
          ctx.beginPath();
          ctx.moveTo(px, py);
          ctx.lineTo(dx, dy);
          ctx.stroke();
          ctx.setLineDash([]);
        }
        const s = SIZE * (f.docked_at ? 0.35 : 0.5);
        const ox = f.docked_at ? SIZE * 0.45 : 0;
        ctx.beginPath();
        ctx.moveTo(px + ox, py - s);
        ctx.lineTo(px + ox + s * 0.8, py + s * 0.7);
        ctx.lineTo(px + ox - s * 0.8, py + s * 0.7);
        ctx.closePath();
        ctx.fillStyle = f.id === p.selectedFleet ? css("--accent") : css("--fleet");
        ctx.fill();
        ctx.lineWidth = 1 / zoom;
        ctx.strokeStyle = css("--sea");
        ctx.stroke();
        const n = stacked.get(key(f.hex)) ?? 1;
        if (n > 1) {
          ctx.fillStyle = css("--label");
          ctx.font = font(9);
          ctx.textAlign = "left";
          ctx.textBaseline = "bottom";
          ctx.fillText(`×${n}`, px + ox + s * 0.6, py - s * 0.3);
        }
      }

      // Labels.
      if (zoom > 1.1) {
        ctx.font = font(11);
        ctx.textAlign = "center";
        ctx.textBaseline = "top";
        for (const isl of p.islands) {
          if (!isl.free_port && isl.owner !== p.me && zoom < 2) continue;
          const [px, py] = toPixel(isl.hex, SIZE);
          ctx.fillStyle = css("--label");
          ctx.fillText(isl.name, px, py + SIZE * 0.95);
        }
      }

      // Selection.
      if (p.selected) {
        hexPath(p.selected);
        ctx.lineWidth = 2.5 / zoom;
        ctx.strokeStyle = p.picking ? css("--route") : css("--accent");
        ctx.stroke();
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
    const scheme = window.matchMedia("(prefers-color-scheme: dark)");
    const redraw = () => draw.current();
    scheme.addEventListener("change", redraw);
    draw.current();
    return () => {
      el.removeEventListener("pointerdown", down);
      el.removeEventListener("pointermove", move);
      el.removeEventListener("pointerup", up);
      el.removeEventListener("pointercancel", up);
      el.removeEventListener("wheel", wheel);
      ro.disconnect();
      scheme.removeEventListener("change", redraw);
    };
  }, []);

  useEffect(() => draw.current());

  return <canvas ref={canvas} className="map" aria-label="Sea chart" />;
}
