import { useCallback, useEffect, useState } from "react";
import { api, type Dispatch, type Order, type PlayerView, type Rules, type WorldInfo, type WorldMap } from "./api";
import { type Hex, distance, key, neighbors } from "./hex";
import { MapView } from "./MapView";
import { DispatchPanel, HerePanel, IntelPanel, MessagesPanel, OrdersPanel } from "./panels";

type Tab = "dispatch" | "here" | "orders" | "intel" | "messages";
const TABS: [Tab, string][] = [
  ["dispatch", "Dispatch"],
  ["here", "Chart"],
  ["orders", "Orders"],
  ["intel", "Intel"],
  ["messages", "Messages"],
];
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

export function App() {
  const [info, setInfo] = useState<WorldInfo | null>(null);
  const [map, setMap] = useState<WorldMap | null>(null);
  const [rules, setRules] = useState<Rules | null>(null);
  const [pid, setPid] = useState<number | null>(storedPlayer());
  const [view, setView] = useState<PlayerView | null>(null);
  const [dispatch, setDispatch] = useState<Dispatch | null>(null);
  const [tab, setTab] = useState<Tab>("dispatch");
  const [selected, setSelected] = useState<Hex | null>(null);
  const [fleet, setFleet] = useState<number | null>(null);
  const [picking, setPicking] = useState(false);
  const [focus, setFocus] = useState<Hex | null>(null);
  const [note, setNote] = useState<{ text: string; error: boolean } | null>(null);
  const [busy, setBusy] = useState(false);
  const [fatal, setFatal] = useState("");

  useEffect(() => {
    Promise.all([api.world(), api.map(), api.rules()]).then(
      ([w, m, r]) => {
        setInfo(w);
        setMap(m);
        setRules(r);
      },
      (e: Error) => setFatal(`Can't reach the game server (${e.message}). Is "tidewatch serve" running?`),
    );
  }, []);

  const refresh = useCallback(async () => {
    if (pid === null) return;
    try {
      const v = await api.view(pid);
      setView(v);
      setDispatch(v.tide > 0 ? await api.dispatch(pid).catch(() => null) : null);
    } catch (e) {
      setFatal((e as Error).message);
    }
  }, [pid]);

  useEffect(() => {
    refresh();
  }, [refresh]);

  // Centre on home the first time a player's view arrives.
  const homeHex = view?.islands[0]?.hex;
  useEffect(() => {
    if (homeHex && !focus) setFocus(homeHex);
  }, [homeHex, focus]);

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

  const onSelect = (h: Hex) => {
    if (picking && fleet !== null && map) {
      setPicking(false);
      submit({ type: "move", fleet, to: [destination(h, fleet)] }).then(() => refresh());
      setSelected(h);
      return;
    }
    setSelected(h);
    const here = view?.fleets.find((f) => f.hex[0] === h[0] && f.hex[1] === h[1]);
    if (here) setFleet(here.id);
    setTab("here");
  };

  /** Dock at ports and own islands; for any other island, sail to the sea beside it. */
  const destination = (h: Hex, fid: number): Hex | { island: number } => {
    const isl = map?.islands.find((i) => i.hex[0] === h[0] && i.hex[1] === h[1]);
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
      setMap(await api.map());
      await refresh();
      setTab("dispatch");
    } catch (e) {
      flash((e as Error).message, true);
    } finally {
      setBusy(false);
    }
  };

  if (fatal) return <div className="splash error">{fatal}</div>;
  if (!info || !map || !rules) return <div className="splash">Reading the charts…</div>;

  if (pid === null || !info.players.some((p) => p.id === pid)) {
    return (
      <div className="splash">
        <h1>Tidewatch</h1>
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
      </div>
    );
  }

  if (!view) return <div className="splash">Reading the charts…</div>;

  return (
    <div className="app">
      <header className="bar">
        <strong>Tidewatch</strong>
        <span className="muted">Tide {view.tide}</span>
        <span className="gold" title="Bank gold">
          Bank {view.player.bank_gold}
        </span>
        <span className="spacer" />
        {info.dev && (
          <button className="primary" disabled={busy} onClick={advance}>
            {busy ? "Turning…" : "Turn the Tide"}
          </button>
        )}
        <button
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
        <div className="chart">
          <MapView
            radius={map.radius}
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
            onSelect={onSelect}
          />
          {picking && (
            <div className="hint">
              Tap where to sail. <button onClick={() => setPicking(false)}>Cancel</button>
            </div>
          )}
          {note && <div className={`toast ${note.error ? "toast-error" : ""}`}>{note.text}</div>}
        </div>
        <aside className="panel">
          <nav className="tabs" role="tablist">
            {TABS.map(([t, label]) => (
              <button
                key={t}
                role="tab"
                aria-selected={tab === t}
                className={tab === t ? "tab active" : "tab"}
                onClick={() => setTab(t)}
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
                submit={async (o) => {
                  const ok = await submit(o);
                  if (ok) refresh();
                  return ok;
                }}
                onHome={() => {
                  const h = view.islands[0]?.hex;
                  if (h) {
                    setFocus(h);
                    setSelected(h);
                    setTab("here");
                  }
                }}
              />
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
                  setPicking(true);
                }}
                submit={async (o) => {
                  const ok = await submit(o);
                  if (ok) refresh();
                  return ok;
                }}
              />
            )}
            {tab === "orders" && <OrdersPanel view={view} map={map.islands} onCancel={cancel} />}
            {tab === "intel" && (
              <IntelPanel
                pid={pid}
                tide={view.tide}
                onFocus={(h) => {
                  setFocus(h);
                  setSelected(h);
                }}
              />
            )}
            {tab === "messages" && <MessagesPanel pid={pid} tide={view.tide} />}
          </div>
        </aside>
      </main>
    </div>
  );
}
