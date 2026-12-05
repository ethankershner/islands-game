"""World state: plain dataclasses with deterministic JSON serialization.

Quantities of goods and gold are fixed-point integers (see ``tidewatch.fixed``).
Collections are stored in dicts keyed by integer id; serialization always emits
them sorted by id, so the same state always produces byte-identical JSON.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from tidewatch.hexgrid import Hex

SCHEMA_VERSION = 4


@dataclass
class Building:
    id: int
    type: str
    level: int = 1
    workers: int = 0  # assigned during the last production phase

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.id, "type": self.type, "level": self.level, "workers": self.workers}

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> Building:
        return cls(int(d["id"]), str(d["type"]), int(d["level"]), int(d["workers"]))


@dataclass
class Project:
    """An item in an island's build queue or Shipyard queue."""

    kind: str  # build | upgrade | demolish | hall_upgrade | ship
    target: str  # building type or ship class
    building_id: int | None = None  # reserved id (build) or existing building
    level: int = 1  # target level (build/upgrade/hall_upgrade)
    remaining: int = 0
    started: bool = False
    name: str | None = None  # ship name

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "target": self.target,
            "building_id": self.building_id,
            "level": self.level,
            "remaining": self.remaining,
            "started": self.started,
            "name": self.name,
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> Project:
        return cls(
            kind=str(d["kind"]),
            target=str(d["target"]),
            building_id=d["building_id"],
            level=int(d["level"]),
            remaining=int(d["remaining"]),
            started=bool(d["started"]),
            name=d["name"],
        )


@dataclass
class Island:
    id: int
    name: str
    q: int
    r: int
    size: str
    terrain: str
    fertility: int  # fixed-point multiplier
    fishing: int  # fixed-point richness, 0 = no fishing grounds
    deposits: dict[str, int]  # resource -> fixed-point richness
    harbor_quality: str
    owner: int | None = None
    npc_type: str | None = None  # "free_port" for NPC institutions
    is_home: bool = False
    spawn: bool = False  # available as a spawn island
    settled: bool = False
    hall_level: int = 0
    pop: int = 0
    happiness: int = 60
    treasury: int = 0  # fixed-point gold
    storage: dict[str, int] = field(default_factory=dict)
    buildings: dict[int, Building] = field(default_factory=dict)
    build_queue: list[Project] = field(default_factory=list)
    ship_queue: list[Project] = field(default_factory=list)
    priorities: list[str] = field(default_factory=list)  # empty = balance default
    flags: dict[str, int] = field(default_factory=dict)  # e.g. unpaid_upkeep_tide
    soldiers: int = 0
    marines: int = 0  # trained marines waiting on the island to embark
    training: list[dict[str, Any]] = field(default_factory=list)  # unit, count, remaining

    @property
    def hex(self) -> Hex:
        return (self.q, self.r)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "q": self.q,
            "r": self.r,
            "size": self.size,
            "terrain": self.terrain,
            "fertility": self.fertility,
            "fishing": self.fishing,
            "deposits": dict(sorted(self.deposits.items())),
            "harbor_quality": self.harbor_quality,
            "owner": self.owner,
            "npc_type": self.npc_type,
            "is_home": self.is_home,
            "spawn": self.spawn,
            "settled": self.settled,
            "hall_level": self.hall_level,
            "pop": self.pop,
            "happiness": self.happiness,
            "treasury": self.treasury,
            "storage": {k: v for k, v in sorted(self.storage.items()) if v},
            "buildings": [b.to_dict() for _, b in sorted(self.buildings.items())],
            "build_queue": [p.to_dict() for p in self.build_queue],
            "ship_queue": [p.to_dict() for p in self.ship_queue],
            "priorities": list(self.priorities),
            "flags": dict(sorted(self.flags.items())),
            "soldiers": self.soldiers,
            "marines": self.marines,
            "training": [dict(sorted(t.items())) for t in self.training],
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> Island:
        isl = cls(
            id=int(d["id"]),
            name=str(d["name"]),
            q=int(d["q"]),
            r=int(d["r"]),
            size=str(d["size"]),
            terrain=str(d["terrain"]),
            fertility=int(d["fertility"]),
            fishing=int(d["fishing"]),
            deposits={str(k): int(v) for k, v in d["deposits"].items()},
            harbor_quality=str(d["harbor_quality"]),
            owner=d["owner"],
            npc_type=d["npc_type"],
            is_home=bool(d["is_home"]),
            spawn=bool(d["spawn"]),
            settled=bool(d["settled"]),
            hall_level=int(d["hall_level"]),
            pop=int(d["pop"]),
            happiness=int(d["happiness"]),
            treasury=int(d["treasury"]),
            storage={str(k): int(v) for k, v in d["storage"].items()},
            priorities=[str(p) for p in d["priorities"]],
            flags={str(k): int(v) for k, v in d["flags"].items()},
            soldiers=int(d["soldiers"]),
            marines=int(d["marines"]),
            training=[dict(t) for t in d["training"]],
        )
        for bd in d["buildings"]:
            b = Building.from_dict(bd)
            isl.buildings[b.id] = b
        isl.build_queue = [Project.from_dict(p) for p in d["build_queue"]]
        isl.ship_queue = [Project.from_dict(p) for p in d["ship_queue"]]
        return isl


