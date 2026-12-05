// Watch the world: a simulation that turns the Tide by itself, with the whole world in
// view (dev only). Pause, step, or change the pace; switch chart views and panels while
// it runs to see powers rise and fall, wars break out, and prices move.

import { useCallback, useEffect, useRef, useState } from "react";
import { api, type BlockadeSummary, type ObserverFleet, type ObserverSummary, type PriceRow, type Rules, type WorldMap } from "./api";
import { type Layer, partyColor } from "./chartLayers";
import type { Hex } from "./hex";
import { type Fit, MapView } from "./MapView";
import { BlockadeList, BlockadePanel } from "./blockade";
import { LineChart, Spark } from "./charts";
import { ProfilePanel, priceLine } from "./views";
import { ShipList } from "./ships";
import { PoliticsPanel } from "./politics";
import { TradeDashboard } from "./trade";

type Tab = "world" | "chronicle" | "trade" | "powers" | "politics" | "blockades" | "fleets";
const SPEEDS = [0.5, 1, 2, 5, 10];
const HISTORY = 400; // Tides of history kept for the charts
const LAYERS: [Layer, string][] = [
  ["chart", "Chart"],
  ["political", "Political"],
  ["trade", "Trade"],
];

/** A Tide's worth of numbers for the history charts. */
interface Point {
  tide: number;
  islands: Record<number, number>;
  pop: number;
  gold: number;
  warships: number;
  wars: number;
  prices: Record<string, number | null>;
}

const toPoint = (s: ObserverSummary): Point => ({
  tide: s.tide,
  islands: Object.fromEntries(s.powers.map((p) => [p.party, p.islands])),
  pop: s.totals.pop,
  gold: s.totals.gold,
  warships: s.totals.warships,
  wars: s.wars.length,
  prices: Object.fromEntries(
    Object.entries(s.prices).map(([r, v]) => [r, v.company_sells === null ? null : Number(v.company_sells)]),
  ),
});

const color = (party: number) => partyColor({ id: party, relation: "neutral" }, party);

