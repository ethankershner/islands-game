"""Order schema and validation (docs/02 2.2, docs/13 13.4).

Orders are plain JSON objects with a ``type``. They are validated when submitted and
re-validated by the engine when they resolve, because the world may have changed.
Amounts of goods and gold are given in whole or decimal units (e.g. ``12.5``).

Order types::

    {"type": "build",        "island": 12, "building": "sawmill"}
    {"type": "upgrade",      "island": 12, "building_id": 34}
    {"type": "demolish",     "island": 12, "building_id": 34}
    {"type": "upgrade_hall", "island": 12}
    {"type": "build_ship",   "island": 12, "class": "sloop", "name": "Gull"}
    {"type": "set_priorities", "island": 12, "order": ["food", "raw", "refined"]}
    {"type": "move",   "fleet": 7, "to": [{"island": 15}, [3, -2]]}
    {"type": "load",   "fleet": 7, "goods": {"timber": 50}}
    {"type": "unload", "fleet": 7, "goods": {"timber": 50}}
    {"type": "deposit",  "island": 12, "amount": 200}
    {"type": "withdraw", "island": 12, "amount": 200}
    {"type": "transfer", "to": 41, "amount": 100}
    {"type": "post_order", "port": 3, "side": "sell", "resource": "iron", "qty": 50, "price": 16}
    {"type": "cancel_order", "order": 88}
    {"type": "post_freight", "origin": 3, "dest": 12, "goods": {"ore": 100},
     "reward": 40, "deadline": 8}                       # optional "collateral"
    {"type": "accept_freight", "contract": 90, "fleet": 7}
    {"type": "cancel_freight", "contract": 90}
    {"type": "declare_war", "target": 41}
    {"type": "offer_peace", "target": 41}
    {"type": "fleet_options", "fleet": 7, "stance": "aggressive", "surrender_cargo": false}
    {"type": "raid",     "fleet": 7, "island": 12}      # also "occupy", "blockade"
    {"type": "patrol",   "fleet": 7, "center": [3, -2], "radius": 3}   # also "plunder"
    {"type": "cancel_mission", "fleet": 7}
    {"type": "train",     "island": 12, "unit": "soldier", "count": 10}   # or "marine"
    {"type": "embark",    "fleet": 7, "count": 20}          # marines, at your own island
    {"type": "disembark", "fleet": 7, "count": 20}
    {"type": "embark",    "fleet": 7, "count": 40, "unit": "colonists"}   # Settler's Barque
    {"type": "colonize",  "fleet": 7, "island": 55}
    {"type": "respawn"}                                   # after losing your last island
    {"type": "merge", "fleet": 8, "into": 7}              # both docked at the same port
    {"type": "split", "fleet": 7, "ships": [101, 102]}    # those ships form a new fleet
"""

from __future__ import annotations

from typing import Any

from tidewatch.balance import Balance
from tidewatch.fixed import fp, mul
from tidewatch.hexgrid import Hex
from tidewatch.model import Fleet, Island, World
from tidewatch.rules import construction as con
from tidewatch.rules.buildings import has_building
from tidewatch.rules.market import sellable_at
from tidewatch.rules.movement import can_dock, is_open_sea, is_trading_port, plan_route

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
    "deposit",
    "withdraw",
    "transfer",
    "post_order",
    "cancel_order",
    "post_freight",
    "accept_freight",
    "cancel_freight",
    "declare_war",
    "offer_peace",
    "fleet_options",
    "raid",
    "occupy",
    "blockade",
    "patrol",
    "plunder",
    "cancel_mission",
    "train",
    "embark",
    "disembark",
    "colonize",
    "respawn",
    "merge",
    "split",
)

