import { useCallback, useEffect, useState } from "react";
import {
  api,
  type BlockadeSummary,
  type Dispatch,
  type Order,
  type PlayerView,
  type PriceRow,
  type Rules,
  type Sight,
  type WorldInfo,
  type WorldMap,
} from "./api";
import { type Layer, partyColor } from "./chartLayers";
import { type Hex, distance, key, neighbors } from "./hex";
import { IslandScene, type PlotSel } from "./IslandScene";
import { Observer } from "./Observer";
import { type Fit, MapView } from "./MapView";
import { DispatchPanel, HerePanel, IntelPanel, MessagesPanel, OrdersPanel } from "./panels";
import { BlockadeList, BlockadePanel } from "./blockade";
import { PowersPanel, ProfilePanel, TradePanel, priceLine } from "./views";
import { PoliticsPanel } from "./politics";

type Tab = "dispatch" | "here" | "orders" | "intel" | "trade" | "powers" | "messages";

/** Each chart view has a panel tab that goes with it. */
const LAYER_TAB: Partial<Record<Layer, Tab>> = { political: "powers", intel: "intel", trade: "trade" };
const TAB_LAYER: Partial<Record<Tab, Layer>> = { powers: "political", intel: "intel", trade: "trade" };
const LAYERS: [Layer, string][] = [
  ["chart", "Chart"],
  ["political", "Political"],
  ["intel", "Intel"],
  ["trade", "Trade"],
];
type Mode = "island" | "chart";
const STORE_KEY = "tidewatch.player";

function storedPlayer(): number | null {
  try {
    const v = localStorage.getItem(STORE_KEY);
    return v ? Number(v) : null;
  } catch {
    return null;
  }
}

function remember(pid: number | null) {
  try {
    if (pid === null) localStorage.removeItem(STORE_KEY);
    else localStorage.setItem(STORE_KEY, String(pid));
  } catch {
    /* private mode */
  }
}

const same = (a: Hex, b: Hex) => a[0] === b[0] && a[1] === b[1];

