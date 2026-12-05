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