# Which Tide phase resolves each order type (docs/02 2.4).
ORDER_PHASE = {
    "move": 3,
    "load": 7,
    "unload": 7,
    "post_freight": 7,
    "accept_freight": 7,
    "cancel_freight": 7,
    "declare_war": 1,
    "offer_peace": 1,
    "fleet_options": 3,
    "raid": 3,
    "occupy": 3,
    "blockade": 3,
    "patrol": 3,
    "plunder": 3,
    "cancel_mission": 3,
    "train": 9,
    "embark": 7,
    "disembark": 7,
    "colonize": 3,
    "respawn": 13,
    "merge": 7,
    "split": 7,
    "post_order": 7,
    "cancel_order": 7,
    "set_priorities": 8,
    "build": 9,
    "upgrade": 9,
    "demolish": 9,
    "upgrade_hall": 9,
    "build_ship": 9,
    "deposit": 11,
    "withdraw": 11,
    "transfer": 11,
}

ISLAND_ORDERS = ("build", "upgrade", "demolish", "upgrade_hall", "build_ship", "set_priorities")
MISSION_ORDERS = (
    "raid",
    "occupy",
    "blockade",
    "patrol",
    "plunder",
    "cancel_mission",
    "colonize",
)
STANCES = ("aggressive", "balanced", "evasive", "run_silent", "boarding")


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


def _amount(order: dict[str, Any], key: str) -> int:
    v = order.get(key)
    if isinstance(v, bool) or not isinstance(v, int | float) or v <= 0:
        raise OrderError(f"'{key}' must be a positive number")
    return fp(v)


def _island(world: World, order: dict[str, Any], key: str) -> Island:
    iid = _int(order, key)
    isl = world.islands.get(iid)
    if isl is None:
        raise OrderError(f"no such island {iid}")
    return isl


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


def is_storage_port(island: Island, pid: int) -> bool:
    """Can this player keep goods here? Own island with a Harbor, or any trading port."""
    if island.owner == pid:
        return island.settled and has_building(island, "harbor")
    return is_trading_port(island)


def market_port_ok(island: Island) -> bool:
    """Can Exchange orders be posted at this port?"""
    return is_trading_port(island)


def cargo_capacity(fleet: Fleet, balance: Balance) -> int:
    return sum(fp(balance.ships[s.cls].cargo) for s in fleet.ships.values())