@dataclass
class Ship:
    id: int
    cls: str
    name: str
    hull: int
    crew: int
    veterancy: int = 0  # battles survived, max 3 (docs/06 6.4)
    dismasted: bool = False
    fire: int = 0  # Tides of fire left
    gun_damage: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "cls": self.cls,
            "name": self.name,
            "hull": self.hull,
            "crew": self.crew,
            "veterancy": self.veterancy,
            "dismasted": self.dismasted,
            "fire": self.fire,
            "gun_damage": self.gun_damage,
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> Ship:
        return cls(
            int(d["id"]),
            str(d["cls"]),
            str(d["name"]),
            int(d["hull"]),
            int(d["crew"]),
            int(d["veterancy"]),
            bool(d["dismasted"]),
            int(d["fire"]),
            bool(d["gun_damage"]),
        )


@dataclass
class Fleet:
    id: int
    owner: int
    name: str
    q: int
    r: int
    home_island: int
    docked_island: int | None = None
    path: list[Hex] = field(default_factory=list)  # remaining hexes to enter, in order
    progress: int = 0  # fixed-point fraction of a hex already travelled
    ships: dict[int, Ship] = field(default_factory=dict)
    cargo: dict[str, int] = field(default_factory=dict)  # fleet-wide hold, fixed-point
    # Freight contract cargo, kept apart from the owner's goods: contract id -> goods.
    contract_cargo: dict[int, dict[str, int]] = field(default_factory=dict)
    stance: str = "balanced"  # aggressive | balanced | evasive | run_silent | boarding
    mission: dict[str, Any] | None = None  # e.g. {"type": "raid", "island": 12}
    battle: int | None = None  # ongoing battle id (the fleet cannot move)
    surrender_cargo: bool = False  # give up half the cargo instead of fighting
    marines: int = 0
    colonists: int = 0  # settlers aboard a Settler's Barque

    @property
    def hex(self) -> Hex:
        return (self.q, self.r)

    def cargo_used(self) -> int:
        return sum(self.cargo.values()) + sum(sum(g.values()) for g in self.contract_cargo.values())

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "owner": self.owner,
            "name": self.name,
            "q": self.q,
            "r": self.r,
            "home_island": self.home_island,
            "docked_island": self.docked_island,
            "path": [list(h) for h in self.path],
            "progress": self.progress,
            "ships": [s.to_dict() for _, s in sorted(self.ships.items())],
            "cargo": {k: v for k, v in sorted(self.cargo.items()) if v},
            "contract_cargo": {
                str(cid): dict(sorted(g.items())) for cid, g in sorted(self.contract_cargo.items())
            },
            "stance": self.stance,
            "mission": self.mission,
            "battle": self.battle,
            "surrender_cargo": self.surrender_cargo,
            "marines": self.marines,
            "colonists": self.colonists,
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> Fleet:
        f = cls(
            id=int(d["id"]),
            owner=int(d["owner"]),
            name=str(d["name"]),
            q=int(d["q"]),
            r=int(d["r"]),
            home_island=int(d["home_island"]),
            docked_island=d["docked_island"],
            path=[(int(h[0]), int(h[1])) for h in d["path"]],
            progress=int(d["progress"]),
            cargo={str(k): int(v) for k, v in d["cargo"].items()},
            contract_cargo={
                int(cid): {str(k): int(v) for k, v in g.items()}
                for cid, g in d["contract_cargo"].items()
            },
            stance=str(d["stance"]),
            mission=d["mission"],
            battle=d["battle"],
            surrender_cargo=bool(d["surrender_cargo"]),
            marines=int(d["marines"]),
            colonists=int(d["colonists"]),
        )
        for sd in d["ships"]:
            s = Ship.from_dict(sd)
            f.ships[s.id] = s
        return f


