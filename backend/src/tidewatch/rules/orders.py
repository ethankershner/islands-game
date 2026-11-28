"""Order schema and validation (docs/02 2.2, docs/13 13.4).

Orders are plain JSON objects with a ``type``. They are validated when submitted and
re-validated by the engine when they resolve, because the world may have changed.

M1 order types::

    {"type": "build",        "island": 12, "building": "sawmill"}
    {"type": "upgrade",      "island": 12, "building_id": 34}
    {"type": "demolish",     "island": 12, "building_id": 34}
    {"type": "upgrade_hall", "island": 12}
    {"type": "build_ship",   "island": 12, "class": "sloop", "name": "Gull"}
    {"type": "set_priorities", "island": 12, "order": ["food", "raw", "refined"]}
    {"type": "move",   "fleet": 7, "to": [{"island": 15}, [3, -2]]}
    {"type": "load",   "fleet": 7, "goods": {"timber": 50}}
    {"type": "unload", "fleet": 7, "goods": {"timber": 50}}
"""

from __future__ import annotations

from typing import Any

from tidewatch.balance import Balance
from tidewatch.fixed import fp
from tidewatch.hexgrid import Hex
from tidewatch.model import Fleet, World
from tidewatch.rules import construction as con
from tidewatch.rules.movement import can_dock, is_open_sea, plan_route

ORDER_TYPES = (
    "build",
    "upgrade",
    "demolish",
    "upgrade_hall",
    "build_ship",
    "set_priorities",
    "move",
    "load",
    "unload",
)

# Which Tide phase resolves each order type (docs/02 2.4).
ORDER_PHASE = {
    "move": 3,
    "load": 7,
    "unload": 7,
    "set_priorities": 8,
    "build": 9,
    "upgrade": 9,
    "demolish": 9,
    "upgrade_hall": 9,
    "build_ship": 9,
}


class OrderError(ValueError):
    pass


def _int(order: dict[str, Any], key: str) -> int:
    v = order.get(key)
    if isinstance(v, bool) or not isinstance(v, int):
        raise OrderError(f"'{key}' must be an integer")
    return v


def _str(order: dict[str, Any], key: str) -> str:
    v = order.get(key)
    if not isinstance(v, str) or not v:
        raise OrderError(f"'{key}' must be a non-empty string")
    return v


def parse_waypoints(world: World, raw: Any) -> list[Hex]:
    if not isinstance(raw, list) or not raw:
        raise OrderError("'to' must be a non-empty list of waypoints")
    out: list[Hex] = []
    for wp in raw:
        if isinstance(wp, dict) and "island" in wp:
            isl = world.islands.get(wp["island"]) if isinstance(wp["island"], int) else None
            if isl is None:
                raise OrderError(f"no such island {wp['island']!r}")
            out.append(isl.hex)
        elif (
            isinstance(wp, list | tuple)
            and len(wp) == 2
            and all(isinstance(x, int) and not isinstance(x, bool) for x in wp)
        ):
            out.append((wp[0], wp[1]))
        else:
            raise OrderError(f"bad waypoint {wp!r}: use {{'island': id}} or [q, r]")
    return out


def parse_goods(balance: Balance, raw: Any) -> dict[str, int]:
    if not isinstance(raw, dict) or not raw:
        raise OrderError("'goods' must be a non-empty object of resource -> amount")
    goods: dict[str, int] = {}
    for res, amt in raw.items():
        if res not in balance.resources:
            raise OrderError(f"unknown resource '{res}'")
        if isinstance(amt, bool) or not isinstance(amt, int | float) or amt <= 0:
            raise OrderError(f"amount of {res} must be a positive number")
        goods[res] = fp(amt)
    return goods


def _own_fleet(world: World, pid: int, order: dict[str, Any]) -> Fleet:
    fid = _int(order, "fleet")
    fleet = world.fleets.get(fid)
    if fleet is None or fleet.owner != pid:
        raise OrderError(f"fleet {fid} is not yours")
    return fleet


def validate(world: World, balance: Balance, pid: int, order: dict[str, Any]) -> list[str]:
    """Return a list of problems with the order (empty list = valid right now)."""
    try:
        return _validate(world, balance, pid, order)
    except OrderError as exc:
        return [str(exc)]


def _validate(world: World, balance: Balance, pid: int, order: dict[str, Any]) -> list[str]:
    if not isinstance(order, dict):
        raise OrderError("an order must be a JSON object")
    otype = order.get("type")
    if otype not in ORDER_TYPES:
        raise OrderError(f"unknown order type {otype!r}; expected one of {', '.join(ORDER_TYPES)}")
    if pid not in world.players:
        raise OrderError(f"no such player {pid}")

    if otype in ("build", "upgrade", "demolish", "upgrade_hall", "build_ship", "set_priorities"):
        island = world.islands.get(_int(order, "island"))
        errors = con.check_owned_settled(island, pid)
        if errors:
            return errors
        assert island is not None
        if otype == "build":
            return con.check_build(island, _str(order, "building"), balance)
        if otype == "upgrade":
            return con.check_upgrade(island, _int(order, "building_id"), balance)
        if otype == "demolish":
            return con.check_demolish(island, _int(order, "building_id"), balance)
        if otype == "upgrade_hall":
            return con.check_hall_upgrade(island, balance)
        if otype == "build_ship":
            name = order.get("name")
            if name is not None and not isinstance(name, str):
                raise OrderError("'name' must be a string")
            return con.check_ship(island, _str(order, "class"), balance)
        # set_priorities
        prio = order.get("order")
        cats = set(balance.default_worker_priority)
        if not isinstance(prio, list) or not all(isinstance(c, str) for c in prio):
            raise OrderError("'order' must be a list of category names")
        bad = [c for c in prio if c not in cats]
        if bad:
            return [f"unknown categories {bad}; use {sorted(cats)}"]
        if len(set(prio)) != len(prio):
            return ["categories must not repeat"]
        return []

    fleet = _own_fleet(world, pid, order)
    if otype == "move":
        waypoints = parse_waypoints(world, order.get("to"))
        errors: list[str] = []
        for wp in waypoints:
            isl = world.island_at(wp)
            if isl is not None:
                if not can_dock(world, pid, isl):
                    errors.append(
                        f"cannot dock at {isl.name}: you need your own island with a Harbor"
                    )
            elif not is_open_sea(world, wp):
                errors.append(f"{list(wp)} is outside the charted sea (the Storm)")
        if errors:
            return errors
        if plan_route(world, fleet, waypoints) is None:
            return ["no route to that destination"]
        return []

    # load / unload
    parse_goods(balance, order.get("goods"))
    if fleet.docked_island is None:
        return ["the fleet must be docked at one of your islands"]
    island = world.islands[fleet.docked_island]
    if island.owner != pid:
        return ["the fleet must be docked at one of your islands"]
    return []


def normalize(world: World, balance: Balance, order: dict[str, Any]) -> dict[str, Any]:
    """Return a canonical copy of a valid order (stable keys, no extras)."""
    otype = order["type"]
    keep = {
        "build": ("island", "building"),
        "upgrade": ("island", "building_id"),
        "demolish": ("island", "building_id"),
        "upgrade_hall": ("island",),
        "build_ship": ("island", "class", "name"),
        "set_priorities": ("island", "order"),
        "move": ("fleet", "to"),
        "load": ("fleet", "goods"),
        "unload": ("fleet", "goods"),
    }[otype]
    out: dict[str, Any] = {"type": otype}
    for k in keep:
        if k in order and order[k] is not None:
            out[k] = order[k]
    return out
