// Side/bottom panels: the Dispatch, the selected hex, orders, intel and messages.

import { useEffect, useState } from "react";
import {
  api,
  type Captain,
  type Dispatch,
  type MapIsland,
  type Market,
  type Message,
  type Order,
  type OwnFleet,
  type OwnIsland,
  type PlayerView,
  type Report,
  type Rules,
  describeOrder,
  units,
} from "./api";
import type { Hex } from "./hex";

export type Submit = (order: Order) => Promise<boolean>;

const SECTIONS: [string, string][] = [
  ["critical", "Critical"],
  ["results", "Results"],
  ["economy", "Economy"],
  ["orders", "Orders"],
];

export function DispatchPanel({ dispatch, tide }: { dispatch: Dispatch | null; tide: number }) {
  if (!dispatch) {
    return <p className="muted">No Tide has resolved yet. Give your orders, then wait for the Tide.</p>;
  }
  return (
    <div className="dispatch">
      <h2>Dispatch · Tide {dispatch.tide}</h2>
      {dispatch.tide !== tide && <p className="muted">This is an old Dispatch.</p>}
      {dispatch.faction && <p className="muted">{dispatch.faction}</p>}
      {dispatch.islands.map((s) => {
        const gold = s.treasury_after - s.treasury_before;
        return (
          <div key={s.island_id} className="card">
            <h3>{s.name}</h3>
            <div className="stats">
              <Stat label="Pop" value={`${s.pop_after}/${s.pop_cap}`} />
              <Stat label="Happy" value={s.happiness} />
              <Stat
                label="Food"
                value={
                  <span className={s.food_flow < 0 ? "error" : ""}>
                    {units(s.food_stock)} ({s.food_flow >= 0 ? "+" : ""}
                    {units(s.food_flow, 1)})
                  </span>
                }
              />
              <Stat label="Gold" value={`${units(s.treasury_after)} (${gold >= 0 ? "+" : ""}${units(gold)})`} />
            </div>
          </div>
        );
      })}
      {SECTIONS.map(([cat, title]) => {
        const items = dispatch.events.filter((e) => e.category === cat);
        if (!items.length) return null;
        return (
          <section key={cat} className={`sec sec-${cat}`}>
            <h3>{title}</h3>
            <ul>
              {items.map((e, i) => (
                <li key={i}>{e.text}</li>
              ))}
            </ul>
          </section>
        );
      })}
      {dispatch.intel.length > 0 && (
        <section className="sec">
          <h3>Intel</h3>
          <ul>
            {dispatch.intel.map((t, i) => (
              <li key={i}>{t}</li>
            ))}
          </ul>
        </section>
      )}
      {dispatch.messages.length > 0 && (
        <section className="sec">
          <h3>Messages</h3>
          <ul>
            {dispatch.messages.map((t, i) => (
              <li key={i}>{t}</li>
            ))}
          </ul>
        </section>
      )}
      <details>
        <summary>Full text</summary>
        <pre>{dispatch.text}</pre>
      </details>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="stat">
      <span className="stat-label">{label}</span>
      <span className="stat-value">{value}</span>
    </div>
  );
}

function costText(cost: Record<string, string>): string {
  return Object.entries(cost)
    .map(([r, q]) => `${q} ${r}`)
    .join(", ");
}

