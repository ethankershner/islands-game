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

/** The first week's goals (docs/11): shown until they're done, so nobody starts lost. */
function FirstSteps({ view, onHome }: { view: PlayerView; onHome: () => void }) {
  const home = view.islands[0];
  const has = (t: string) =>
    !!home && (home.buildings.some((b) => b.type === t) || home.build_queue.some((q) => q.includes(t)));
  const sailed = view.fleets.some((f) => f.docked_at !== home?.id || f.destination !== null);
  const traded = view.pending_orders.some((o) => o.type === "post_order");
  const steps: [boolean, string][] = [
    [has("sawmill"), "Build a Sawmill: planks go into nearly everything."],
    [view.pending_orders.length > 0 || view.tide > 0, "Give an order, then turn the Tide. Orders resolve together."],
    [sailed, "Send your Merchantman to the nearest Free Port: tap it on the chart, then Set course."],
    [traded, "Sell surplus at the Free Port (Show prices), and buy what your island lacks."],
    [view.tide >= 7, "Keep food positive and grow: more Housing, then Upgrade the Hall."],
  ];
  if (view.tide >= 10 || steps.every(([done]) => done)) return null;
  return (
    <div className="card">
      <h3>Your first week</h3>
      <ul className="steps">
        {steps.map(([done, text], i) => (
          <li key={i} className={done ? "done" : ""}>
            {done ? "\u2713" : "\u25cb"} {text}
          </li>
        ))}
      </ul>
      <button className="primary" onClick={onHome}>
        Go to {home?.name ?? "your island"}
      </button>
    </div>
  );
}