def bank_fee(amount: int, balance: Balance, kind: str) -> int:
    return mul(amount, balance.m("bank", f"{kind}_fee"))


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
    player = world.players.get(pid)
    if player is None:
        raise OrderError(f"no such player {pid}")

    if otype in ISLAND_ORDERS:
        return _validate_island_order(world, balance, pid, order, otype)
    if otype == "train":
        island = _island(world, order, "island")
        errors = con.check_owned_settled(island, pid)
        if errors:
            return errors
        if not has_building(island, "barracks"):
            return [f"{island.name} needs a Barracks to train troops"]
        unit = _str(order, "unit")
        if unit not in ("soldier", "marine"):
            return ["'unit' must be 'soldier' or 'marine'"]
        count = _int(order, "count")
        if not 1 <= count <= 500:
            return ["'count' must be 1 to 500"]
        if island.storage.get("arms", 0) < fp(count):
            return [f"training {count} {unit}s needs {count} Arms on {island.name}"]
        if island.pop - 5 < count:
            return [f"{island.name} doesn't have {count} people to spare"]
        return []
    if otype in ("embark", "disembark"):
        fleet = _own_fleet(world, pid, order)
        count = _int(order, "count")
        if count <= 0:
            return ["'count' must be positive"]
        isl = world.islands.get(fleet.docked_island) if fleet.docked_island else None
        if isl is None or isl.owner != pid:
            return ["the fleet must be docked at one of your islands"]
        if otype == "embark" and order.get("unit", "marines") == "colonists":
            cap = sum(balance.ships[s.cls].colonists for s in fleet.ships.values())
            if fleet.colonists + count > cap:
                return [f"{fleet.name} has room for {cap - fleet.colonists} colonists"]
            if isl.pop - 5 < count:
                return [f"{isl.name} can't spare {count} people"]
            return []
        if order.get("unit", "marines") not in ("marines", "colonists"):
            return ["'unit' must be 'marines' or 'colonists'"]
        if otype == "embark":
            if isl.marines < count:
                return [f"{isl.name} has only {isl.marines} marines ready"]
            cap = sum(balance.ships[s.cls].marines for s in fleet.ships.values())
            if fleet.marines + count > cap:
                return [f"{fleet.name} can carry only {cap - fleet.marines} more marines"]
        elif fleet.marines < count:
            return [f"{fleet.name} carries only {fleet.marines} marines"]
        return []
    if otype in ("merge", "split"):
        fleet = _own_fleet(world, pid, order)
        if fleet.battle is not None:
            return ["the fleet is locked in battle"]
        if fleet.docked_island is None:
            return ["fleets can only merge or split in port"]
        if otype == "merge":
            other = world.fleets.get(_int(order, "into"))
            if other is None or other.owner != pid or other.id == fleet.id:
                return ["'into' must be another of your fleets"]
            if other.docked_island != fleet.docked_island or other.battle is not None:
                return ["both fleets must be docked at the same port"]
            if len(fleet.ships) + len(other.ships) > 20:
                return ["a fleet can have at most 20 ships"]
            return []
        ids = order.get("ships")
        if not isinstance(ids, list) or not ids or not all(isinstance(i, int) for i in ids):
            raise OrderError("'ships' must be a list of ship ids")
        if any(i not in fleet.ships for i in ids) or len(set(ids)) != len(ids):
            return ["those ships are not all in this fleet"]
        if len(ids) >= len(fleet.ships):
            return ["leave at least one ship in the original fleet"]
        return []
    if otype == "respawn":
        if player.state != "eliminated":
            return ["only a captain who has lost every island can respawn"]
        return []
    if otype in ("declare_war", "offer_peace"):
        return _validate_diplomacy(world, pid, order, otype)
    if otype == "fleet_options" or otype in MISSION_ORDERS:
        return _validate_military(world, balance, pid, order, otype)
    if otype in ("move", "load", "unload"):
        return _validate_fleet_order(world, balance, pid, order, otype)

    if otype in ("deposit", "withdraw"):
        island = _island(world, order, "island")
        errors = con.check_owned_settled(island, pid)
        if errors:
            return errors
        if not (has_building(island, "counting_house") or has_building(island, "harbor")):
            return [f"{island.name} needs a Harbor (courier) or a Counting House to reach the Bank"]
        amount = _amount(order, "amount")
        if otype == "deposit" and island.treasury < amount:
            return [f"{island.name} has only {island.treasury / 1000:.1f} gold in its treasury"]
        if otype == "withdraw":
            rate = "withdraw_fee" if has_building(island, "counting_house") else "courier_fee"
            if player.bank_gold < amount + mul(amount, balance.m("bank", rate)):
                return ["not enough gold in the Bank (including the fee)"]
        return []

    if otype == "transfer":
        to = _int(order, "to")
        if to not in world.players or to == pid:
            return [f"cannot transfer to player {to}"]
        amount = _amount(order, "amount")
        if player.bank_gold < amount + bank_fee(amount, balance, "transfer"):
            return ["not enough gold in the Bank (including the 0.5% fee)"]
        return []

    if otype == "post_order":
        port = _island(world, order, "port")
        if not market_port_ok(port):
            return [f"{port.name} has no Exchange (needs a Free Port, or a Harbor and Market)"]
        side = _str(order, "side")
        if side not in ("buy", "sell"):
            return ["'side' must be 'buy' or 'sell'"]
        res = _str(order, "resource")
        if res not in balance.resources:
            return [f"unknown resource '{res}'"]
        qty = _amount(order, "qty")
        price = _amount(order, "price")
        if side == "sell":
            have = sellable_at(world, port, pid, res)
            if have < qty:
                return [f"you have only {have / 1000:.1f} {res} at {port.name}"]
        elif player.bank_gold < mul(qty, price):
            return ["not enough gold in the Bank to cover the order"]
        return []

    if otype == "cancel_order":
        o = world.market_orders.get(_int(order, "order"))
        if o is None or o.player != pid:
            return ["no such order of yours"]
        return []

    if otype == "post_freight":
        origin = _island(world, order, "origin")
        dest = _island(world, order, "dest")
        if origin.id == dest.id:
            return ["origin and destination must differ"]
        errors = []
        for isl in (origin, dest):
            if not is_storage_port(isl, pid):
                errors.append(f"you cannot keep goods at {isl.name}")
        if errors:
            return errors
        goods = parse_goods(balance, order.get("goods"))
        store = world.storage_at(origin, pid)
        for res, amt in goods.items():
            if store.get(res, 0) < amt:
                errors.append(f"not enough {res} at {origin.name}")
        reward = _amount(order, "reward")
        if player.bank_gold < reward:
            errors.append("not enough gold in the Bank for the reward")
        deadline = _int(order, "deadline")
        if not 1 <= deadline <= int(balance.market["freight"]["max_deadline"]):
            errors.append("deadline must be between 1 and the maximum number of Tides")
        if "collateral" in order and order["collateral"] is not None:
            c = order["collateral"]
            if isinstance(c, bool) or not isinstance(c, int | float) or c < 0:
                errors.append("'collateral' must be zero or a positive number")
        return errors

    if otype == "accept_freight":
        c = world.contracts.get(_int(order, "contract"))
        if c is None or c.state != "open":
            return ["that contract is not open"]
        if c.poster == pid:
            return ["you cannot haul your own contract"]
        fleet = _own_fleet(world, pid, order)
        if player.bank_gold < c.collateral:
            return ["not enough gold in the Bank for the collateral"]
        if cargo_capacity(fleet, balance) - fleet.cargo_used() < sum(c.goods.values()):
            return [f"{fleet.name} does not have room for the cargo"]
        return []

    # cancel_freight
    c = world.contracts.get(_int(order, "contract"))
    if c is None or c.poster != pid:
        return ["no such contract of yours"]
    if c.state != "open":
        return ["only contracts nobody has accepted can be cancelled"]
    return []


