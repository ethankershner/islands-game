// Client for the Tidewatch HTTP API (backend/src/tidewatch/server/app.py).
// Types are written by hand for now; docs/13 plans to generate them from OpenAPI.

import type { Hex } from "./hex";

export interface WorldInfo {
  tide: number;
  radius: number;
  dev: boolean;
  players: { id: number; name: string }[];
}

export interface MapIsland {
  id: number;
  name: string;
  hex: Hex;
  size: string;
  terrain: string;
  owner: number | null;
  owner_name: string | null;
  /** The owner's party: their faction, or the captain themself (null for Free Ports). */
  party: number | null;
  free_port: boolean;
  settled: boolean;
  hall_level: number;
  /** An ongoing blockade of this island you know of (its id). */
  blockade?: number | null;
}

export type Relation = "you" | "ally" | "war" | "neutral";

/** A power whose flag flies on a charted island (the political chart). */
export interface Party {
  id: number;
  name: string;
  faction: boolean;
  relation: Relation;
  captains: number[];
  islands: number;
}

export interface WorldMap {
  radius: number;
  /** Hexes this captain has charted (null for the full, unfiltered map). */
  charted: Hex[] | null;
  parties: Party[];
  islands: MapIsland[];
}

export interface Achievement {
  id: string;
  title: string;
  text: string;
  earned: boolean;
}

/** A captain's public profile. */
export interface Profile {
  id: number;
  name: string;
  npc: boolean;
  state: string;
  party: number;
  party_name: string;
  faction: { id: number; name: string; type: string } | null;
  islands: number;
  bio: string;
  you: boolean;
  relation?: Relation;
  protected_until: number;
  infamy: number;
  intel_reputation: string;
  at_war_with: { id: number; name: string }[];
  holdings: { islands: number; towns: number; largest_hall: number; by_size: Record<string, number> };
  island_list: { id: number; name: string; size: string; terrain: string; hall_level: number; home: boolean; hex?: Hex }[];
  faction_detail: {
    id: number;
    name: string;
    type: string;
    leader: string | null;
    members: { id: number; name: string }[];
    founded_tide: number;
  } | null;
  achievements: Achievement[];
  chronicle: { tide: number; kind: string; text: string }[];
}

/** Where a captain is watching from right now (the intel chart). */
export interface Sight {
  tide: number;
  lookouts: { hex: Hex; range: number; kind: string; name: string }[];
}

/** One power in the observer's summary (dev only: the whole world at once). */
export interface PowerRow {
  party: number;
  name: string;
  faction: boolean;
  captains: number;
  islands: number;
  towns: number;
  pop: number;
  gold: number;
  fleets: number;
  ships: number;
  warships: number;
  merchants: number;
}

export interface ObserverSummary {
  tide: number;
  powers: PowerRow[];
  wars: { a: number; b: number; a_name: string; b_name: string; since: number }[];
  factions: { id: number; name: string; type: string; members: number }[];
  chronicle: { tide: number; kind: string; text: string }[];
  totals: {
    pop: number;
    gold: number;
    islands_held: number;
    islands: number;
    ships: number;
    warships: number;
    open_orders: number;
  };
  prices: Record<string, { company_sells: string | null; volume: string }>;
}

export interface ObserverFleet {
  id: number;
  owner: number;
  owner_name: string;
  party: number;
  hex: Hex;
  docked: number | null;
  ships: number;
  warships: number;
  merchants: number;
  heading: Hex | null;
  mission: string | null;
  classes?: string[];
  flagship?: string | null;
  hull_pct?: number;
  marines?: number;
  stance?: string;
  /** the hold, in units (as strings), its fill and size */
  cargo?: Record<string, string>;
  cargo_units?: number;
  capacity?: number;
  /** what it's doing with that hold: a freight contract, an NPC trade run, or a course */
  voyage?: { kind: "freight" | "trade" | "course"; text: string; to: string | null } | null;
}

