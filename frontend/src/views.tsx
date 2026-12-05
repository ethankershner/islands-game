// Panels for the chart's views: the Powers (political), captain profiles, and Trade.

import { useEffect, useState } from "react";
import { api, type Captain, type Party, type PlayerView, type PriceRow, type Profile, type Relation } from "./api";
import { SpriteIcon } from "./buildings";
import { partyColor } from "./chartLayers";
import type { Hex } from "./hex";
import { MarketPanel, type Submit } from "./panels";
import { title } from "./pixel";

const RELATION: Record<Relation, string> = { you: "you", ally: "ally", war: "AT WAR", neutral: "neutral" };

/** Which sprite stands for each achievement. */
const BADGE: Record<string, string> = {
  settler: "flag",
  archipelago: "tinyhouse2",
  thalassocrat: "ship",
  giant: "hill",
  builder: "hall1",
  exchange: "coin",
  conqueror: "swords",
  blooded: "cannon",
  founder: "banner",
  peacemaker: "cloud",
  honest: "lighthouse",
};

function Swatch({ color }: { color: string }) {
  return <span className="swatch" style={{ background: color }} aria-hidden="true" />;
}

function Tag({ r }: { r?: Relation }) {
  if (!r) return null;
  return <span className={`tag tag-${r}`}>{RELATION[r]}</span>;
}