export function App() {
  const [info, setInfo] = useState<WorldInfo | null>(null);
  const [map, setMap] = useState<WorldMap | null>(null);
  const [rules, setRules] = useState<Rules | null>(null);
  const [pid, setPid] = useState<number | null>(storedPlayer());
  const [view, setView] = useState<PlayerView | null>(null);
  const [dispatch, setDispatch] = useState<Dispatch | null>(null);
  const [tab, setTab] = useState<Tab>("dispatch");
  const [mode, setMode] = useState<Mode>("island");
  const [shown, setShown] = useState<number | null>(null); // the island in the island view
  const [plot, setPlot] = useState<PlotSel | null>(null);
  const [selected, setSelected] = useState<Hex | null>(null);
  const [fleet, setFleet] = useState<number | null>(null);
  const [picking, setPicking] = useState(false);
  const [focus, setFocus] = useState<Hex | null>(null);
  const [fit, setFit] = useState<Fit>({ n: 0, to: "local" });
  const [layer, setLayer] = useState<Layer>("chart");
  const [profile, setProfile] = useState<number | null>(null);
  const [siege, setSiege] = useState<number | null>(null);
  const [sieges, setSieges] = useState<BlockadeSummary[] | null>(null);
  const [letterTo, setLetterTo] = useState<number | null>(null);
  const [sight, setSight] = useState<Sight | null>(null);
  const [good, setGood] = useState("timber");
  const [priceRows, setPriceRows] = useState<PriceRow[] | null>(null);
  const [tradePort, setTradePort] = useState<number | null>(null);
  const [note, setNote] = useState<{ text: string; error: boolean } | null>(null);
  const [busy, setBusy] = useState(false);
  const [fatal, setFatal] = useState("");
  const [observing, setObserving] = useState(false);

  useEffect(() => {
    Promise.all([api.world(), api.rules()]).then(
      ([w, r]) => {
        setInfo(w);
        setRules(r);
      },
      (e: Error) => setFatal(`Can't reach the game server (${e.message}). Is "tidewatch serve" running?`),
    );
  }, []);

  const refresh = useCallback(async () => {
    if (pid === null) return;
    try {
      const [v, m] = await Promise.all([api.view(pid), api.map(pid)]);
      setView(v);
      setMap(m);
      setDispatch(v.tide > 0 ? await api.dispatch(pid).catch(() => null) : null);
    } catch (e) {
      setFatal((e as Error).message);
    }
  }, [pid]);

  useEffect(() => {
    refresh();
  }, [refresh]);

  // The intel view needs your lookouts; the trade view, one good's prices everywhere.
  useEffect(() => {
    if (pid === null || layer !== "intel") return;
    api.sight(pid).then(setSight, () => setSight(null));
  }, [pid, layer, view]);
  useEffect(() => {
    if (pid === null || tab !== "powers") return;
    let live = true;
    api
      .blockades(pid)
      .then((r) => live && setSieges(r))
      .catch(() => live && setSieges([]));
    return () => {
      live = false;
    };
  }, [pid, tab, view?.tide]);
  const openSiege = (id: number) => {
    setSiege(id);
    setProfile(null);
    setTab("powers");
  };

  const wantPrices = layer === "trade" || tab === "trade";
  useEffect(() => {
    if (pid === null || !wantPrices) return;
    setPriceRows(null);
    api.prices(pid, good).then(
      (r) => setPriceRows(r.ports),
      () => setPriceRows([]),
    );
  }, [pid, good, wantPrices, view]);

  // Start on the home island, with the chart centred on it.
  const home = view?.islands[0];
  const hereSiege =
    (selected && map?.islands.find((i) => i.hex[0] === selected[0] && i.hex[1] === selected[1])?.blockade) || null;
  useEffect(() => {
    if (!home) return;
    setShown((s) => s ?? home.id);
    setFocus((f) => f ?? home.hex);
    setSelected((s) => s ?? home.hex);
  }, [home]);

  const flash = (text: string, error = false) => {
    setNote({ text, error });
    window.setTimeout(() => setNote((n) => (n?.text === text ? null : n)), 4000);
  };

  const submit = async (order: Order): Promise<boolean> => {
    if (pid === null) return false;
    const res = await api.submit(pid, order);
    if (res.ok) {
      flash(`Order queued for the next Tide.`);
      setView((v) => (v ? { ...v, pending_orders: res.pending } : v));
    } else {
      flash(res.errors.join("; "), true);
    }
    return res.ok;
  };
  const submitAndRefresh = async (o: Order) => {
    const ok = await submit(o);
    if (ok) refresh();
    return ok;
  };

  /** Go ashore on one of your islands. */
  const goAshore = (id: number) => {
    const isl = view?.islands.find((i) => i.id === id);
    if (!isl) return;
    setShown(id);
    setSelected(isl.hex);
    setFocus(isl.hex);
    setPlot(null);
    setMode("island");
    setPicking(false);
    setTab("here");
  };

  const onSelect = (h: Hex) => {
    if (picking && fleet !== null && map) {
      setPicking(false);
      submit({ type: "move", fleet, to: [destination(h, fleet)] }).then(() => refresh());
      setSelected(h);
      return;
    }
    const isl = map?.islands.find((i) => same(i.hex, h));
    if (layer === "political" && isl?.owner != null && !isl.free_port) {
      setSelected(h);
      openProfile(isl.owner);
      return;
    }
    if (layer === "trade" && isl && view?.ports.some((p) => p.id === isl.id)) {
      setSelected(h);
      setTradePort(isl.id);
      setTab("trade");
      return;
    }
    const own = view?.islands.find((i) => same(i.hex, h));
    if (own) {
      goAshore(own.id);
      return;
    }
    setSelected(h);
    const here = view?.fleets.find((f) => same(f.hex, h));
    if (here) setFleet(here.id);
    setTab("here");
  };

  const openProfile = (id: number) => {
    setProfile(id);
    setTab("powers");
  };

  const chooseLayer = (l: Layer) => {
    setLayer(l);
    const t = LAYER_TAB[l];
    if (t) setTab(t);
  };

  const chooseTab = (t: Tab) => {
    setTab(t);
    if (t === "powers") {
      setProfile(null);
      setSiege(null);
    }
    const l = TAB_LAYER[t];
    if (l && mode === "chart") setLayer(l);
  };

  /** Dock at ports and own islands; for any other island, sail to the sea beside it. */
  const destination = (h: Hex, fid: number): Hex | { island: number } => {
    const isl = map?.islands.find((i) => same(i.hex, h));
    if (!isl) return h;
    if (isl.free_port || isl.owner === pid) return { island: isl.id };
    const from = view?.fleets.find((f) => f.id === fid)?.hex ?? h;
    const land = new Set(map?.islands.map((i) => key(i.hex)));
    const sea = neighbors(h).filter((n) => !land.has(key(n)));
    sea.sort((a, b) => distance(a, from) - distance(b, from));
    return sea[0] ?? h;
  };

  const cancel = async (i: number) => {
    if (pid === null) return;
    const res = await api.cancel(pid, i);
    setView((v) => (v ? { ...v, pending_orders: res.pending } : v));
  };

  const advance = async () => {
    setBusy(true);
    try {
      const r = await api.advance();
      flash(`Tide ${r.tide} has turned.`);
      setInfo((i) => (i ? { ...i, tide: r.tide } : i));
      await refresh();
      setTab("dispatch");
    } catch (e) {
      flash((e as Error).message, true);
    } finally {
      setBusy(false);
    }
  };

  if (fatal) return <div className="splash error">{fatal}</div>;
  if (!info || !rules) return <div className="splash">Reading the charts…</div>;

  if (observing) return <Observer rules={rules} onLeave={() => setObserving(false)} />;

  if (pid === null || !info.players.some((p) => p.id === pid)) {
    return (
      <div className="splash">
        <h1 className="logo">Tidewatch</h1>
        <p>Choose your captain (local play).</p>
        {info.players.length === 0 && <p className="muted">This world has no human captains.</p>}
        {info.players.map((p) => (
          <button
            key={p.id}
            className="primary wide"
            onClick={() => {
              remember(p.id);
              setPid(p.id);
            }}
          >
            {p.name}
          </button>
        ))}
        {info.dev && (
          <>
            <p className="muted">Or watch the world run by itself (dev):</p>
            <button className="wide" onClick={() => setObserving(true)}>
              Watch the world
            </button>
          </>
        )}
      </div>
    );
  }

  if (!view || !map) return <div className="splash">Reading the charts…</div>;

  const island = view.islands.find((i) => i.id === shown) ?? view.islands[0];
  const docked = island ? view.fleets.filter((f) => f.docked_at === island.id) : [];
  const tabs: [Tab, string][] = [
    ["dispatch", "Dispatch"],
    ["here", mode === "island" && island ? island.name : "Here"],
    ["orders", "Orders"],
    ["intel", "Intel"],
    ["trade", "Trade"],
    ["powers", "Powers"],
    ["messages", "Letters"],
  ];
  const prices = new Map((priceRows ?? []).map((r) => [r.port, priceLine(r)] as [number, string]));

  return (
    <div className="app">
      <header className="bar">
        <strong className="logo">Tidewatch</strong>
        <span className="pill" title="Tides turned so far">
          Tide {view.tide}
        </span>
        <span className="pill gold" title="Your Bank gold (travels with you; each island also has a treasury)">
          <span className="coin" aria-hidden="true" /> {view.player.bank_gold}
        </span>
        <span className="spacer" />
        {info.dev && (
          <button className="primary" disabled={busy} onClick={advance}>
            {busy ? "Turning…" : "Turn the Tide"}
          </button>
        )}
        <button
          className="captain"
          onClick={() => {
            remember(null);
            setPid(null);
            setView(null);
          }}
          title="Switch captain"
        >
          {view.player.name}
        </button>
      </header>
      <main className="body">
        <div className={`stage stage-${mode}`}>
          {mode === "island" && island ? (
            <IslandScene
              isl={island}
              fleets={docked}
              plot={plot}
              selectedFleet={fleet}
              onPlot={(p) => {
                setPlot(p);
                setSelected(island.hex);
                setTab("here");
              }}
              onFleet={(id) => {
                setFleet(id);
                setPlot(null);
                setSelected(island.hex);
                setTab("here");
              }}
            />
          ) : (
            <MapView
              radius={map.radius}
              charted={map.charted}
              islands={map.islands}
              me={pid}
              fleets={view.fleets}
              sightings={view.sightings}
              pending={view.pending_orders}
              tide={view.tide}
              selected={selected}
              selectedFleet={fleet}
              picking={picking}
              focus={focus}
              fit={fit}
              onSelect={onSelect}
              layer={layer}
              parties={map.parties}
              lookouts={sight?.lookouts ?? []}
              ports={view.ports.map((p) => p.id)}
              prices={layer === "trade" ? prices : new Map()}
            />
          )}
          <div className="switcher" role="tablist" aria-label="View">
            {view.islands.map((i) => (
              <button
                key={i.id}
                role="tab"
                aria-selected={mode === "island" && island?.id === i.id}
                className={mode === "island" && island?.id === i.id ? "on" : ""}
                onClick={() => goAshore(i.id)}
              >
                {i.name}
              </button>
            ))}
            <button
              role="tab"
              aria-selected={mode === "chart"}
              className={mode === "chart" ? "on" : ""}
              onClick={() => {
                setMode("chart");
                if (island) setFocus(island.hex);
              }}
            >
              Sea chart
            </button>
          </div>
          {mode === "chart" && !picking && (
            <div className="layers" role="tablist" aria-label="Chart view">
              {LAYERS.map(([l, label]) => (
                <button
                  key={l}
                  role="tab"
                  aria-selected={layer === l}
                  className={layer === l ? "on" : ""}
                  onClick={() => chooseLayer(l)}
                >
                  {label}
                </button>
              ))}
            </div>
          )}
          {mode === "chart" && !picking && layer !== "chart" && (
            <div className="legend">
              {layer === "political" &&
                (map.parties.length === 0 ? (
                  <span className="muted">No flags on your chart yet.</span>
                ) : (
                  map.parties.slice(0, 6).map((p) => (
                    <div key={p.id}>
                      <span className="swatch" style={{ background: partyColor(p, p.id) }} /> {p.name}
                      {p.relation === "war" && <span className="tag tag-war">war</span>}
                    </div>
                  ))
                ))}
              {layer === "intel" && (
                <>
                  <div>
                    <span className="swatch swatch-clear" /> Watched now
                  </div>
                  <div>
                    <span className="swatch swatch-fog" /> Charted, not watched
                  </div>
                  <div>
                    <span className="swatch swatch-edge" /> Edge of your sight
                  </div>
                </>
              )}
              {layer === "trade" && (
                <div>
                  <span className="coin" /> Exchanges · prices for <b>{good}</b>
                </div>
              )}
            </div>
          )}
          {mode === "chart" && !picking && (
            <div className="zoomer">
              <button onClick={() => setFit((f) => ({ n: f.n + 1, to: "local" }))}>Home waters</button>
              <button onClick={() => setFit((f) => ({ n: f.n + 1, to: "world" }))}>All I know</button>
            </div>
          )}
          {picking && (
            <div className="hint">
              Tap where to sail. <button onClick={() => setPicking(false)}>Cancel</button>
            </div>
          )}
          {note && <div className={`toast ${note.error ? "toast-error" : ""}`}>{note.text}</div>}
        </div>
        <aside className="panel">
          <nav className="tabs" role="tablist">
            {tabs.map(([t, label]) => (
              <button
                key={t}
                role="tab"
                aria-selected={tab === t}
                className={tab === t ? "tab active" : "tab"}
                onClick={() => chooseTab(t)}
              >
                {label}
                {t === "orders" && view.pending_orders.length > 0 && (
                  <span className="badge">{view.pending_orders.length}</span>
                )}
              </button>
            ))}
          </nav>
          <div className="panel-body">
            {tab === "dispatch" && (
              <DispatchPanel
                dispatch={dispatch}
                view={view}
                submit={submitAndRefresh}
                onHome={() => {
                  if (home) goAshore(home.id);
                }}
              />
            )}
            {tab === "here" && hereSiege && (
              <button className="siege-banner" onClick={() => openSiege(hereSiege)}>
                ⚔ This island is under blockade: follow the siege
              </button>
            )}
            {tab === "here" && (
              <HerePanel
                hex={selected}
                view={view}
                map={map.islands}
                rules={rules}
                pid={pid}
                selectedFleet={fleet}
                onSelectFleet={setFleet}
                onCourse={(id) => {
                  setFleet(id);
                  setMode("chart");
                  setPicking(true);
                }}
                submit={submitAndRefresh}
                plot={plot}
                onPlot={setPlot}
                onProfile={openProfile}
              />
            )}
            {tab === "orders" && <OrdersPanel view={view} map={map.islands} onCancel={cancel} />}
            {tab === "intel" && (
              <IntelPanel
                pid={pid}
                tide={view.tide}
                lookouts={layer === "intel" ? sight?.lookouts : undefined}
                onFocus={(h) => {
                  setMode("chart");
                  setFocus(h);
                  setSelected(h);
                }}
              />
            )}
            {tab === "trade" && (
              <TradePanel
                pid={pid}
                view={view}
                resources={rules.resources}
                good={good}
                onGood={setGood}
                rows={priceRows}
                port={tradePort}
                onPort={(id, h) => {
                  setTradePort(id);
                  setSelected(h);
                  setFocus(h);
                }}
                submit={submitAndRefresh}
              />
            )}
            {tab === "powers" &&
              (siege !== null ? (
                <BlockadePanel id={siege} pid={pid} tide={view.tide} onBack={() => setSiege(null)} onProfile={openProfile} />
              ) : profile === null ? (
                <>
                  <PowersPanel pid={pid} tide={view.tide} parties={map.parties} onProfile={openProfile} />
                  <h4>Blockades</h4>
                  <BlockadeList rows={sieges} onOpen={openSiege} empty="No blockades you are part of or can see." />
                  <PoliticsPanel pid={pid} tide={view.tide} onProfile={openProfile} />
                </>
              ) : (
                <ProfilePanel
                  cid={profile}
                  pid={pid}
                  tide={view.tide}
                  onBack={() => setProfile(null)}
                  onFocus={(h) => {
                    setMode("chart");
                    setFocus(h);
                    setSelected(h);
                  }}
                  onWrite={(id) => {
                    setLetterTo(id);
                    setTab("messages");
                  }}
                />
              ))}
            {tab === "messages" && <MessagesPanel pid={pid} tide={view.tide} initialTo={letterTo} />}
          </div>
        </aside>
      </main>
    </div>
  );
}