/** Who traded with whom (observer): the trade ledger summed over a window of Tides. */
export interface TradeWho {
  id: number;
  name: string;
  qty: number;
}
export interface TradeGood {
  resource: string;
  made: number;
  company_sold: number;
  company_bought: number;
  captains: number;
  captain_price: number | null;
  makers: TradeWho[];
  buyers: TradeWho[];
  sources: TradeWho[];
}
export interface TradeFlow {
  seller: number;
  seller_name: string;
  buyer: number;
  buyer_name: string;
  resource: string;
  qty: number;
  value: number;
}
export interface TradeSummary {
  tides: number;
  from_tide: number | null;
  company_sold: number;
  company_bought: number;
  captains: number;
  captain_share: number | null;
  series: { tide: number; share: number | null }[];
  goods: TradeGood[];
  flows: TradeFlow[];
}

export interface PriceRow {
  port: number;
  name: string;
  kind: string;
  hex: Hex;
  distance: number | null;
  resource: string;
  base: string;
  best_bid: string | null;
  best_ask: string | null;
  company_buys?: string;
  company_sells?: string;
  last: string | null;
  you_have?: string;
}

export interface Project {
  kind: "build" | "upgrade" | "demolish" | "hall_upgrade";
  target: string;
  building_id: number | null;
  level: number;
  remaining: number;
  started: boolean;
}

export interface OwnIsland {
  id: number;
  name: string;
  hex: Hex;
  size: string;
  terrain: string;
  hall_level: number;
  pop: number;
  housing_cap: number;
  happiness: number;
  treasury: string;
  slots: string;
  storage_cap: string;
  storage: Record<string, string>;
  buildings: { id: number; type: string; level: number; workers: number }[];
  build_queue: string[];
  ship_queue: string[];
  projects: Project[];
  deposits: Record<string, string>;
}

export interface OwnFleet {
  id: number;
  name: string;
  hex: Hex;
  docked_at: number | null;
  speed: string;
  route_remaining: number;
  destination: Hex | null;
  ships: { id: number; class: string; name: string; hull: number; crew: number }[];
  cargo: Record<string, string>;
  marines?: number;
  stance?: string;
  mission?: { type: string; island?: number } | null;
}

export interface Report {
  id: number;
  tide: number;
  q: number;
  r: number;
  fidelity: "glimpse" | "sighting" | "full";
  size: string;
  provenance: "own" | "allied" | "received" | "forged";
  source: number;
  party?: string;
  count?: number;
  mix?: { warships: number; merchants: number };
  heading?: Hex | null;
  owner_name?: string;
  ships?: { class: string; hull_pct: number }[];
  mission?: string | null;
  checked?: string;
  /** the biggest ship seen (a Sighting or Full report) */
  flagship?: string | null;
  owner?: number;
  cargo_units?: number;
  /** a Full report reads the hold */
  cargo?: Record<string, number>;
  marines?: number;
}

export interface Port {
  id: number;
  name: string;
  kind: string;
  hex: Hex;
  distance: number | null;
  your_goods_here: Record<string, string>;
}

export interface PlayerView {
  tide: number;
  player: { id: number; name: string; bank_gold: string };
  islands: OwnIsland[];
  fleets: OwnFleet[];
  pending_orders: Order[];
  ports: Port[];
  sightings: Report[];
  invites: { faction: number; name: string; type: string; tide: number }[];
}

export interface DispatchEvent {
  category: "critical" | "results" | "economy" | "orders";
  text: string;
}

export interface Dispatch {
  tide: number;
  bank_gold: number;
  faction: string;
  messages: string[];
  intel: string[];
  events: DispatchEvent[];
  islands: IslandSummary[];
  text: string;
}

/** Per-island numbers in a Dispatch. Gold and goods are fixed-point (x1000). */
export interface IslandSummary {
  island_id: number;
  name: string;
  pop_before: number;
  pop_after: number;
  pop_cap: number;
  happiness: number;
  food_flow: number;
  food_stock: number;
  treasury_before: number;
  treasury_after: number;
}

export const units = (fixed: number, digits = 0): string => (fixed / 1000).toFixed(digits);

export interface Rules {
  resources: string[];
  buildings: Record<
    string,
    {
      category: string;
      workers: number;
      cost: Record<string, string>;
      build_time: number;
      requires: string | null;
      does: string;
      deposit: string | null;
    }
  >;
  ships: Record<
    string,
    {
      speed: string;
      hull: number;
      guns: number;
      cargo: number;
      crew: number;
      marines: number;
      colonists: number;
      bombard: number;
      upkeep: string;
      role: string;
      shipyard_level: number;
      cost: Record<string, string>;
      build_time: number;
    }
  >;
}