function IslandPanel({ isl, rules, submit }: { isl: OwnIsland; rules: Rules; submit: Submit }) {
  const [building, setBuilding] = useState("");
  const [ship, setShip] = useState("");
  const [gold, setGold] = useState("100");
  const stored = Object.entries(isl.storage);
  return (
    <div className="card">
      <h3>
        {isl.name} <span className="muted">Hall {isl.hall_level}</span>
      </h3>
      <div className="stats">
        <Stat label="Pop" value={`${isl.pop}/${isl.housing_cap}`} />
        <Stat label="Happy" value={isl.happiness} />
        <Stat label="Gold" value={isl.treasury} />
        <Stat label="Slots" value={isl.slots} />
      </div>
      {stored.length > 0 && (
        <p className="goods">
          {stored.map(([r, q]) => (
            <span key={r} className="chip">
              {r} {q}
            </span>
          ))}
        </p>
      )}
      <h4>Buildings</h4>
      <ul className="list">
        {isl.buildings.map((b) => (
          <li key={b.id}>
            <span>
              {b.type} L{b.level} <span className="muted">({b.workers} workers)</span>
            </span>
            <button onClick={() => submit({ type: "upgrade", island: isl.id, building_id: b.id })}>Upgrade</button>
          </li>
        ))}
      </ul>
      {(isl.build_queue.length > 0 || isl.ship_queue.length > 0) && (
        <>
          <h4>Under way</h4>
          <ul className="list">
            {[...isl.build_queue, ...isl.ship_queue].map((q, i) => (
              <li key={i}>{q}</li>
            ))}
          </ul>
        </>
      )}
      <h4>Orders</h4>
      <div className="row">
        <button onClick={() => submit({ type: "upgrade_hall", island: isl.id })}>Upgrade Hall</button>
      </div>
      <div className="row">
        <select value={building} onChange={(e) => setBuilding(e.target.value)} aria-label="Building">
          <option value="">Build…</option>
          {Object.entries(rules.buildings).map(([k, d]) => (
            <option key={k} value={k}>
              {k} ({costText(d.cost)})
            </option>
          ))}
        </select>
        <button
          disabled={!building}
          onClick={() => submit({ type: "build", island: isl.id, building }).then((ok) => ok && setBuilding(""))}
        >
          Build
        </button>
      </div>
      <div className="row">
        <select value={ship} onChange={(e) => setShip(e.target.value)} aria-label="Ship class">
          <option value="">Ship…</option>
          {Object.entries(rules.ships).map(([k, d]) => (
            <option key={k} value={k}>
              {k} (yard L{d.shipyard_level}; {costText(d.cost)})
            </option>
          ))}
        </select>
        <button
          disabled={!ship}
          onClick={() => submit({ type: "build_ship", island: isl.id, class: ship }).then((ok) => ok && setShip(""))}
        >
          Lay keel
        </button>
      </div>
      <div className="row">
        <input inputMode="numeric" value={gold} onChange={(e) => setGold(e.target.value)} aria-label="Gold amount" />
        <button onClick={() => submit({ type: "deposit", island: isl.id, amount: Number(gold) })}>Deposit</button>
        <button onClick={() => submit({ type: "withdraw", island: isl.id, amount: Number(gold) })}>Withdraw</button>
      </div>
    </div>
  );
}

function FleetCard({
  f,
  selected,
  rules,
  atOwnIsland,
  onSelect,
  onCourse,
  submit,
}: {
  f: OwnFleet;
  selected: boolean;
  rules: Rules;
  atOwnIsland: boolean;
  onSelect: () => void;
  onCourse: () => void;
  submit: Submit;
}) {
  const [res, setRes] = useState(rules.resources[0] ?? "food");
  const [qty, setQty] = useState("10");
  const cargo = Object.entries(f.cargo);
  return (
    <div className={`card ${selected ? "card-selected" : ""}`} onClick={onSelect}>
      <h3>
        {f.name}{" "}
        <span className="muted">
          {f.docked_at ? "in harbour" : "at sea"} · speed {f.speed}
        </span>
      </h3>
      <p>
        {f.ships.map((s) => (
          <span key={s.id} className="chip">
            {s.class} · hull {s.hull}
          </span>
        ))}
      </p>
      {cargo.length > 0 && (
        <p className="goods">
          Hold:{" "}
          {cargo.map(([r, q]) => (
            <span key={r} className="chip">
              {r} {q}
            </span>
          ))}
        </p>
      )}
      {f.destination && (
        <p className="muted">
          Bound for [{f.destination.join(", ")}], {f.route_remaining} hexes to go
        </p>
      )}
      <div className="row">
        <button className="primary" onClick={onCourse}>
          Set course…
        </button>
        {f.destination && <button onClick={() => submit({ type: "move", fleet: f.id, to: [f.hex] })}>Hold here</button>}
      </div>
      {atOwnIsland && (
        <div className="row">
          <select value={res} onChange={(e) => setRes(e.target.value)} aria-label="Good">
            {rules.resources.map((r) => (
              <option key={r}>{r}</option>
            ))}
          </select>
          <input inputMode="numeric" value={qty} onChange={(e) => setQty(e.target.value)} aria-label="Quantity" />
          <button onClick={() => submit({ type: "load", fleet: f.id, goods: { [res]: Number(qty) } })}>Load</button>
          <button onClick={() => submit({ type: "unload", fleet: f.id, goods: { [res]: Number(qty) } })}>Unload</button>
        </div>
      )}
    </div>
  );
}