export function DispatchPanel({
  dispatch,
  view,
  submit,
  onHome,
}: {
  dispatch: Dispatch | null;
  view: PlayerView;
  submit: Submit;
  onHome: () => void;
}) {
  const invites = view.invites.map((inv) => (
    <div key={inv.faction} className="card">
      <h3>Invitation: {inv.name}</h3>
      <p className="muted">A {inv.type} asks you to join. Members share vision and treaties, and pay its taxes.</p>
      <button className="primary" onClick={() => submit({ type: "join", faction: inv.faction })}>
        Accept (next Tide)
      </button>
    </div>
  ));
  if (!dispatch) {
    return (
      <div className="dispatch">
        <h2>Welcome, Captain</h2>
        <p className="muted">No Tide has turned yet. Give your orders; they all resolve when the Tide turns.</p>
        <FirstSteps view={view} onHome={onHome} />
        {invites}
      </div>
    );
  }
  const tide = view.tide;
  return (
    <div className="dispatch">
      <h2>Dispatch · Tide {dispatch.tide}</h2>
      {dispatch.tide !== tide && <p className="muted">This is an old Dispatch.</p>}
      <FirstSteps view={view} onHome={onHome} />
      {invites}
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

function shortfall(isl: OwnIsland, cost: Record<string, string>): string[] {
  const out: string[] = [];
  for (const [r, q] of Object.entries(cost)) {
    const have = r === "gold" ? Number(isl.treasury) : Number(isl.storage[r] ?? 0);
    if (have < Number(q)) out.push(r);
  }
  return out;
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
      <p className="goods">
        Deposits:{" "}
        {Object.keys(isl.deposits).length === 0 ? (
          <span className="muted">none</span>
        ) : (
          Object.entries(isl.deposits).map(([r, q]) => (
            <span key={r} className="chip">
              {r} ×{q}
            </span>
          ))
        )}
      </p>
      <h4>Buildings</h4>
      <ul className="list">
        {isl.buildings.map((b) => (
          <li key={b.id}>
            <span>
              {b.type} L{b.level}{" "}
              {(rules.buildings[b.type]?.workers ?? 0) > 0 && (
                <span className="muted">({b.workers ? `${b.workers} workers` : "staffed next Tide"})</span>
              )}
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
          {Object.entries(rules.buildings)
            .filter(([, d]) => !d.deposit || d.deposit in isl.deposits)
            .map(([k, d]) => {
              const short = shortfall(isl, d.cost);
              return (
                <option key={k} value={k}>
                  {k} ({costText(d.cost)}){short.length ? ` · short of ${short.join(", ")}` : ""}
                </option>
              );
            })}
        </select>
        <button
          disabled={!building}
          onClick={() => submit({ type: "build", island: isl.id, building }).then((ok) => ok && setBuilding(""))}
        >
          Build
        </button>
      </div>
      {building && rules.buildings[building] && (
        <p className="muted">
          {rules.buildings[building].does} {rules.buildings[building].build_time} Tides to build
          {rules.buildings[building].workers ? `, ${rules.buildings[building].workers} workers` : ""}.
        </p>
      )}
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

function MarketPanel({ port, pid, submit }: { port: number; pid: number; submit: Submit }) {
  const [m, setM] = useState<Market | null>(null);
  const [err, setErr] = useState("");
  const [side, setSide] = useState<"sell" | "buy">("sell");
  const [res, setRes] = useState("");
  const [qty, setQty] = useState("10");
  const [price, setPrice] = useState("");
  const load = () => api.market(port, pid).then(setM, (e: Error) => setErr(e.message));
  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [port, pid]);
  const good = m?.goods.find((g) => g.resource === res);
  const pick = (r: string, s: "sell" | "buy" = side) => {
    setRes(r);
    setSide(s);
    const g = m?.goods.find((x) => x.resource === r);
    const p = s === "sell" ? (g?.company_buys ?? g?.best_bid) : (g?.company_sells ?? g?.best_ask);
    setPrice(p ?? g?.base ?? "");
    if (s === "sell" && Number(g?.you_have ?? 0) > 0) setQty(String(Math.floor(Number(g?.you_have))));
  };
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
            <tr key={g.resource} className="clickable" onClick={() => pick(g.resource)}>
              <td>
                {g.resource}
                {Number(g.you_have ?? 0) > 0 && <span className="muted"> ({g.you_have})</span>}
              </td>
              {m.free_port && <td>{g.company_buys}</td>}
              {m.free_port && <td>{g.company_sells}</td>}
              <td>{g.best_bid ?? "–"}</td>
              <td>{g.best_ask ?? "–"}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="muted">Goods you have here (docked holds and port storage) are in brackets. Tap a row to trade.</p>
      {res && (
        <div className="trade">
          <div className="row">
            <select value={side} onChange={(e) => pick(res, e.target.value as "sell" | "buy")} aria-label="Buy or sell">
              <option value="sell">Sell</option>
              <option value="buy">Buy</option>
            </select>
            <input inputMode="decimal" value={qty} onChange={(e) => setQty(e.target.value)} aria-label="Quantity" />
            <span className="unit">{res} at</span>
            <input inputMode="decimal" value={price} onChange={(e) => setPrice(e.target.value)} aria-label="Price" />
          </div>
          <p className="muted">
            {side === "sell"
              ? `You have ${good?.you_have ?? 0} ${res} here.${Number(good?.you_have ?? 0) === 0 ? " Dock a fleet carrying it first." : ""}`
              : "Paid from your Bank gold; the goods wait in port storage here for a fleet to load."}
            {m.free_port ? " The Mainland Company fills orders at its price or better." : ""}
          </p>
          <button
            className="primary"
            onClick={() =>
              submit({ type: "post_order", port, side, resource: res, qty: Number(qty), price: Number(price) }).then(
                (ok) => {
                  if (ok) load();
                },
              )
            }
          >
            Post {side} order
          </button>
        </div>
      )}
      {m.your_orders && m.your_orders.length > 0 && (
        <>
          <h4>Your orders here</h4>
          <ul className="list">
            {m.your_orders.map((o) => (
              <li key={o.id}>
                <span>
                  {o.side} {o.qty} {o.resource} at {o.price} <span className="muted">(until Tide {o.expires_tide})</span>
                </span>
                <button onClick={() => submit({ type: "cancel_order", order: o.id })}>Cancel</button>
              </li>
            ))}
          </ul>
        </>
      )}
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
  pid,
  selectedFleet,
  onSelectFleet,
  onCourse,
  submit,
}: {
  hex: Hex | null;
  view: PlayerView;
  map: MapIsland[];
  rules: Rules;
  pid: number;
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
      {showMarket && island && <MarketPanel port={island.id} pid={pid} submit={submit} />}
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