export function Observer({ rules, onLeave }: { rules: Rules; onLeave: () => void }) {
  const [sum, setSum] = useState<ObserverSummary | null>(null);
  const [history, setHistory] = useState<Point[]>([]);
  const [map, setMap] = useState<WorldMap | null>(null);
  const [fleets, setFleets] = useState<ObserverFleet[]>([]);
  const [running, setRunning] = useState(false);
  const [speed, setSpeed] = useState(1);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [layer, setLayer] = useState<Layer>("political");
  const [tab, setTab] = useState<Tab>("world");
  const [good, setGood] = useState("food");
  const [priceRows, setPriceRows] = useState<PriceRow[] | null>(null);
  const [profile, setProfile] = useState<number | null>(null);
  const [siege, setSiege] = useState<number | null>(null);
  const [sieges, setSieges] = useState<BlockadeSummary[] | null>(null);
  const [selected, setSelected] = useState<Hex | null>(null);
  const [focus, setFocus] = useState<Hex | null>([0, 0]);
  const [fit, setFit] = useState<Fit>({ n: 0, to: "world" });
  const ongoing = sieges ? sieges.filter((b) => b.end === null).length : 0;
  const latest = useRef({ good, layer, tab });
  latest.current = { good, layer, tab };

  const load = useCallback(async () => {
    const { good: g, layer: l, tab: t } = latest.current;
    const [s, m, f, pr, bl] = await Promise.all([
      api.observer(),
      api.map(),
      api.observerFleets(),
      l === "trade" || t === "trade" ? api.observerPrices(g) : Promise.resolve(null),
      api.blockades(),
    ]);
    setSieges(bl);
    setSum(s);
    setMap(m);
    setFleets(f);
    if (pr) setPriceRows(pr.ports);
    setHistory((h) => {
      const rest = h.filter((x) => x.tide < s.tide);
      return [...rest, toPoint(s)].slice(-HISTORY);
    });
  }, []);

  useEffect(() => {
    load().catch((e: Error) => setError(e.message));
  }, [load]);

  useEffect(() => {
    if (layer === "trade" || tab === "trade") api.observerPrices(good).then((r) => setPriceRows(r.ports), () => {});
  }, [good, layer, tab]);

  const step = useCallback(
    async (n = 1) => {
      setBusy(true);
      try {
        await api.simulate(n);
        await load();
        setError("");
      } catch (e) {
        setError((e as Error).message);
        setRunning(false);
      } finally {
        setBusy(false);
      }
    },
    [load],
  );

  // The clock: one Tide per beat at the chosen pace; at high speed, several Tides per call.
  useEffect(() => {
    if (!running) return;
    let stop = false;
    let timer = 0;
    const beat = async () => {
      const t0 = performance.now();
      await step(speed > 5 ? 2 : 1);
      if (stop) return;
      const per = (speed > 5 ? 2000 : 1000) / speed;
      timer = window.setTimeout(beat, Math.max(0, per - (performance.now() - t0)));
    };
    beat();
    return () => {
      stop = true;
      window.clearTimeout(timer);
    };
  }, [running, speed, step]);

  // Frame the whole world once the chart is on screen.
  const ready = !!map;
  useEffect(() => {
    if (ready) setFit((f) => (f.n === 0 ? { n: 1, to: "world" } : f));
  }, [ready]);

  if (!sum || !map) return <div className="splash">{error || "Raising the spyglass…"}</div>;

  const prices = new Map((priceRows ?? []).map((r) => [r.port, priceLine(r)] as [number, string]));
  const traffic = fleets
    .filter((f) => f.docked === null)
    .map((f) => ({
      hex: f.hex,
      color: color(f.party),
      ships: f.ships,
      warships: f.warships,
      heading: f.heading,
      flagship: f.flagship,
      laden: f.cargo_units ?? 0,
      trading: !!f.voyage && f.voyage.kind !== "course",
    }));
  const top = sum.powers.slice(0, 8);
  const recent = [...sum.chronicle].reverse();

  return (
    <div className="app observer">
      <header className="bar">
        <strong className="logo">Tidewatch</strong>
        <span className="pill">Observer · Tide {sum.tide}</span>
        <span className="spacer" />
        <button className="primary" onClick={() => setRunning((r) => !r)} aria-pressed={running}>
          {running ? "❚❚ Pause" : "▶ Run"}
        </button>
        <button disabled={running || busy} onClick={() => step(1)}>
          Step
        </button>
        <label className="pace">
          <span className="muted">Pace</span>
          <select value={speed} onChange={(e) => setSpeed(Number(e.target.value))} aria-label="Tides per second">
            {SPEEDS.map((s) => (
              <option key={s} value={s}>
                {s} Tide{s === 1 ? "" : "s"}/s
              </option>
            ))}
          </select>
        </label>
        <button onClick={onLeave} title="Back to choosing a captain">
          Leave
        </button>
      </header>
      <main className="body">
        <div className="stage stage-chart">
          <MapView
            radius={map.radius}
            charted={null}
            islands={map.islands}
            me={-1}
            fleets={[]}
            sightings={[]}
            pending={[]}
            tide={sum.tide}
            selected={selected}
            selectedFleet={null}
            picking={false}
            focus={focus}
            fit={fit}
            onSelect={(h) => {
              setSelected(h);
              const isl = map.islands.find((i) => i.hex[0] === h[0] && i.hex[1] === h[1]);
              const afloat = fleets.some((f) => f.docked === null && f.hex[0] === h[0] && f.hex[1] === h[1]);
              if (afloat) {
                setTab("fleets");
              } else if (isl?.blockade) {
                setSiege(isl.blockade);
                setTab("blockades");
              } else if (isl?.owner != null && !isl.free_port) {
                setProfile(isl.owner);
                setTab("powers");
              }
            }}
            layer={layer}
            parties={map.parties}
            lookouts={[]}
            ports={priceRows ? priceRows.map((r) => r.port) : map.islands.filter((i) => i.free_port).map((i) => i.id)}
            prices={layer === "trade" ? prices : new Map()}
            traffic={traffic}
          />
          <div className="layers" role="tablist" aria-label="Chart view">
            {LAYERS.map(([l, label]) => (
              <button key={l} role="tab" aria-selected={layer === l} className={layer === l ? "on" : ""} onClick={() => setLayer(l)}>
                {label}
              </button>
            ))}
          </div>
          <div className="zoomer">
            <button onClick={() => setFit((f) => ({ n: f.n + 1, to: "world" }))}>Whole world</button>
          </div>
          {recent.length > 0 && (
            <div className="ticker" aria-live="polite">
              {recent.slice(0, 3).map((c, i) => (
                <div key={`${c.tide}-${i}`} className={c.tide === sum.tide ? "fresh" : ""}>
                  <span className="muted">T{c.tide}</span> {c.text}
                </div>
              ))}
            </div>
          )}
          {error && <div className="toast toast-error">{error}</div>}
        </div>
        <aside className="panel">
          <nav className="tabs" role="tablist">
            {(
              [
                ["world", "World"],
                ["chronicle", "Chronicle"],
                ["trade", "Trade"],
                ["powers", "Powers"],
                ["politics", "Politics"],
                ["blockades", ongoing ? `Blockades (${ongoing})` : "Blockades"],
                ["fleets", "Fleets"],
              ] as [Tab, string][]
            ).map(([t, label]) => (
              <button
                key={t}
                role="tab"
                aria-selected={tab === t}
                className={tab === t ? "tab active" : "tab"}
                onClick={() => {
                  setTab(t);
                  if (t === "powers") setProfile(null);
                  if (t === "blockades") setSiege(null);
                  if (t === "trade") setLayer("trade");
                }}
              >
                {label}
              </button>
            ))}
          </nav>
          <div className="panel-body">
            {tab === "world" && (
              <div>
                <div className="stats">
                  <Stat label="Islands held" value={`${sum.totals.islands_held}/${sum.totals.islands}`} />
                  <Stat label="People" value={sum.totals.pop} />
                  <Stat label="Warships" value={sum.totals.warships} />
                  <Stat label="Wars" value={sum.wars.length} />
                </div>
                <h4>Islands held, by power</h4>
                <LineChart
                  history={history}
                  series={top.map((p) => ({ name: p.name, color: color(p.party), get: (pt: Point) => pt.islands[p.party] ?? 0 }))}
                />
                <div className="chart-key">
                  {top.map((p) => (
                    <span key={p.party}>
                      <span className="swatch" style={{ background: color(p.party) }} /> {p.name}
                    </span>
                  ))}
                </div>
                <h4>People, warships and wars</h4>
                <LineChart
                  history={history}
                  series={[{ name: "People", color: "#3a2410", get: (pt) => pt.pop }]}
                  height={60}
                />
                <LineChart
                  history={history}
                  series={[
                    { name: "Warships", color: "#6a4a28", get: (pt) => pt.warships },
                    { name: "Wars", color: "#8a2418", get: (pt) => pt.wars * 10 },
                  ]}
                  height={60}
                  note="warships · wars ×10"
                />
                <h4>Powers</h4>
                <table className="market">
                  <thead>
                    <tr>
                      <th>Power</th>
                      <th>Isl.</th>
                      <th>Pop</th>
                      <th>Gold</th>
                      <th>Ships</th>
                      <th>War</th>
                    </tr>
                  </thead>
                  <tbody>
                    {sum.powers.map((p) => (
                      <tr key={p.party} className="clickable" onClick={() => setTab("powers")}>
                        <td>
                          <span className="swatch" style={{ background: color(p.party) }} /> {p.name}
                          {p.faction && <span className="muted"> ({p.captains})</span>}
                        </td>
                        <td>{p.islands}</td>
                        <td>{p.pop}</td>
                        <td>{p.gold}</td>
                        <td>{p.ships}</td>
                        <td>{p.warships}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                <h4>Wars</h4>
                {sum.wars.length === 0 && <p className="muted">The seas are at peace.</p>}
                <ul className="list">
                  {sum.wars.map((w) => (
                    <li key={`${w.a}:${w.b}`}>
                      <span>
                        <span className="swatch" style={{ background: color(w.a) }} /> {w.a_name} ⚔{" "}
                        <span className="swatch" style={{ background: color(w.b) }} /> {w.b_name}
                      </span>
                      <span className="muted">since T{w.since}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}
            {tab === "chronicle" && (
              <div>
                <h2>The Chronicle</h2>
                {recent.length === 0 && <p className="muted">Nothing of note yet. Let the Tides turn.</p>}
                <ul className="list">
                  {recent.map((c, i) => (
                    <li key={`${c.tide}-${i}`}>
                      <span>
                        <span className="muted">T{c.tide}</span> {c.text}
                      </span>
                      <span className={`tag tag-${c.kind === "war_declared" || c.kind === "battle" || c.kind === "island_taken" ? "war" : "neutral"}`}>
                        {c.kind.replace(/_/g, " ")}
                      </span>
                    </li>
                  ))}
                </ul>
              </div>
            )}
            {tab === "trade" && (
              <div>
                <h2>Trade</h2>
                <TradeDashboard
                  tide={sum.tide}
                  onProfile={(c) => {
                    setProfile(c);
                    setTab("powers");
                  }}
                />
                <h4>Prices</h4>
                <p className="muted">
                  Company selling price, averaged over the Free Ports; volume traded this Tide. {sum.totals.open_orders} open
                  captains' orders.
                </p>
                <table className="market">
                  <thead>
                    <tr>
                      <th>Good</th>
                      <th>Price</th>
                      <th>Trend</th>
                      <th>Vol.</th>
                    </tr>
                  </thead>
                  <tbody>
                    {rules.resources.map((r) => (
                      <tr key={r} className={`clickable${r === good ? " picked" : ""}`} onClick={() => setGood(r)}>
                        <td>{r}</td>
                        <td>{sum.prices[r]?.company_sells ?? "–"}</td>
                        <td>
                          <Spark values={history.map((h) => h.prices[r] ?? null)} />
                        </td>
                        <td>{Number(sum.prices[r]?.volume ?? 0) > 0 ? sum.prices[r].volume : ""}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                <h4>{good} at every Exchange</h4>
                {!priceRows && <p className="muted">Loading…</p>}
                <ul className="list">
                  {(priceRows ?? []).map((r) => (
                    <li
                      key={r.port}
                      className="clickable"
                      onClick={() => {
                        setFocus(r.hex);
                        setSelected(r.hex);
                      }}
                    >
                      <span>{r.name}</span>
                      <span className="muted">{priceLine(r)}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}
            {tab === "politics" && (
              <PoliticsPanel
                tide={sum.tide}
                onProfile={(c) => {
                  setProfile(c);
                  setTab("powers");
                }}
              />
            )}
            {tab === "fleets" && (
              <FleetsHere
                fleets={fleets}
                hex={selected}
                rules={rules}
                onProfile={(c) => {
                  setProfile(c);
                  setTab("powers");
                }}
                onFocus={(h) => {
                  setSelected(h);
                  setFocus(h);
                }}
              />
            )}
            {tab === "blockades" &&
              (siege !== null ? (
                <BlockadePanel
                  id={siege}
                  tide={sum.tide}
                  onBack={() => setSiege(null)}
                  onProfile={(c) => {
                    setProfile(c);
                    setTab("powers");
                  }}
                />
              ) : (
                <div>
                  <h2>Blockades</h2>
                  <p className="muted">
                    Ongoing sieges first. A blockade starves an island Tide by Tide; at 100% it surrenders to whoever
                    can land marines. Tap one to follow it.
                  </p>
                  <BlockadeList rows={sieges} onOpen={setSiege} empty="No blockades yet: they come with wars." />
                </div>
              ))}
            {tab === "powers" &&
              (profile === null ? (
                <div>
                  <h2>Powers</h2>
                  <p className="muted">Tap a power, or a held island on the chart, to see its captains.</p>
                  <ul className="list">
                    {map.parties.map((p) => (
                      <li key={p.id}>
                        <span>
                          <span className="swatch" style={{ background: color(p.id) }} /> <b>{p.name}</b>
                          <br />
                          <span className="muted">{p.islands} islands · </span>
                          {p.captains.map((c, i) => (
                            <span key={c}>
                              {i > 0 && ", "}
                              <button className="link" onClick={() => setProfile(c)}>
                                {map.islands.find((x) => x.owner === c)?.owner_name ?? `#${c}`}
                              </button>
                            </span>
                          ))}
                        </span>
                      </li>
                    ))}
                  </ul>
                </div>
              ) : (
                <ProfilePanel
                  cid={profile}
                  pid={null}
                  tide={sum.tide}
                  onBack={() => setProfile(null)}
                  onFocus={(h) => {
                    setFocus(h);
                    setSelected(h);
                  }}
                  onWrite={() => {}}
                />
              ))}
          </div>
        </aside>
      </main>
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

/** The fleets at the chosen hex (or, with none there, the biggest afloat), ship by ship. */
/** A fleet's hold: how full, and with what. */
function Hold({ f }: { f: ObserverFleet }) {
  const cargo = Object.entries(f.cargo ?? {});
  const cap = f.capacity ?? 0;
  if (!cap) return null;
  const used = f.cargo_units ?? 0;
  return (
    <div className="hold small">
      <span className="hold-bar" title={`${used} of ${cap} units`}>
        <span style={{ width: `${Math.min(100, (100 * used) / cap)}%` }} />
      </span>{" "}
      {cargo.length === 0 ? (
        <span className="muted">hold empty ({cap} units)</span>
      ) : (
        <>
          {used}/{cap}:{" "}
          {cargo.map(([g, q]) => (
            <span key={g} className="chip">
              {g} {q}
            </span>
          ))}
        </>
      )}
    </div>
  );
}

type FleetList = "biggest" | "trade";

/** The fleets at the chosen hex, or a list: the biggest afloat, or the trade under way. */
function FleetsHere({
  fleets,
  hex,
  rules,
  onProfile,
  onFocus,
}: {
  fleets: ObserverFleet[];
  hex: Hex | null;
  rules: Rules;
  onProfile: (captain: number) => void;
  onFocus: (h: Hex) => void;
}) {
  const [list, setList] = useState<FleetList>("trade");
  const here = hex ? fleets.filter((f) => f.hex[0] === hex[0] && f.hex[1] === hex[1]) : [];
  const trading = fleets
    .filter((f) => f.voyage && f.voyage.kind !== "course")
    .sort((a, b) => (b.cargo_units ?? 0) - (a.cargo_units ?? 0) || a.id - b.id);
  const shown =
    here.length > 0
      ? here
      : list === "trade"
        ? trading.slice(0, 30)
        : [...fleets].sort((a, b) => b.ships - a.ships || a.id - b.id).slice(0, 12);
  const afloat = fleets.reduce((n, f) => n + (f.cargo_units ?? 0), 0);
  return (
    <div>
      {here.length > 0 ? (
        <h2>Fleets at [{hex!.join(", ")}]</h2>
      ) : (
        <>
          <div className="row wrap fleet-lists">
            <button className={list === "trade" ? "on" : ""} aria-pressed={list === "trade"} onClick={() => setList("trade")}>
              Trade under way ({trading.length})
            </button>
            <button className={list === "biggest" ? "on" : ""} aria-pressed={list === "biggest"} onClick={() => setList("biggest")}>
              Biggest fleets
            </button>
          </div>
          {list === "trade" && (
            <p className="small">
              {afloat} units of goods afloat. Goods only move in ships: merchants carry surplus to a Free Port, sell it on the
              Exchange, buy what home needs and sail back; haulers carry others&rsquo; goods under freight contracts. The
              Trade chart view draws each voyage.
            </p>
          )}
        </>
      )}
      <p className="muted small">
        Tap a ship on the chart to see its fleet here. Each fleet is drawn as its biggest ship; tap a ship below for what
        it is and what it can do.
      </p>
      {shown.map((f) => (
        <div key={f.id} className="card">
          <h3>
            <span className="swatch" style={{ background: color(f.party) }} />{" "}
            <button className="link" onClick={() => onProfile(f.owner)}>
              {f.owner_name}
            </button>{" "}
            <span className="muted small">
              {f.docked !== null ? "in harbour" : "at sea"}
              {f.mission && ` · ${f.mission}`}
              {f.stance && ` · ${f.stance}`}
            </span>
          </h3>
          {f.voyage && (
            <p className={`voyage voyage-${f.voyage.kind}`}>
              {f.voyage.kind === "freight" ? "⚖ " : f.voyage.kind === "trade" ? "⚓ " : "→ "}
              {f.voyage.text}
            </p>
          )}
          <Hold f={f} />
          <p className="muted small">
            {f.ships} ship{f.ships === 1 ? "" : "s"}: {f.warships} warship{f.warships === 1 ? "" : "s"}, {f.merchants}{" "}
            merchant{f.merchants === 1 ? "" : "s"}
            {f.hull_pct !== undefined && ` · hull ${f.hull_pct}%`}
            {!!f.marines && ` · ${f.marines} marines`}
            {here.length === 0 && (
              <>
                {" · "}
                <button className="link" onClick={() => onFocus(f.hex)}>
                  show on chart
                </button>
              </>
            )}
          </p>
          <ShipList rules={rules} flag={color(f.party)} ships={(f.classes ?? []).map((c, i) => ({ key: i, cls: c }))} />
        </div>
      ))}
    </div>
  );
}