function MarketPanel({ port }: { port: number }) {
  const [m, setM] = useState<Market | null>(null);
  const [err, setErr] = useState("");
  useEffect(() => {
    api.market(port).then(setM, (e: Error) => setErr(e.message));
  }, [port]);
  if (err) return <p className="error">{err}</p>;
  if (!m) return <p className="muted">Loading prices…</p>;
  return (
    <div className="card">
      <h3>Exchange at {m.name}</h3>
      <table className="market">
        <thead>
          <tr>
            <th>Good</th>
            {m.free_port && <th>Co. buys</th>}
            {m.free_port && <th>Co. sells</th>}
            <th>Bid</th>
            <th>Ask</th>
          </tr>
        </thead>
        <tbody>
          {m.goods.map((g) => (
            <tr key={g.resource}>
              <td>{g.resource}</td>
              {m.free_port && <td>{g.company_buys}</td>}
              {m.free_port && <td>{g.company_sells}</td>}
              <td>{g.best_bid ?? "–"}</td>
              <td>{g.best_ask ?? "–"}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="muted">Trade with sell/buy orders from a fleet docked here (coming to this client soon).</p>
    </div>
  );
}

function ReportLine({ r, tide }: { r: Report; tide: number }) {
  const who = r.owner_name ?? r.party ?? "unknown colours";
  const what = r.fidelity === "glimpse" ? `a ${r.size} fleet` : `${r.count ?? "?"} ship${r.count === 1 ? "" : "s"}`;
  const age = tide - r.tide;
  return (
    <span>
      <b className={`fid fid-${r.fidelity}`}>{r.fidelity}</b> {what}, {who}{" "}
      <span className="muted">
        · {age === 0 ? "this Tide" : `${age} Tide${age === 1 ? "" : "s"} ago`} · {r.provenance}
        {r.checked ? ` (${r.checked})` : ""}
      </span>
    </span>
  );
}

export function HerePanel({
  hex,
  view,
  map,
  rules,
  selectedFleet,
  onSelectFleet,
  onCourse,
  submit,
}: {
  hex: Hex | null;
  view: PlayerView;
  map: MapIsland[];
  rules: Rules;
  selectedFleet: number | null;
  onSelectFleet: (id: number) => void;
  onCourse: (id: number) => void;
  submit: Submit;
}) {
  const [showMarket, setShowMarket] = useState(false);
  useEffect(() => setShowMarket(false), [hex?.[0], hex?.[1]]);
  if (!hex) return <p className="muted">Tap the chart to look at a place.</p>;
  const same = (h: Hex) => h[0] === hex[0] && h[1] === hex[1];
  const island = map.find((i) => same(i.hex));
  const own = view.islands.find((i) => same(i.hex));
  const fleets = view.fleets.filter((f) => same(f.hex));
  const seen = view.sightings.filter((r) => r.q === hex[0] && r.r === hex[1]);
  const port = island && (island.free_port || view.ports.some((p) => p.id === island.id));
  return (
    <div>
      <h2>
        {island ? island.name : "Open sea"} <span className="muted">[{hex.join(", ")}]</span>
      </h2>
      {island && !own && (
        <p className="muted">
          {island.free_port
            ? "A Free Port: anyone may dock and trade here."
            : island.owner_name
              ? `Held by ${island.owner_name}.`
              : `Unclaimed ${island.size} ${island.terrain} island.`}
        </p>
      )}
      {own && <IslandPanel isl={own} rules={rules} submit={submit} />}
      {port && island && (
        <div className="row">
          <button onClick={() => setShowMarket((s) => !s)}>{showMarket ? "Hide prices" : "Show prices"}</button>
        </div>
      )}
      {showMarket && island && <MarketPanel port={island.id} />}
      {fleets.map((f) => (
        <FleetCard
          key={f.id}
          f={f}
          rules={rules}
          selected={f.id === selectedFleet}
          atOwnIsland={!!own && f.docked_at === own.id}
          onSelect={() => onSelectFleet(f.id)}
          onCourse={() => onCourse(f.id)}
          submit={submit}
        />
      ))}
      {seen.length > 0 && (
        <div className="card">
          <h3>Sighted here</h3>
          <ul className="list">
            {seen.map((r) => (
              <li key={r.id}>
                <ReportLine r={r} tide={view.tide} />
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

export function OrdersPanel({
  view,
  map,
  onCancel,
}: {
  view: PlayerView;
  map: MapIsland[];
  onCancel: (i: number) => void;
}) {
  const names = (kind: "island" | "fleet", id: number) =>
    kind === "island"
      ? (map.find((i) => i.id === id)?.name ?? `island ${id}`)
      : (view.fleets.find((f) => f.id === id)?.name ?? `fleet ${id}`);
  return (
    <div>
      <h2>Orders for Tide {view.tide + 1}</h2>
      {view.pending_orders.length === 0 ? (
        <p className="muted">No orders yet. Select an island or a fleet on the chart to give one.</p>
      ) : (
        <ul className="list">
          {view.pending_orders.map((o, i) => (
            <li key={i}>
              <span>{describeOrder(o, names)}</span>
              <button onClick={() => onCancel(i)}>Cancel</button>
            </li>
          ))}
        </ul>
      )}
      <p className="muted">Orders resolve together when the Tide turns. You can change them until then.</p>
    </div>
  );
}

export function IntelPanel({ pid, tide, onFocus }: { pid: number; tide: number; onFocus: (h: Hex) => void }) {
  const [reps, setReps] = useState<Report[] | null>(null);
  useEffect(() => {
    api.intel(pid).then(setReps, () => setReps([]));
  }, [pid, tide]);
  if (!reps) return <p className="muted">Loading…</p>;
  return (
    <div>
      <h2>Intel Ledger</h2>
      {reps.length === 0 && <p className="muted">Nothing sighted lately. Watchtowers and Sloops see farther.</p>}
      <ul className="list">
        {reps.map((r) => (
          <li key={r.id} className="clickable" onClick={() => onFocus([r.q, r.r])}>
            <ReportLine r={r} tide={tide} />
          </li>
        ))}
      </ul>
    </div>
  );
}

export function MessagesPanel({ pid, tide }: { pid: number; tide: number }) {
  const [msgs, setMsgs] = useState<Message[]>([]);
  const [caps, setCaps] = useState<Captain[]>([]);
  const [to, setTo] = useState<number | "">("");
  const [text, setText] = useState("");
  const load = () => api.messages(pid).then(setMsgs, () => {});
  useEffect(() => {
    load();
    api.captains().then(setCaps, () => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pid, tide]);
  const send = async () => {
    if (to === "" || !text.trim()) return;
    await api.send(pid, to, text.trim());
    setText("");
    load();
  };
  return (
    <div>
      <h2>Messages</h2>
      <ul className="list messages">
        {msgs.map((m, i) => (
          <li key={i} className={m.from === pid ? "mine" : ""}>
            <span>
              <b>{m.from === pid ? `To ${m.to_name}` : m.from_name}</b> <span className="muted">T{m.tide}</span>
              <br />
              {m.text}
            </span>
          </li>
        ))}
        {msgs.length === 0 && <li className="muted">No messages.</li>}
      </ul>
      <div className="row">
        <select value={to} onChange={(e) => setTo(e.target.value ? Number(e.target.value) : "")} aria-label="Recipient">
          <option value="">To…</option>
          {caps
            .filter((c) => c.id !== pid)
            .map((c) => (
              <option key={c.id} value={c.id}>
                {c.name} ({c.party}
                {c.npc ? ", NPC" : ""})
              </option>
            ))}
        </select>
      </div>
      <div className="row">
        <input value={text} onChange={(e) => setText(e.target.value)} placeholder="Message" aria-label="Message" />
        <button className="primary" onClick={send}>
          Send
        </button>
      </div>
    </div>
  );
}
