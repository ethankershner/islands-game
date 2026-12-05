"""Load balance data (YAML) into typed, fixed-point structures.

Balance files live in ``data/balance/`` at the repository root. Numbers are written
in human units there and converted to fixed-point here, once.
"""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from tidewatch.fixed import fp

GOLD = "gold"

_FILES = (
    "resources",
    "islands",
    "buildings",
    "ships",
    "population",
    "worldgen",
    "start",
    "market",
    "npc",
    "combat",
    "factions",
    "intel",
)


def default_balance_dir() -> Path:
    env = os.environ.get("TIDEWATCH_BALANCE")
    if env:
        return Path(env)
    # backend/src/tidewatch/balance.py -> repo root is parents[3]
    return Path(__file__).resolve().parents[3] / "data" / "balance"


def _fp_map(raw: dict[str, Any] | None) -> dict[str, int]:
    return {str(k): fp(v) for k, v in (raw or {}).items()}


def _level_map_int(raw: dict[Any, Any] | None) -> dict[int, int]:
    return {int(k): int(v) for k, v in (raw or {}).items()}


def _level_map_fp(raw: dict[Any, Any] | None) -> dict[int, int]:
    return {int(k): fp(v) for k, v in (raw or {}).items()}


@dataclass(frozen=True)
class SizeDef:
    slots: int
    base_housing: int
    occupation_threshold: int


@dataclass(frozen=True)
class UpgradeDef:
    cost_mult: int  # whole multiplier
    extra_cost: dict[str, int]  # fixed-point
    workers_mult: int  # fixed-point
    output_mult: int  # fixed-point
    hall_level: int


@dataclass(frozen=True)
class GatherDef:
    resource: str
    base: int  # fixed-point per Tide
    source: str  # fertility | fishing | deposit


@dataclass(frozen=True)
class ProcessDef:
    inputs: dict[str, int]  # fixed-point per batch
    outputs: dict[str, int]


@dataclass(frozen=True)
class BuildingDef:
    name: str
    category: str
    workers: int
    cost: dict[str, int]  # fixed-point, includes "gold"
    build_time: int
    gather: GatherDef | None = None
    process: ProcessDef | None = None
    housing: dict[int, int] = field(default_factory=dict)
    docks: dict[int, int] = field(default_factory=dict)
    storage: dict[int, int] = field(default_factory=dict)  # fixed-point per resource
    commerce_mult: int | None = None  # fixed-point
    requires_building: str | None = None
    ship_build_speed: dict[int, int] = field(default_factory=dict)  # fixed-point


@dataclass(frozen=True)
class HallUpgradeDef:
    cost: dict[str, int]
    build_time: int
    governance_bonus: int
    slot_bonus: int = 0


@dataclass(frozen=True)
class ShipDef:
    name: str
    speed: int  # fixed-point hexes per Tide
    hull: int
    guns: int
    cargo: int  # whole units
    marines: int
    colonists: int
    signature: int  # fixed-point
    sight_range: int
    sight_quality: int
    crew: int
    shipyard_level: int
    cost: dict[str, int]  # fixed-point, includes gold
    build_time: int
    upkeep: int  # fixed-point gold per Tide
    requires_faction: str | None = None
    bombard: int = 0  # extra fire against forts and towns in a blockade (mortars)
    role: str = ""  # a one-line description for the shipwright


@dataclass(frozen=True)
class Balance:
    version: str
    raw_resources: tuple[str, ...]
    refined_resources: tuple[str, ...]
    base_value: dict[str, int]
    sizes: dict[str, SizeDef]
    terrain_defense: dict[str, int]
    hall_storage: int
    hall_upgrades: dict[int, HallUpgradeDef]
    governance_base_capacity: int
    governance_production_penalty: int
    governance_happiness_penalty: int
    upgrade_levels: dict[int, UpgradeDef]
    upkeep_per_level: int
    demolish_refund: int
    demolish_time: int
    max_queue: int
    default_worker_priority: tuple[str, ...]
    buildings: dict[str, BuildingDef]
    recipe_order: tuple[str, ...]
    ships: dict[str, ShipDef]
    substeps: int
    min_crew_speed_factor: int
    min_crew_to_sail: int
    population: dict[str, Any]
    worldgen: dict[str, Any]
    start: dict[str, Any]
    market: dict[str, Any]
    npc: dict[str, Any]
    combat: dict[str, Any]
    factions: dict[str, Any]
    intel: dict[str, Any]

    def m(self, section: str, key: str) -> int:
        """A market.yaml value as fixed-point."""
        return fp(self.market[section][key])

    def c(self, section: str, key: str) -> int:
        """A combat.yaml value as fixed-point."""
        return fp(self.combat[section][key])

    @property
    def resources(self) -> tuple[str, ...]:
        return self.raw_resources + self.refined_resources

    def max_level(self) -> int:
        return max([1, *self.upgrade_levels])