export interface BlockadeShip {
  id: number;
  name: string;
  cls: string;
  side: "a" | "d";
  fleet: number;
  owner: number;
  hull: number;
  max: number;
}

export interface BlockadeTide {
  t: number;
  progress: number;
  gain: number;
  contested: boolean;
  food: number;
  pop: number;
  happiness: number;
  fort: number | null;
  fort_guns: number;
  attack_power: number;
  defence_power: number;
  ships: BlockadeShip[];
  events: string[];
}

export interface BlockadeSummary {
  id: number;
  island: number;
  island_name: string;
  hex: Hex | null;
  attacker: number;
  attacker_name: string;
  defender: number;
  defender_name: string;
  start: number;
  end: number | null;
  outcome: "taken" | "fell" | "broken" | "lifted" | null;
  winner: number | null;
  winner_name: string | null;
  progress: number;
  leading: "attacker" | "defender" | null;
  tribute: number | null;
  attack_power: number;
  defence_power: number;
  ships_a: number;
  ships_d: number;
}

export interface BlockadeDetail extends BlockadeSummary {
  history: BlockadeTide[];
  surrender_at: number;
  starve_after: number;
}

export interface Captain {
  id: number;
  name: string;
  npc: boolean;
  party: string;
  islands: number[];
  protected_until: number;
  at_war_with: string[];
  intel_reputation: string;
}

export interface Message {
  tide: number;
  from: number;
  to: number;
  text: string;
  from_name: string;
  to_name: string;
}

export interface Market {
  port: number;
  name: string;
  free_port: boolean;
  goods: {
    resource: string;
    base: string;
    best_bid: string | null;
    best_ask: string | null;
    company_buys?: string;
    company_sells?: string;
    last: string | null;
    you_have?: string;
  }[];
  your_orders?: { id: number; side: string; resource: string; qty: string; price: string; expires_tide: number }[];
  docked?: number[];
}

// eslint-disable-next-line @typescript-eslint/no-explicit-any
export type Order = { type: string } & Record<string, any>;