@dataclass
class Player:
    id: int
    name: str
    kind: str  # human | npc | test
    home_island: int | None = None
    bank_gold: int = 0  # fixed-point, held at the Tidewater Bank
    state: str = "active"
    # NPC Captains only: archetype, traits (fixed-point 0..1000) and planner memory.
    npc: dict[str, Any] | None = None
    protected_until: int = 0  # Harbor Charter: cannot be attacked before this Tide
    eliminated_by: int | None = None
    last_respawn_tide: int | None = None
    faction: int | None = None
    fp: int = 0  # Faction Points, fixed-point
    infamy: int = 0  # fixed-point
    left_faction_tide: int | None = None
    last_active_tide: int = 0
    intel_checked: int = 0  # shared reports later checked against the truth
    intel_consistent: int = 0
    # Human captains only: hexes they have charted, as sorted [q, r] pairs (client chart).
    explored: list[list[int]] = field(default_factory=list)
    bio: str = ""  # public, written by the captain (client profile)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "kind": self.kind,
            "home_island": self.home_island,
            "bank_gold": self.bank_gold,
            "state": self.state,
            "npc": self.npc,
            "protected_until": self.protected_until,
            "eliminated_by": self.eliminated_by,
            "last_respawn_tide": self.last_respawn_tide,
            "faction": self.faction,
            "fp": self.fp,
            "infamy": self.infamy,
            "left_faction_tide": self.left_faction_tide,
            "last_active_tide": self.last_active_tide,
            "intel_checked": self.intel_checked,
            "intel_consistent": self.intel_consistent,
            "explored": self.explored,
            "bio": self.bio,
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> Player:
        return cls(
            id=int(d["id"]),
            name=str(d["name"]),
            kind=str(d["kind"]),
            home_island=d["home_island"],
            bank_gold=int(d["bank_gold"]),
            state=str(d["state"]),
            npc=d["npc"],
            protected_until=int(d["protected_until"]),
            eliminated_by=d["eliminated_by"],
            last_respawn_tide=d["last_respawn_tide"],
            faction=d.get("faction"),
            fp=int(d.get("fp", 0)),
            infamy=int(d.get("infamy", 0)),
            left_faction_tide=d.get("left_faction_tide"),
            last_active_tide=int(d.get("last_active_tide", 0)),
            intel_checked=int(d.get("intel_checked", 0)),
            intel_consistent=int(d.get("intel_consistent", 0)),
            explored=[[int(q), int(r)] for q, r in d.get("explored", [])],
            bio=str(d.get("bio", "")),
        )


@dataclass
class MarketOrder:
    """A resting limit order on the Exchange at one port (docs/05 5.1)."""

    id: int
    port: int
    player: int  # 0 = the Mainland Company (never stored; injected each Tide)
    side: str  # buy | sell
    resource: str
    qty: int  # fixed-point units remaining
    price: int  # fixed-point gold per unit
    created_tide: int
    expires_tide: int
    escrow: int = 0  # buy: gold held; sell: goods held (fixed-point)

    def to_dict(self) -> dict[str, Any]:
        return dict(self.__dict__)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> MarketOrder:
        return cls(
            id=int(d["id"]),
            port=int(d["port"]),
            player=int(d["player"]),
            side=str(d["side"]),
            resource=str(d["resource"]),
            qty=int(d["qty"]),
            price=int(d["price"]),
            created_tide=int(d["created_tide"]),
            expires_tide=int(d["expires_tide"]),
            escrow=int(d["escrow"]),
        )


