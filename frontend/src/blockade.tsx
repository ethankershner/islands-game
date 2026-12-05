/** Blockades: a list of sieges, and one followed Tide by Tide (rules/blockade.py). */

import { useEffect, useMemo, useRef, useState } from "react";
import { api, type BlockadeDetail, type BlockadeShip, type BlockadeSummary, type BlockadeTide } from "./api";
import { LineChart } from "./charts";

const OUTCOME: Record<string, string> = {
  taken: "surrendered",
  fell: "fell",
  broken: "broken",
  lifted: "lifted",
};

/** A ship's condition as a colour, from sound to sinking. */
export function hullColor(frac: number): string {
  if (frac >= 0.75) return "#4f6b34";
  if (frac >= 0.5) return "#b8862a";
  if (frac >= 0.25) return "#b8562a";
  return "#8a2418";
}

function title(s: BlockadeSummary): string {
  return `${s.attacker_name} blockades ${s.island_name}`;
}

/** Who is winning (or who won), in a sentence. */
export function verdict(s: BlockadeSummary, last?: BlockadeTide): string {
  if (s.end !== null) {
    switch (s.outcome) {
      case "taken":
        return `${s.island_name} surrendered to ${s.winner_name ?? s.attacker_name} on Tide ${s.end}.`;
      case "fell":
        return `${s.island_name} fell on Tide ${s.end} before the siege was done.`;
      case "broken":
        return `${s.defender_name} broke the blockade on Tide ${s.end}: the blockaders were sunk or driven off.`;
      default:
        return `The blockaders sailed away on Tide ${s.end}${s.tribute ? ` with ${s.tribute} gold in tribute` : ""}.`;
    }
  }
  const why: string[] = [];
  if (last?.contested) why.push("a sea battle is being fought for the harbour");
  if (last && last.food <= 0) why.push("the island is starving");
  if (last && last.fort === 0) why.push("its fort is silenced");
  else if (last && last.fort !== null && last.fort > 50) why.push("its fort still stands");
  if (s.progress >= 100)
    why.push(s.tribute ? "it has paid tribute and waits for marines to take it" : "it is ready to surrender");
  const lead = s.leading === "defender" ? `${s.defender_name} is holding out` : `${s.attacker_name} is winning`;
  return `${lead}: ${s.progress}% of the way to surrender${why.length ? `; ${why.join(", ")}` : ""}.`;
}

function ProgressBar({ value, max = 100 }: { value: number; max?: number }) {
  const pct = Math.max(0, Math.min(100, (100 * value) / max));
  return (
    <div className="siege-bar" role="progressbar" aria-valuenow={value} aria-valuemin={0} aria-valuemax={max}>
      <div className="siege-fill" style={{ width: `${pct}%` }} />
      <span className="siege-label">{Math.round(pct)}% to surrender</span>
    </div>
  );
}

export function BlockadeList({
  rows,
  onOpen,
  empty = "No blockades you know of.",
}: {
  rows: BlockadeSummary[] | null;
  onOpen: (id: number) => void;
  empty?: string;
}) {
  if (rows === null) return <p className="muted">Loading blockades…</p>;
  if (rows.length === 0) return <p className="muted">{empty}</p>;
  return (
    <ul className="list blockades">
      {rows.map((r) => (
        <li key={r.id}>
          <button className="link" onClick={() => onOpen(r.id)}>
            {title(r)}
          </button>{" "}
          <span className="muted">
            ({r.defender_name}) since T{r.start}
          </span>
          {r.end === null ? (
            <>
              <span className="tag tag-war">ongoing</span>
              <div className="siege-mini" title={`${r.progress}% to surrender`}>
                <div style={{ width: `${r.progress}%` }} />
              </div>
            </>
          ) : (
            <span className={r.outcome === "taken" ? "tag tag-war" : "tag"}>
              {OUTCOME[r.outcome ?? "lifted"]} T{r.end}
            </span>
          )}
        </li>
      ))}
    </ul>
  );
}

/** Every ship that took part, in order of first appearance, attackers first. */
function shipRoster(history: BlockadeTide[]): BlockadeShip[] {
  const seen = new Map<number, BlockadeShip>();
  for (const h of history) for (const s of h.ships) if (!seen.has(s.id)) seen.set(s.id, s);
  const all = [...seen.values()];
  return [...all.filter((s) => s.side === "a"), ...all.filter((s) => s.side === "d")];
}