export interface OrderResult {
  ok: boolean;
  errors: string[];
  pending: Order[];
}

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`/api${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      detail = (await res.json()).detail ?? detail;
    } catch {
      /* not JSON */
    }
    throw new Error(`${res.status}: ${detail}`);
  }
  return (await res.json()) as T;
}

const post = <T>(path: string, body?: unknown) =>
  req<T>(path, { method: "POST", body: body === undefined ? undefined : JSON.stringify(body) });

/** The political record (rules/politics.py). */
export interface Ballot {
  id: number;
  name: string;
  vote: "yes" | "no" | "abstain" | "silent";
  say: string | null;
}

export interface PoliticalAct {
  tide: number;
  type: "vote" | "decree" | "urge" | "answer" | "member";
  party: number;
  faction: string | null;
  by: number;
  by_name: string;
  text: string;
  kind?: string;
  say?: string | null;
  to?: number;
  to_name?: string;
  /** a Monarch's answer: agreed or refused */
  yes?: boolean | number;
  // votes
  proposal?: number;
  opened?: number;
  closes?: number;
  ballots?: Ballot[];
  no?: number;
  need?: number | null;
  passed?: boolean | null;
}

export interface FactionMember {
  id: number;
  name: string;
  npc: boolean;
  archetype: string | null;
  aggression: number | null;
  leader: boolean;
  islands: number;
  thinking: string[];
}

export interface FactionRoster {
  id: number;
  name: string;
  type: "kingdom" | "commonwealth";
  state: string;
  leader: number | null;
  tax: number;
  treasury: number;
  founded: number;
  members: FactionMember[];
  enemies: { party: number; name: string }[];
}

export interface PoliticsView {
  tide: number;
  record: PoliticalAct[];
  open: PoliticalAct[];
  factions: FactionRoster[];
}

export const api = {
  world: () => req<WorldInfo>("/world"),
  map: (pid?: number) => req<WorldMap>(`/map${pid === undefined ? "" : `?player=${pid}`}`),
  rules: () => req<Rules>("/rules"),
  captains: () => req<Captain[]>("/captains"),
  view: (pid: number) => req<PlayerView>(`/players/${pid}/view`),
  dispatch: (pid: number, tide?: number) =>
    req<Dispatch>(`/players/${pid}/dispatch${tide === undefined ? "" : `?tide=${tide}`}`),
  intel: (pid: number) => req<Report[]>(`/players/${pid}/intel`),
  messages: (pid: number) => req<Message[]>(`/players/${pid}/messages`),
  send: (pid: number, to: number, text: string) => post<Message>(`/players/${pid}/messages`, { to, text }),
  preview: (pid: number, order: Order) => post<OrderResult>(`/players/${pid}/orders/preview`, { order }),
  submit: (pid: number, order: Order) => post<OrderResult>(`/players/${pid}/orders`, { order }),
  cancel: (pid: number, index: number) =>
    req<OrderResult>(`/players/${pid}/orders/${index}`, { method: "DELETE" }),
  market: (port: number, pid?: number) =>
    req<Market>(`/ports/${port}/market${pid === undefined ? "" : `?player=${pid}`}`),
  profile: (cid: number, pid?: number) => req<Profile>(`/captains/${cid}${pid === undefined ? "" : `?player=${pid}`}`),
  setBio: (pid: number, text: string) =>
    req<{ bio: string }>(`/players/${pid}/bio`, { method: "PUT", body: JSON.stringify({ text }) }),
  sight: (pid: number) => req<Sight>(`/players/${pid}/sight`),
  prices: (pid: number, resource: string) =>
    req<{ resource: string; ports: PriceRow[] }>(`/players/${pid}/prices?resource=${encodeURIComponent(resource)}`),
  blockades: (pid?: number) => req<BlockadeSummary[]>(`/blockades${pid === undefined ? "" : `?player=${pid}`}`),
  blockade: (id: number, pid?: number) =>
    req<BlockadeDetail>(`/blockades/${id}${pid === undefined ? "" : `?player=${pid}`}`),
  advance: () => post<{ tide: number }>("/dev/advance"),
  /** Watched simulation: resolve Tides without archiving, with bots playing. */
  simulate: (tides = 1) => post<{ tide: number }>(`/dev/advance?tides=${tides}&archive=false&bots=true`),
  observer: () => req<ObserverSummary>("/observer/summary"),
  observerFleets: () => req<ObserverFleet[]>("/observer/fleets"),
  politics: (pid?: number) => req<PoliticsView>(`/politics${pid === undefined ? "" : `?player=${pid}`}`),
  observerTrade: (tides = 50) => req<TradeSummary>(`/observer/trade?tides=${tides}`),
  observerPrices: (resource: string) =>
    req<{ resource: string; ports: PriceRow[] }>(`/observer/prices?resource=${encodeURIComponent(resource)}`),
};

/** A short human description of an order, for the pending list. */
export function describeOrder(o: Order, names: (kind: "island" | "fleet", id: number) => string): string {
  switch (o.type) {
    case "move": {
      const to = (o.to as unknown[])
        .map((w) => (Array.isArray(w) ? `[${w.join(", ")}]` : names("island", (w as { island: number }).island)))
        .join(" → ");
      return `Sail ${names("fleet", o.fleet)} to ${to}`;
    }
    case "build":
      return `Build a ${o.building} on ${names("island", o.island)}`;
    case "upgrade":
      return `Upgrade building #${o.building_id} on ${names("island", o.island)}`;
    case "upgrade_hall":
      return `Upgrade the Hall on ${names("island", o.island)}`;
    case "build_ship":
      return `Build a ${String(o.class).replace(/_/g, " ")} at ${names("island", o.island)}`;
    case "blockade":
      return `Blockade ${names("island", o.island)} (${names("fleet", o.fleet)})`;
    case "load":
    case "unload":
      return `${o.type === "load" ? "Load" : "Unload"} ${Object.entries(o.goods as Record<string, number>)
        .map(([r, q]) => `${q} ${r}`)
        .join(", ")} (${names("fleet", o.fleet)})`;
    case "deposit":
      return `Deposit ${o.amount} gold from ${names("island", o.island)}`;
    case "withdraw":
      return `Withdraw ${o.amount} gold to ${names("island", o.island)}`;
    case "join":
      return `Join faction #${o.faction}`;
    case "cancel_order":
      return `Cancel Exchange order #${o.order}`;
    case "post_order":
      return `${o.side === "buy" ? "Buy" : "Sell"} ${o.qty} ${o.resource} at ${o.price}`;
    default:
      return JSON.stringify(o);
  }
}