/** The political chart's panel: the powers on your chart, then every captain. */
export function PowersPanel({
  pid,
  tide,
  parties,
  onProfile,
}: {
  pid: number;
  tide: number;
  parties: Party[];
  onProfile: (id: number) => void;
}) {
  const [caps, setCaps] = useState<Captain[] | null>(null);
  useEffect(() => {
    api.captains().then(setCaps, () => setCaps([]));
  }, [tide]);
  const nameOf = (id: number) => caps?.find((c) => c.id === id)?.name ?? `Captain ${id}`;
  const others = (caps ?? []).filter((c) => c.islands.length > 0).sort((a, b) => b.islands.length - a.islands.length);
  return (
    <div>
      <div className="row">
        <button onClick={() => onProfile(pid)}>Your profile</button>
      </div>
      <h2>Powers on your chart</h2>
      {parties.length === 0 && <p className="muted">No flags on the waters you've charted yet.</p>}
      <ul className="list">
        {parties.map((p) => (
          <li key={p.id} className="power">
            <span>
              <Swatch color={partyColor(p, p.id)} /> <b>{p.name}</b> <Tag r={p.relation} />
              <br />
              <span className="muted">
                {p.islands} island{p.islands === 1 ? "" : "s"} charted
                {p.faction ? " · faction: " : ""}
              </span>
              {p.faction &&
                p.captains.map((c, i) => (
                  <span key={c}>
                    {i > 0 && ", "}
                    <button className="link" onClick={() => onProfile(c)}>
                      {nameOf(c)}
                    </button>
                  </span>
                ))}
            </span>
            {!p.faction && <button onClick={() => onProfile(p.captains[0] ?? p.id)}>Profile</button>}
          </li>
        ))}
      </ul>
      <h4>All captains by islands held</h4>
      {!caps && <p className="muted">Loading…</p>}
      <ul className="list">
        {others.map((c) => (
          <li key={c.id} className="clickable" onClick={() => onProfile(c.id)}>
            <span>
              {c.name}
              {c.npc && <span className="muted"> (NPC)</span>}
              {c.party !== c.name && <span className="muted"> · {c.party}</span>}
            </span>
            <span>
              {c.islands.length}
              {c.at_war_with.length > 0 && <span className="tag tag-war">war</span>}
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}

/** A captain's public profile; your own has an editable bio. */
export function ProfilePanel({
  cid,
  pid,
  tide,
  onBack,
  onFocus,
  onWrite,
}: {
  cid: number;
  /** The viewing captain; null for the observer. */
  pid: number | null;
  tide: number;
  onBack: () => void;
  onFocus: (h: Hex) => void;
  onWrite: (id: number) => void;
}) {
  const [p, setP] = useState<Profile | null>(null);
  const [err, setErr] = useState("");
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState("");
  useEffect(() => {
    setP(null);
    setEditing(false);
    api.profile(cid, pid ?? undefined).then(setP, (e: Error) => setErr(e.message));
  }, [cid, pid, tide]);
  if (err) return <p className="error">{err}</p>;
  if (!p) return <p className="muted">Loading…</p>;
  const earned = p.achievements.filter((a) => a.earned).length;
  const save = async () => {
    if (pid === null) return;
    const r = await api.setBio(pid, draft);
    setP({ ...p, bio: r.bio });
    setEditing(false);
  };
  return (
    <div className="profile">
      <button onClick={onBack}>← Back</button>
      <h2>
        {p.name} <Tag r={p.relation} />
      </h2>
      <p className="muted">
        {p.npc ? "NPC captain" : "Captain"}
        {p.faction ? ` of the ${p.faction.type} ${p.faction.name}` : ", sailing alone"}
        {p.state !== "active" ? ` · ${p.state}` : ""}
        {p.protected_until > tide ? ` · under Harbor Charter until Tide ${p.protected_until}` : ""}
      </p>

      <div className="card bio">
        {editing ? (
          <>
            <textarea
              value={draft}
              maxLength={400}
              rows={4}
              onChange={(e) => setDraft(e.target.value)}
              aria-label="Your bio"
              placeholder="Who are you, and what do you want from these waters?"
            />
            <div className="row">
              <button className="primary" onClick={save}>
                Save
              </button>
              <button onClick={() => setEditing(false)}>Cancel</button>
              <span className="muted unit">{400 - draft.length} left</span>
            </div>
          </>
        ) : (
          <>
            <p className={p.bio ? "" : "muted"}>{p.bio || (p.you ? "You haven't written a bio yet." : "No bio.")}</p>
            {p.you ? (
              <button
                onClick={() => {
                  setDraft(p.bio);
                  setEditing(true);
                }}
              >
                Edit bio
              </button>
            ) : (
              !p.npc && pid !== null && <button onClick={() => onWrite(p.id)}>Write a letter</button>
            )}
          </>
        )}
      </div>

      <div className="stats">
        <div className="stat">
          <span className="stat-label">Islands</span>
          <span className="stat-value">{p.holdings.islands}</span>
        </div>
        <div className="stat">
          <span className="stat-label">Towns</span>
          <span className="stat-value">{p.holdings.towns}</span>
        </div>
        <div className="stat">
          <span className="stat-label">Best Hall</span>
          <span className="stat-value">{p.holdings.largest_hall}</span>
        </div>
        <div className="stat">
          <span className="stat-label">Honours</span>
          <span className="stat-value">
            {earned}/{p.achievements.length}
          </span>
        </div>
      </div>

      <h4>Achievements</h4>
      <div className="badges">
        {p.achievements.map((a) => (
          <div key={a.id} className={`badge-card${a.earned ? "" : " locked"}`} title={a.text}>
            <SpriteIcon name={BADGE[a.id] ?? "flag"} dim={!a.earned} />
            <span className="badge-title">{a.earned ? a.title : "???"}</span>
            <span className="badge-text">{a.text}</span>
          </div>
        ))}
      </div>

      <h4>Islands</h4>
      <ul className="list">
        {p.island_list.map((i) => (
          <li key={i.id} className={i.hex ? "clickable" : ""} onClick={() => i.hex && onFocus(i.hex)}>
            <span>
              {i.name}
              {i.home && <span className="muted"> (home)</span>}
            </span>
            <span className="muted">
              {i.size} {i.terrain}
              {i.hall_level > 0 ? ` · Hall ${i.hall_level}` : ""}
              {!i.hex && " · uncharted"}
            </span>
          </li>
        ))}
      </ul>

      {p.faction_detail && (
        <>
          <h4>{title(p.faction_detail.type)}: {p.faction_detail.name}</h4>
          <p className="muted">
            Founded Tide {p.faction_detail.founded_tide}
            {p.faction_detail.leader ? ` · led by ${p.faction_detail.leader}` : ""}
          </p>
          <p>{p.faction_detail.members.map((m) => m.name).join(", ")}</p>
        </>
      )}

      {p.at_war_with.length > 0 && (
        <>
          <h4>At war with</h4>
          <p>{p.at_war_with.map((e) => e.name).join(", ")}</p>
        </>
      )}

      <h4>In the Chronicle</h4>
      {p.chronicle.length === 0 && <p className="muted">Nothing yet.</p>}
      <ul className="list">
        {[...p.chronicle].reverse().map((c, i) => (
          <li key={i}>
            <span>
              <span className="muted">T{c.tide}</span> {c.text}
            </span>
          </li>
        ))}
      </ul>
      <p className="muted">
        Intel reputation: {p.intel_reputation}
        {p.infamy > 0 ? ` · infamy ${p.infamy}` : ""}
      </p>
    </div>
  );
}

/** One short price line for the chart: what the port pays and asks for the good. */
export function priceLine(r: PriceRow): string {
  if (r.company_buys) return `pays ${r.company_buys} · asks ${r.company_sells}`;
  if (r.best_bid || r.best_ask) return `bid ${r.best_bid ?? "–"} · ask ${r.best_ask ?? "–"}`;
  return "no orders";
}

const sellsFor = (r: PriceRow) => Number(r.company_buys ?? r.best_bid ?? 0);
const buysFor = (r: PriceRow) => Number(r.company_sells ?? r.best_ask ?? Infinity);

/** The trade chart's panel: one good's prices at every Exchange you know, and the market
 *  at the port you pick. */
export function TradePanel({
  pid,
  view,
  resources,
  good,
  onGood,
  rows,
  port,
  onPort,
  submit,
}: {
  pid: number;
  view: PlayerView;
  resources: string[];
  good: string;
  onGood: (g: string) => void;
  rows: PriceRow[] | null;
  port: number | null;
  onPort: (id: number, hex: Hex) => void;
  submit: Submit;
}) {
  const best = rows?.length ? Math.max(...rows.map(sellsFor)) : 0;
  const cheapest = rows?.length ? Math.min(...rows.map(buysFor)) : Infinity;
  const held = view.ports.filter((p) => Object.keys(p.your_goods_here ?? {}).length > 0);
  return (
    <div>
      <h2>Trade</h2>
      <div className="row">
        <span className="unit">Prices for</span>
        <select value={good} onChange={(e) => onGood(e.target.value)} aria-label="Good">
          {resources.map((r) => (
            <option key={r} value={r}>
              {r}
            </option>
          ))}
        </select>
      </div>
      {!rows && <p className="muted">Reading the price boards…</p>}
      {rows && (
        <table className="market">
          <thead>
            <tr>
              <th>Exchange</th>
              <th>Away</th>
              <th title="The best price you can sell at: the Company's buying price, or the best bid">Sell</th>
              <th title="The best price you can buy at: the Company's selling price, or the best ask">Buy</th>
              <th>Held</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr
                key={r.port}
                className={`clickable${r.port === port ? " picked" : ""}`}
                onClick={() => onPort(r.port, r.hex)}
              >
                <td>{r.name.replace("Free Port of ", "FP ")}</td>
                <td>{r.distance ?? "–"}</td>
                <td className={sellsFor(r) === best && best > 0 ? "best" : ""}>{r.company_buys ?? r.best_bid ?? "–"}</td>
                <td className={buysFor(r) === cheapest && cheapest < Infinity ? "best" : ""}>
                  {r.company_sells ?? r.best_ask ?? "–"}
                </td>
                <td>{Number(r.you_have ?? 0) > 0 ? r.you_have : ""}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <p className="muted">
        Underlined: the best place to sell and to buy {good}. Distance is in hexes from home. Tap a port to trade there.
      </p>
      {port !== null && <MarketPanel key={port} port={port} pid={pid} submit={submit} />}
      {held.length > 0 && (
        <>
          <h4>Your goods in port storage</h4>
          <ul className="list">
            {held.map((p) => (
              <li key={p.id} className="clickable" onClick={() => onPort(p.id, p.hex)}>
                <span>{p.name}</span>
                <span className="muted">
                  {Object.entries(p.your_goods_here)
                    .map(([r, q]) => `${q} ${r}`)
                    .join(", ")}
                </span>
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}