def _validate_island_order(
    world: World, balance: Balance, pid: int, order: dict[str, Any], otype: str
) -> list[str]:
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


def _validate_diplomacy(world: World, pid: int, order: dict[str, Any], otype: str) -> list[str]:
    from tidewatch.rules.diplomacy import announced, at_war, is_protected

    target = _int(order, "target")
    other = world.players.get(target)
    if other is None or target == pid or other.state in ("departed",):
        return [f"no such captain {target}"]
    if otype == "declare_war":
        if at_war(world, pid, target) or announced(world, pid, target):
            return [f"you are already at war with {other.name}"]
        if is_protected(world, target):
            return [f"{other.name} is under a Harbor Charter until Tide {other.protected_until}"]
        return []
    if not at_war(world, pid, target):
        return [f"you are not at war with {other.name}"]
    return []


def _validate_military(
    world: World, balance: Balance, pid: int, order: dict[str, Any], otype: str
) -> list[str]:
    from tidewatch.rules.diplomacy import at_war

    fleet = _own_fleet(world, pid, order)
    if otype == "fleet_options":
        stance = order.get("stance")
        if stance is not None and stance not in STANCES:
            return [f"stance must be one of {', '.join(STANCES)}"]
        sc = order.get("surrender_cargo")
        if sc is not None and not isinstance(sc, bool):
            return ["'surrender_cargo' must be true or false"]
        if stance is None and sc is None:
            return ["give a 'stance' and/or 'surrender_cargo'"]
        return []
    if otype == "cancel_mission":
        return [] if fleet.mission else ["the fleet has no mission"]
    if fleet.battle is not None:
        return ["the fleet is locked in battle"]
    if otype == "colonize":
        from tidewatch.rules.conquest import colonize_problems

        isl = _island(world, order, "island")
        problems = colonize_problems(world, balance, pid, fleet, isl)
        if problems:
            return problems
        if plan_route(world, fleet, [isl.hex]) is None:
            return ["no route to that island"]
        return []
    if otype in ("raid", "occupy", "blockade"):
        isl = _island(world, order, "island")
        if not isl.settled or isl.owner is None:
            return [f"{isl.name} has no owner to attack"]
        if isl.owner == pid:
            return [f"{isl.name} is your own island"]
        if not at_war(world, pid, isl.owner):
            return [f"you are not at war with {world.players[isl.owner].name}"]
        if otype in ("raid", "occupy") and fleet.marines <= 0:
            return ["the fleet carries no marines (embark some first)"]
        need = int(balance.combat["occupation"]["min_marines"])
        if otype == "occupy" and fleet.marines < need:
            return [f"occupying needs at least {need} marines aboard"]
        if plan_route(world, fleet, [isl.hex]) is None:
            return ["no route to that island"]
        return []
    # patrol / plunder
    center = order.get("center")
    if (
        not isinstance(center, list)
        or len(center) != 2
        or not all(isinstance(x, int) and not isinstance(x, bool) for x in center)
    ):
        raise OrderError("'center' must be [q, r]")
    radius = order.get("radius", 3)
    if isinstance(radius, bool) or not isinstance(radius, int) or not 0 <= radius <= 3:
        return ["'radius' must be 0 to 3"]
    if not is_open_sea(world, (center[0], center[1])):
        return ["the patrol centre must be open sea"]
    if plan_route(world, fleet, [(center[0], center[1])]) is None:
        return ["no route to the patrol area"]
    return []


