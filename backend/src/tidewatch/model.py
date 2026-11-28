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

SCHEMA_VERSION = 1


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

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "cls": self.cls,
            "name": self.name,
            "hull": self.hull,
            "crew": self.crew,
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> Ship:
        return cls(int(d["id"]), str(d["cls"]), str(d["name"]), int(d["hull"]), int(d["crew"]))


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

    @property
    def hex(self) -> Hex:
        return (self.q, self.r)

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
    bank_gold: int = 0  # fixed-point; the Bank itself arrives in M2
    state: str = "active"

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "kind": self.kind,
            "home_island": self.home_island,
            "bank_gold": self.bank_gold,
            "state": self.state,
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
        )


@dataclass
class World:
    seed: int
    radius: int
    balance_version: str
    tide: int = 0
    next_id: int = 1
    islands: dict[int, Island] = field(default_factory=dict)
    players: dict[int, Player] = field(default_factory=dict)
    fleets: dict[int, Fleet] = field(default_factory=dict)
    pending_orders: dict[int, list[dict[str, Any]]] = field(default_factory=dict)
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

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": SCHEMA_VERSION,
            "seed": self.seed,
            "radius": self.radius,
            "balance_version": self.balance_version,
            "tide": self.tide,
            "next_id": self.next_id,
            "islands": [i.to_dict() for _, i in sorted(self.islands.items())],
            "players": [p.to_dict() for _, p in sorted(self.players.items())],
            "fleets": [f.to_dict() for _, f in sorted(self.fleets.items())],
            "pending_orders": {
                str(pid): orders for pid, orders in sorted(self.pending_orders.items()) if orders
            },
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
        return w

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), sort_keys=True, indent=1, ensure_ascii=False) + "\n"

    @classmethod
    def from_json(cls, text: str) -> World:
        return cls.from_dict(json.loads(text))