@dataclass
class FreightContract:
    """A hauling job: carry goods from origin to destination for a reward (docs/05 5.2)."""

    id: int
    poster: int
    origin: int
    dest: int
    goods: dict[str, int]  # fixed-point; held in escrow until picked up
    reward: int  # fixed-point gold, escrowed from the poster's bank
    collateral: int  # fixed-point gold the hauler must post
    deadline_tide: int
    created_tide: int
    state: str = "open"  # open | accepted | loaded | delivered | expired | cancelled | late
    hauler: int | None = None
    fleet: int | None = None

    def to_dict(self) -> dict[str, Any]:
        d = dict(self.__dict__)
        d["goods"] = dict(sorted(self.goods.items()))
        return d

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> FreightContract:
        return cls(
            id=int(d["id"]),
            poster=int(d["poster"]),
            origin=int(d["origin"]),
            dest=int(d["dest"]),
            goods={str(k): int(v) for k, v in d["goods"].items()},
            reward=int(d["reward"]),
            collateral=int(d["collateral"]),
            deadline_tide=int(d["deadline_tide"]),
            created_tide=int(d["created_tide"]),
            state=str(d["state"]),
            hauler=d["hauler"],
            fleet=d["fleet"],
        )


@dataclass
class Faction:
    """A faction (docs/08 8.1). Its treasury lives at the Bank."""

    id: int
    name: str
    type: str  # kingdom | commonwealth (company | brotherhood later)
    members: list[int] = field(default_factory=list)
    leader: int | None = None  # Kingdom: the Monarch
    tax_rate: int = 0  # fixed-point
    treasury: int = 0  # fixed-point gold
    founded_tide: int = 0
    state: str = "active"  # forming | active | dissolved
    invites: dict[int, int] = field(default_factory=dict)  # player -> Tide invited
    infamy: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "type": self.type,
            "members": list(self.members),
            "leader": self.leader,
            "tax_rate": self.tax_rate,
            "treasury": self.treasury,
            "founded_tide": self.founded_tide,
            "state": self.state,
            "invites": {str(k): v for k, v in sorted(self.invites.items())},
            "infamy": self.infamy,
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> Faction:
        return cls(
            id=int(d["id"]),
            name=str(d["name"]),
            type=str(d["type"]),
            members=[int(m) for m in d["members"]],
            leader=d["leader"],
            tax_rate=int(d["tax_rate"]),
            treasury=int(d["treasury"]),
            founded_tide=int(d["founded_tide"]),
            state=str(d["state"]),
            invites={int(k): int(v) for k, v in d["invites"].items()},
            infamy=int(d.get("infamy", 0)),
        )