def _validate_fleet_order(
    world: World, balance: Balance, pid: int, order: dict[str, Any], otype: str
) -> list[str]:
    fleet = _own_fleet(world, pid, order)
    if otype == "move":
        if fleet.battle is not None:
            return ["the fleet is locked in battle"]
        waypoints = parse_waypoints(world, order.get("to"))
        errors: list[str] = []
        for wp in waypoints:
            isl = world.island_at(wp)
            if isl is not None:
                if not can_dock(world, pid, isl):
                    errors.append(
                        f"cannot dock at {isl.name}: it needs a Harbor (or be a Free Port)"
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
        return ["the fleet must be docked at a port"]
    island = world.islands[fleet.docked_island]
    if not is_storage_port(island, pid):
        return [f"you cannot keep goods at {island.name}"]
    return []


_KEEP = {
    "build": ("island", "building"),
    "upgrade": ("island", "building_id"),
    "demolish": ("island", "building_id"),
    "upgrade_hall": ("island",),
    "build_ship": ("island", "class", "name"),
    "set_priorities": ("island", "order"),
    "move": ("fleet", "to"),
    "load": ("fleet", "goods"),
    "unload": ("fleet", "goods"),
    "deposit": ("island", "amount"),
    "withdraw": ("island", "amount"),
    "transfer": ("to", "amount"),
    "post_order": ("port", "side", "resource", "qty", "price"),
    "cancel_order": ("order",),
    "post_freight": ("origin", "dest", "goods", "reward", "collateral", "deadline"),
    "accept_freight": ("contract", "fleet"),
    "cancel_freight": ("contract",),
    "declare_war": ("target",),
    "offer_peace": ("target",),
    "fleet_options": ("fleet", "stance", "surrender_cargo"),
    "raid": ("fleet", "island"),
    "occupy": ("fleet", "island"),
    "blockade": ("fleet", "island"),
    "patrol": ("fleet", "center", "radius"),
    "plunder": ("fleet", "center", "radius"),
    "cancel_mission": ("fleet",),
    "train": ("island", "unit", "count"),
    "embark": ("fleet", "count", "unit"),
    "disembark": ("fleet", "count"),
    "colonize": ("fleet", "island"),
    "respawn": (),
    "merge": ("fleet", "into"),
    "split": ("fleet", "ships"),
}


def normalize(world: World, balance: Balance, order: dict[str, Any]) -> dict[str, Any]:
    """Return a canonical copy of a valid order (stable keys, no extras)."""
    otype = order["type"]
    out: dict[str, Any] = {"type": otype}
    for k in _KEEP[otype]:
        if k in order and order[k] is not None:
            out[k] = order[k]
    return out