/** A ship's hull Tide by Tide: a number, or "gone" once it vanishes (sunk, struck or sailed). */
function hullAt(h: BlockadeTide, id: number): BlockadeShip | undefined {
  return h.ships.find((s) => s.id === id);
}

function DamageGrid({ history, pick, onPick }: { history: BlockadeTide[]; pick: number; onPick: (i: number) => void }) {
  const roster = useMemo(() => shipRoster(history), [history]);
  const wrap = useRef<HTMLDivElement>(null);
  // Open on the latest Tides: long blockades run off the right edge.
  useEffect(() => {
    if (wrap.current) wrap.current.scrollLeft = wrap.current.scrollWidth;
  }, [history.length]);
  const firstSeen = useMemo(() => {
    const m = new Map<number, number>();
    history.forEach((h, i) => h.ships.forEach((s) => (m.has(s.id) ? null : m.set(s.id, i))));
    return m;
  }, [history]);
  if (roster.length === 0) return <p className="muted">No ships on the record.</p>;
  return (
    <div className="dmg-wrap" ref={wrap}>
      <table className="dmg">
        <thead>
          <tr>
            <th className="dmg-name">Ship</th>
            {history.map((h, i) => (
              <th
                key={h.t}
                className={i === pick ? "dmg-col picked" : "dmg-col"}
                onClick={() => onPick(i)}
                title={`Tide ${h.t}`}
              >
                {i === 0 || i === history.length - 1 || i === pick || h.t % 5 === 0 ? h.t : ""}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {roster.map((s, row) => (
            <tr key={s.id} className={row > 0 && s.side !== roster[row - 1].side ? "dmg-split" : undefined}>
              <th
                className="dmg-name"
                title={`${s.cls.replace(/_/g, " ")} · ${s.side === "a" ? "blockade" : "defence"}`}
              >
                <span className={s.side === "a" ? "side-a" : "side-d"}>{s.side === "a" ? "⚔︎" : "⚓︎"}</span> {s.name}
              </th>
              {history.map((h, i) => {
                const cur = hullAt(h, s.id);
                const before = i >= (firstSeen.get(s.id) ?? 0);
                let cls = "dmg-cell";
                let style: React.CSSProperties | undefined;
                let text = "";
                let tip = `T${h.t}: `;
                if (cur) {
                  const f = cur.hull / cur.max;
                  style = { background: hullColor(f) };
                  tip += `${cur.hull}/${cur.max} hull`;
                } else if (before) {
                  const prev = i > 0 ? hullAt(history[i - 1], s.id) : undefined;
                  cls += " gone";
                  text = prev ? "✕" : "";
                  tip += "gone (sunk, struck, or sailed off)";
                } else {
                  cls += " absent";
                  tip += "not yet here";
                }
                if (i === pick) cls += " picked";
                return (
                  <td key={h.t} className={cls} style={style} title={tip} onClick={() => onPick(i)}>
                    {text}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function TideDetail({ h, prev }: { h: BlockadeTide; prev?: BlockadeTide }) {
  const lost = prev ? prev.ships.filter((s) => !h.ships.some((x) => x.id === s.id)) : [];
  return (
    <div className="tide-detail">
      <h4>Tide {h.t}</h4>
      <div className="siege-stats">
        <span>
          Progress <b>{h.progress}%</b>
          {h.gain ? <span className="muted"> (+{h.gain})</span> : null}
        </span>
        <span>Food {h.food}</span>
        <span>People {h.pop}</span>
        <span>Happiness {h.happiness}</span>
        {h.fort !== null && <span>Fort {h.fort}%</span>}
        {h.contested && <span className="tag tag-war">contested</span>}
      </div>
      <ul className="hull-bars">
        {h.ships.map((s) => {
          const was = prev?.ships.find((x) => x.id === s.id);
          const dmg = was ? was.hull - s.hull : 0;
          return (
            <li key={s.id}>
              <span className={s.side === "a" ? "side-a" : "side-d"}>{s.side === "a" ? "⚔︎" : "⚓︎"}</span>
              <span className="hb-name">{s.name}</span>
              <span className="hb">
                <span
                  style={{
                    width: `${(100 * s.hull) / s.max}%`,
                    background: hullColor(s.hull / s.max),
                  }}
                />
              </span>
              <span className="hb-num">
                {s.hull}/{s.max}
                {dmg > 0 && <span className="error"> −{dmg}</span>}
              </span>
            </li>
          );
        })}
        {lost.map((s) => (
          <li key={s.id} className="muted lost">
            ✕ {s.name} is gone
          </li>
        ))}
      </ul>
      {h.events.length > 0 ? (
        <ul className="list events">
          {h.events.map((e, i) => (
            <li key={i}>{e}</li>
          ))}
        </ul>
      ) : (
        <p className="muted">A quiet Tide.</p>
      )}
    </div>
  );
}

export function BlockadePanel({
  id,
  pid,
  tide,
  onBack,
  onProfile,
}: {
  id: number;
  pid?: number;
  tide: number;
  onBack: () => void;
  onProfile?: (id: number) => void;
}) {
  const [bl, setBl] = useState<BlockadeDetail | null>(null);
  const [err, setErr] = useState("");
  const [pick, setPick] = useState<number | null>(null);
  useEffect(() => {
    let live = true;
    api
      .blockade(id, pid)
      .then((d) => live && (setBl(d), setErr("")))
      .catch((e: Error) => live && setErr(e.message));
    return () => {
      live = false;
    };
  }, [id, pid, tide]);
  if (err) return <p className="error">{err}</p>;
  if (!bl) return <p className="muted">Reading the log…</p>;
  const hist = bl.history;
  const last = hist[hist.length - 1];
  const at = pick === null || pick >= hist.length ? hist.length - 1 : pick;
  const points = hist.map((h) => ({ tide: h.t, ...h }));
  const name = (pidX: number, label: string) =>
    onProfile ? (
      <button className="link" onClick={() => onProfile(pidX)}>
        {label}
      </button>
    ) : (
      <b>{label}</b>
    );
  return (
    <div className="blockade-view">
      <button onClick={onBack}>← Back</button>
      <h2>Blockade of {bl.island_name}</h2>
      <p>
        {name(bl.attacker, bl.attacker_name)} against {name(bl.defender, bl.defender_name)} · since Tide {bl.start}
        {bl.end !== null && <> · ended Tide {bl.end}</>}{" "}
        {bl.end === null ? (
          <span className="tag tag-war">ongoing</span>
        ) : (
          <span className={bl.outcome === "taken" ? "tag tag-war" : "tag"}>{OUTCOME[bl.outcome ?? "lifted"]}</span>
        )}
      </p>
      <ProgressBar value={bl.progress} max={bl.surrender_at} />
      <p className={`verdict ${bl.leading === "defender" ? "def" : "att"}`}>{verdict(bl, last)}</p>
      <div className="siege-stats">
        <span>
          Blockade power <b className="side-a">{last?.attack_power ?? 0}</b>
        </span>
        <span>
          Defence <b className="side-d">{last?.defence_power ?? 0}</b>
        </span>
        <span>
          Ships {bl.ships_a} vs {bl.ships_d}
        </span>
        {bl.tribute ? <span>Tribute paid: {bl.tribute} gold</span> : null}
      </div>

      <h4>Siege progress</h4>
      <LineChart
        history={points}
        max={100}
        height={70}
        empty="One Tide so far."
        series={[{ name: "progress", color: "#8a2418", get: (p) => p.progress }]}
      />
      <h4>Strength: blockade vs defence</h4>
      <LineChart
        history={points}
        height={80}
        empty="One Tide so far."
        series={[
          { name: "blockade", color: "#8a2418", get: (p) => p.attack_power },
          { name: "defence", color: "#3a2410", get: (p) => p.defence_power },
        ]}
      />
      <div className="chart-key">
        <span>
          <span className="swatch" style={{ background: "#8a2418" }} /> blockade
        </span>
        <span>
          <span className="swatch" style={{ background: "#3a2410" }} /> defence (ships + fort)
        </span>
      </div>
      <h4>The island: food and people</h4>
      <LineChart
        history={points}
        height={70}
        empty="One Tide so far."
        series={[
          { name: "food", color: "#b8862a", get: (p) => p.food },
          { name: "people", color: "#3a2410", get: (p) => p.pop },
        ]}
      />
      <div className="chart-key">
        <span>
          <span className="swatch" style={{ background: "#b8862a" }} /> food in store
        </span>
        <span>
          <span className="swatch" style={{ background: "#3a2410" }} /> people
        </span>
      </div>

      <h4>Damage to the ships, Tide by Tide</h4>
      <p className="muted small">
        ⚔&#xFE0E; blockade, ⚓&#xFE0E; defence. Green is sound, red is sinking, ✕ gone. Click a Tide to read it.
      </p>
      <DamageGrid history={hist} pick={at} onPick={setPick} />
      {last && <TideDetail h={hist[at]} prev={at > 0 ? hist[at - 1] : undefined} />}
    </div>
  );
}
