// A building's pixel sprite, framed for menus and cards.

import { useEffect, useRef } from "react";
import { PX, sprite } from "./pixel";

const CW = 28;
const CH = 22;

export function BuildingIcon({ type, size = 56 }: { type: string; size?: number }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const name = type === "hall" ? "hall1" : type;
  useEffect(() => {
    const c = ref.current;
    if (!c) return;
    const ctx = c.getContext("2d")!;
    const s = sprite(name);
    ctx.fillStyle = PX.grass.flat;
    ctx.fillRect(0, 0, CW, CH);
    ctx.fillStyle = PX.dirt;
    ctx.fillRect(3, CH - 4, CW - 6, 3);
    ctx.drawImage(s.canvas, Math.round(CW / 2 - s.ax), Math.round(CH - 2 - s.ay));
  }, [name]);
  return (
    <canvas ref={ref} width={CW} height={CH} className="icon" style={{ width: size, height: (size * CH) / CW }} aria-hidden="true" />
  );
}

/** Any sprite on a parchment tile, scaled up crisply (achievement badges and the like). */
export function SpriteIcon({ name, scale = 3, dim = false, label }: { name: string; scale?: number; dim?: boolean; label?: string }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const s = sprite(name);
  const w = Math.max(s.canvas.width, 9) + 4;
  const h = Math.max(s.canvas.height, 9) + 4;
  useEffect(() => {
    const c = ref.current;
    if (!c) return;
    const ctx = c.getContext("2d")!;
    ctx.clearRect(0, 0, w, h);
    ctx.drawImage(s.canvas, Math.round((w - s.canvas.width) / 2), Math.round((h - s.canvas.height) / 2));
  }, [name, s, w, h]);
  return (
    <canvas
      ref={ref}
      width={w}
      height={h}
      className={`badge-icon${dim ? " dim" : ""}`}
      style={{ width: w * scale, height: h * scale }}
      role={label ? "img" : undefined}
      aria-label={label}
      aria-hidden={label ? undefined : true}
    />
  );
}