def _hash_dir(data: dict[str, str]) -> str:
    h = hashlib.sha256()
    for name in sorted(data):
        h.update(name.encode())
        h.update(b"\0")
        h.update(data[name].replace("\r\n", "\n").encode())
        h.update(b"\0")
    return h.hexdigest()[:12]


def load_balance(directory: Path | str | None = None) -> Balance:
    base = Path(directory) if directory else default_balance_dir()
    texts = {name: (base / f"{name}.yaml").read_text(encoding="utf-8") for name in _FILES}
    data: dict[str, dict[str, Any]] = {name: yaml.safe_load(t) or {} for name, t in texts.items()}

    res = data["resources"]
    isl = data["islands"]
    bld = data["buildings"]
    shp = data["ships"]

    sizes = {
        k: SizeDef(int(v["slots"]), int(v["base_housing"]), int(v["occupation_threshold"]))
        for k, v in isl["sizes"].items()
    }
    hall_upgrades = {
        int(k): HallUpgradeDef(
            _fp_map(v["cost"]),
            int(v["build_time"]),
            int(v["governance_bonus"]),
            int(v.get("slot_bonus", 0)),
        )
        for k, v in isl["governors_hall"]["upgrades"].items()
    }
    upgrade_levels = {
        int(k): UpgradeDef(
            cost_mult=int(v["cost_mult"]),
            extra_cost=_fp_map(v.get("extra_cost")),
            workers_mult=fp(v["workers_mult"]),
            output_mult=fp(v["output_mult"]),
            hall_level=int(v["hall_level"]),
        )
        for k, v in bld["upgrade_levels"].items()
    }

    buildings: dict[str, BuildingDef] = {}
    recipe_order: list[str] = []
    for name, v in bld["buildings"].items():
        gather = None
        if "gather" in v:
            g = v["gather"]
            gather = GatherDef(str(g["resource"]), fp(g["base"]), str(g["source"]))
        process = None
        if "process" in v:
            p = v["process"]
            process = ProcessDef(_fp_map(p["inputs"]), _fp_map(p["outputs"]))
            recipe_order.append(name)
        buildings[name] = BuildingDef(
            name=name,
            category=str(v["category"]),
            workers=int(v["workers"]),
            cost=_fp_map(v["cost"]),
            build_time=int(v["build_time"]),
            gather=gather,
            process=process,
            housing=_level_map_int(v.get("housing")),
            docks=_level_map_int(v.get("docks")),
            storage=_level_map_fp(v.get("storage")),
            commerce_mult=fp(v["commerce_mult"]) if "commerce_mult" in v else None,
            requires_building=v.get("requires_building"),
            ship_build_speed=_level_map_fp(v.get("ship_build_speed")),
        )

    ships: dict[str, ShipDef] = {}
    for name, v in shp["ships"].items():
        ships[name] = ShipDef(
            name=name,
            speed=fp(v["speed"]),
            hull=int(v["hull"]),
            guns=int(v["guns"]),
            cargo=int(v["cargo"]),
            marines=int(v.get("marines", 0)),
            colonists=int(v.get("colonists", 0)),
            signature=fp(v["signature"]),
            sight_range=int(v["sight"]["range"]),
            sight_quality=int(v["sight"]["quality"]),
            crew=int(v["crew"]),
            shipyard_level=int(v["shipyard_level"]),
            cost=_fp_map(v["cost"]),
            build_time=int(v["build_time"]),
            upkeep=fp(v["upkeep"]),
            requires_faction=v.get("requires_faction"),
            bombard=int(v.get("bombard", 0)),
            role=str(v.get("role", "")),
        )
    mv = shp["movement"]

    return Balance(
        version=_hash_dir(texts),
        raw_resources=tuple(res["raw"]),
        refined_resources=tuple(res["refined"]),
        base_value=_fp_map(res["base_value"]),
        sizes=sizes,
        terrain_defense=_fp_map(isl["terrain_defense"]),
        hall_storage=fp(isl["storage"]["hall_base"]),
        hall_upgrades=hall_upgrades,
        governance_base_capacity=int(isl["governance"]["base_capacity"]),
        governance_production_penalty=fp(isl["governance"]["production_penalty_per_extra_island"]),
        governance_happiness_penalty=int(isl["governance"]["happiness_penalty_per_extra_island"]),
        upgrade_levels=upgrade_levels,
        upkeep_per_level=fp(bld["upkeep_per_level"]),
        demolish_refund=fp(bld["demolish_refund"]),
        demolish_time=int(bld["demolish_time"]),
        max_queue=int(bld["max_queue"]),
        default_worker_priority=tuple(bld["default_worker_priority"]),
        buildings=buildings,
        recipe_order=tuple(recipe_order),
        ships=ships,
        substeps=int(mv["substeps"]),
        min_crew_speed_factor=fp(mv["min_crew_speed_factor"]),
        min_crew_to_sail=fp(mv["min_crew_to_sail"]),
        population=data["population"],
        worldgen=data["worldgen"],
        start=data["start"],
        market=data["market"],
        npc=data["npc"],
        combat=data["combat"],
        factions=data["factions"],
        intel=data["intel"],
    )