@dataclass
class World:
    seed: int
    radius: int
    balance_version: str
    tide: int = 0
    next_id: int = 1
    seats: int = 0  # NPC Captain seats the world was created with (docs/10 10.0)
    islands: dict[int, Island] = field(default_factory=dict)
    players: dict[int, Player] = field(default_factory=dict)
    fleets: dict[int, Fleet] = field(default_factory=dict)
    pending_orders: dict[int, list[dict[str, Any]]] = field(default_factory=dict)
    # Goods a player keeps at someone else's port (Free Port rental or a foreign market).
    port_storage: dict[tuple[int, int], dict[str, int]] = field(default_factory=dict)
    market_orders: dict[int, MarketOrder] = field(default_factory=dict)
    contracts: dict[int, FreightContract] = field(default_factory=dict)
    # Mainland Company price drift per "port:resource": fixed-point multipliers.
    company_drift: dict[str, int] = field(default_factory=dict)
    # Last trade price per "port:resource" (fixed-point gold per unit) and its Tide.
    last_price: dict[str, list[int]] = field(default_factory=dict)
    # The trade ledger (rules/tradelog.py): per Tide, every Exchange fill summed by port,
    # good, buyer and seller (0 = the Company), and the refined goods each power made.
    trade_log: list[dict[str, Any]] = field(default_factory=list)
    # Wars between players, keyed "low:high" player ids (factions replace players in M4).
    wars: dict[str, dict[str, int]] = field(default_factory=dict)
    war_announcements: list[dict[str, int]] = field(default_factory=list)
    peace_offers: dict[str, int] = field(default_factory=dict)  # "from:to" -> Tide offered
    battles: dict[int, dict[str, Any]] = field(default_factory=dict)  # ongoing battles
    occupations: dict[int, dict[str, int]] = field(default_factory=dict)  # island -> state
    # Blockades, ongoing and recently ended, by id (rules/blockade.py): each keeps a
    # per-Tide record of ships, siege progress and events for the blockade view.
    blockades: dict[int, dict[str, Any]] = field(default_factory=dict)
    chronicle: list[dict[str, Any]] = field(default_factory=list)
    # Pairs of fleets that met without a battle (escape/surrender): "lo:hi" fleet ids -> Tide.
    parleys: dict[str, int] = field(default_factory=dict)
    factions: dict[int, Faction] = field(default_factory=dict)
    # Commonwealth proposals: id -> {faction, kind, payload, by, opens, closes, votes}
    proposals: dict[int, dict[str, Any]] = field(default_factory=dict)
    # The political record (rules/politics.py): decided votes with every member's ballot,
    # Monarchs' decrees, vassals urging war, joins and expulsions. Newest last, capped.
    politics: list[dict[str, Any]] = field(default_factory=list)
    # Treaties: id -> {parties, clauses, proposed_by, tide, state, signed_tide}
    treaties: dict[int, dict[str, Any]] = field(default_factory=dict)
    messages: list[dict[str, Any]] = field(default_factory=list)
    # Intel Ledgers: player -> reports (docs/09). 'forged' and some 'fleet' ids are
    # server-only and are stripped from anything sent to a client.
    intel: dict[int, list[dict[str, Any]]] = field(default_factory=dict)
    _island_by_hex: dict[Hex, int] | None = field(default=None, repr=False, compare=False)

    def new_id(self) -> int:
        nid = self.next_id
        self.next_id += 1
        return nid

    def island_at(self, h: Hex) -> Island | None:
        if self._island_by_hex is None:
            self._island_by_hex = {isl.hex: isl.id for isl in self.islands.values()}
        iid = self._island_by_hex.get(h)
        return self.islands[iid] if iid is not None else None

    def in_bounds(self, h: Hex) -> bool:
        q, r = h
        return (abs(q) + abs(r) + abs(q + r)) // 2 <= self.radius

    def islands_of(self, player_id: int) -> list[Island]:
        return [i for _, i in sorted(self.islands.items()) if i.owner == player_id]

    def fleets_of(self, player_id: int) -> list[Fleet]:
        return [f for _, f in sorted(self.fleets.items()) if f.owner == player_id]

    def free_ports(self) -> list[Island]:
        return [i for _, i in sorted(self.islands.items()) if i.npc_type == "free_port"]

    def storage_at(self, port: Island, player_id: int) -> dict[str, int]:
        """Where a player's goods live at a port: own island storage, or port storage."""
        if port.owner == player_id:
            return port.storage
        return self.port_storage.setdefault((port.id, player_id), {})

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": SCHEMA_VERSION,
            "seed": self.seed,
            "radius": self.radius,
            "balance_version": self.balance_version,
            "tide": self.tide,
            "next_id": self.next_id,
            "seats": self.seats,
            "islands": [i.to_dict() for _, i in sorted(self.islands.items())],
            "players": [p.to_dict() for _, p in sorted(self.players.items())],
            "fleets": [f.to_dict() for _, f in sorted(self.fleets.items())],
            "pending_orders": {
                str(pid): orders for pid, orders in sorted(self.pending_orders.items()) if orders
            },
            "port_storage": [
                {"port": port, "player": pid, "goods": {k: v for k, v in sorted(g.items()) if v}}
                for (port, pid), g in sorted(self.port_storage.items())
                if any(g.values())
            ],
            "market_orders": [o.to_dict() for _, o in sorted(self.market_orders.items())],
            "contracts": [c.to_dict() for _, c in sorted(self.contracts.items())],
            "company_drift": dict(sorted(self.company_drift.items())),
            "last_price": dict(sorted(self.last_price.items())),
            "trade_log": list(self.trade_log),
            "wars": dict(sorted(self.wars.items())),
            "war_announcements": list(self.war_announcements),
            "peace_offers": dict(sorted(self.peace_offers.items())),
            "battles": {str(k): v for k, v in sorted(self.battles.items())},
            "occupations": {str(k): v for k, v in sorted(self.occupations.items())},
            "blockades": {str(k): v for k, v in sorted(self.blockades.items())},
            "chronicle": list(self.chronicle),
            "parleys": dict(sorted(self.parleys.items())),
            "factions": [f.to_dict() for _, f in sorted(self.factions.items())],
            "proposals": {str(k): v for k, v in sorted(self.proposals.items())},
            "politics": list(self.politics),
            "treaties": {str(k): v for k, v in sorted(self.treaties.items())},
            "messages": list(self.messages),
            "intel": {str(k): v for k, v in sorted(self.intel.items())},
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> World:
        if int(d.get("schema", 0)) != SCHEMA_VERSION:
            raise ValueError(f"unsupported world schema {d.get('schema')}")
        w = cls(
            seed=int(d["seed"]),
            radius=int(d["radius"]),
            balance_version=str(d["balance_version"]),
            tide=int(d["tide"]),
            next_id=int(d["next_id"]),
            seats=int(d["seats"]),
        )
        for idict in d["islands"]:
            isl = Island.from_dict(idict)
            w.islands[isl.id] = isl
        for pdict in d["players"]:
            p = Player.from_dict(pdict)
            w.players[p.id] = p
        for fdict in d["fleets"]:
            f = Fleet.from_dict(fdict)
            w.fleets[f.id] = f
        w.pending_orders = {int(k): list(v) for k, v in d["pending_orders"].items()}
        for ps in d["port_storage"]:
            w.port_storage[(int(ps["port"]), int(ps["player"]))] = {
                str(k): int(v) for k, v in ps["goods"].items()
            }
        for od in d["market_orders"]:
            o = MarketOrder.from_dict(od)
            w.market_orders[o.id] = o
        for cd in d["contracts"]:
            c = FreightContract.from_dict(cd)
            w.contracts[c.id] = c
        w.company_drift = {str(k): int(v) for k, v in d["company_drift"].items()}
        w.last_price = {str(k): [int(x) for x in v] for k, v in d["last_price"].items()}
        w.trade_log = list(d.get("trade_log", []))
        w.wars = {str(k): {str(a): int(b) for a, b in v.items()} for k, v in d["wars"].items()}
        w.war_announcements = [
            {str(a): int(b) for a, b in x.items()} for x in d["war_announcements"]
        ]
        w.peace_offers = {str(k): int(v) for k, v in d["peace_offers"].items()}
        w.battles = {int(k): v for k, v in d["battles"].items()}
        w.occupations = {
            int(k): {str(a): int(b) for a, b in v.items()} for k, v in d["occupations"].items()
        }
        w.blockades = {int(k): v for k, v in d.get("blockades", {}).items()}
        w.chronicle = list(d["chronicle"])
        w.parleys = {str(k): int(v) for k, v in d.get("parleys", {}).items()}
        for fd in d.get("factions", []):
            fac = Faction.from_dict(fd)
            w.factions[fac.id] = fac
        w.proposals = {int(k): v for k, v in d.get("proposals", {}).items()}
        w.politics = list(d.get("politics", []))
        w.treaties = {int(k): v for k, v in d.get("treaties", {}).items()}
        w.messages = list(d.get("messages", []))
        w.intel = {int(k): list(v) for k, v in d.get("intel", {}).items()}
        return w

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), sort_keys=True, indent=1, ensure_ascii=False) + "\n"

    @classmethod
    def from_json(cls, text: str) -> World:
        return cls.from_dict(json.loads(text))
