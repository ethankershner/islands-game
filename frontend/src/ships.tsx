// Ships up close: a class's portrait, what it's for, and its numbers. Opened from a fleet card,
// a sighting, the shipwright or the observer's fleet list.
import { useEffect, useRef, useState } from "react";
import type { Rules } from "./api";
import { PX, shipSprite, sprite, title } from "./pixel";

type ShipDef = Rules["ships"][string];

/** What a class is for, in a word: drawn from its numbers, as the server's own warship test. */
export function shipKind(d: ShipDef | undefined): "warship" | "trader" | "settler ship" | "siege ship" | "scout" | "ship" {
  if (!d) return "ship";
  if (d.colonists > 0) return "settler ship";
  if (d.bombard > 0) return "siege ship";
  if (d.guns >= 10) return "warship";
  if (d.cargo >= 100) return "trader";
  return "scout";
}

/** The class's sprite, scaled up with hard pixels. */
export function ShipPortrait({ cls, flag, dark, scale = 3 }: { cls?: string | null; flag?: string; dark?: boolean; scale?: number }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const s = sprite(shipSprite(cls), { flag, dark });
  useEffect(() => {
    const c = ref.current;
    if (!c) return;
    const ctx = c.getContext("2d")!;
    ctx.imageSmoothingEnabled = false;
    ctx.clearRect(0, 0, c.width, c.height);
    ctx.drawImage(s.canvas, 0, 0, c.width, c.height);
  }, [s]);
  return (
    <canvas
      ref={ref}
      className="ship-portrait"
      width={s.canvas.width * scale}
      height={s.canvas.height * scale}
      role="img"
      aria-label={title(cls ?? "ship")}
    />
  );
}

function Bar({ pct }: { pct: number }) {
  const col = pct > 66 ? "#4a6a30" : pct > 33 ? "#a8782c" : PX.enemy;
  return (
    <span className="hull-bar" title={`hull ${pct}%`}>
      <span style={{ width: `${Math.max(0, Math.min(100, pct))}%`, background: col }} />
    </span>
  );
}

/** One ship (or a class seen from afar) in full. hull is current hull points, when known. */
export function ShipDetail({
  cls,
  rules,
  name,
  hull,
  hullPct,
  crew,
  flag,
  dark,
}: {
  cls: string;
  rules: Rules;
  name?: string;
  hull?: number;
  hullPct?: number;
  crew?: number;
  flag?: string;
  dark?: boolean;
}) {
  const d = rules.ships[cls];
  const pct = hullPct ?? (d && hull !== undefined ? Math.round((hull * 100) / d.hull) : undefined);
  return (
    <div className="ship-detail">
      <div className="ship-detail-head">
        <ShipPortrait cls={cls} flag={flag} dark={dark} scale={4} />
        <div>
          <b>{name ?? title(cls)}</b>
          {name && <div className="muted small">{title(cls)}</div>}
          <span className={`tag ${shipKind(d) === "warship" || shipKind(d) === "siege ship" ? "tag-war" : ""}`}>{shipKind(d)}</span>
        </div>
      </div>
      {d?.role && <p className="small">{d.role}</p>}
      {pct !== undefined && (
        <p className="small">
          Condition <Bar pct={pct} /> {hull !== undefined && d ? `${hull}/${d.hull}` : `${pct}%`}
          {crew !== undefined && d && ` · crew ${crew}/${d.crew}`}
        </p>
      )}
      {d ? (
        <div className="stats ship-stats">
          <span>Guns {d.guns}</span>
          <span>Hull {d.hull}</span>
          <span>Speed {d.speed}</span>
          <span>Cargo {d.cargo}</span>
          <span>Crew {d.crew}</span>
          {d.marines !== undefined && <span>Marines {d.marines}</span>}
          {d.bombard > 0 && <span>Mortars {d.bombard}</span>}
          {d.colonists > 0 && <span>Colonists {d.colonists}</span>}
          {d.upkeep !== undefined && <span>Upkeep {d.upkeep}/T</span>}
          <span>Yard L{d.shipyard_level}</span>
        </div>
      ) : (
        <p className="muted small">An unknown class.</p>
      )}
    </div>
  );
}

export interface ShipRow {
  key: string | number;
  cls: string;
  name?: string;
  hull?: number;
  hullPct?: number;
  crew?: number;
}

/** A fleet's ships as a list; click one to open it. */
export function ShipList({ ships, rules, flag, dark }: { ships: ShipRow[]; rules: Rules; flag?: string; dark?: boolean }) {
  const [open, setOpen] = useState<string | number | null>(null);
  return (
    <ul className="ship-list">
      {ships.map((s) => {
        const d = rules.ships[s.cls];
        const pct = s.hullPct ?? (d && s.hull !== undefined ? Math.round((s.hull * 100) / d.hull) : undefined);
        const isOpen = open === s.key;
        return (
          <li key={s.key}>
            <button
              className={isOpen ? "ship-row open" : "ship-row"}
              aria-expanded={isOpen}
              onClick={(e) => {
                e.stopPropagation();
                setOpen(isOpen ? null : s.key);
              }}
            >
              <ShipPortrait cls={s.cls} flag={flag} dark={dark} scale={2} />
              <span className="ship-row-name">
                {s.name ?? title(s.cls)}
                {s.name && <span className="muted small"> {title(s.cls)}</span>}
              </span>
              {pct !== undefined && <Bar pct={pct} />}
            </button>
            {isOpen && (
              <ShipDetail cls={s.cls} rules={rules} name={s.name} hull={s.hull} hullPct={s.hullPct} crew={s.crew} flag={flag} dark={dark} />
            )}
          </li>
        );
      })}
    </ul>
  );
}
