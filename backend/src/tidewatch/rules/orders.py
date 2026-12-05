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

Factions and diplomacy (M4). A *party* is a faction, or a player in no faction.
``target``/``to`` may name a player or a faction; it means that player's party::

    {"type": "found_faction", "faction_type": "kingdom", "name": "Saltreach"}
    {"type": "invite", "player": 41}                 # Monarch, or any Commonwealth member
    {"type": "join", "faction": 300}                 # needs an invite
    {"type": "leave"}
    {"type": "kick", "player": 41}                   # faction action
    {"type": "set_tax", "rate": 0.15}                # faction action
    {"type": "faction_transfer", "to": 41, "amount": 100}   # treasury -> a member (action)
    {"type": "propose", "action": {...any faction action order...}, "say": "Why"}   # Commonwealth
    {"type": "vote", "proposal": 77, "yes": true, "say": "A remark for the record"}
    {"type": "vote", "proposal": 77, "yes": null}   # abstain (on the record)
    {"type": "favor", "fp": 20}                      # cash in FP for treasury gold
    {"type": "propose_treaty", "to": 300,
     "clauses": {"nap": 20, "alliance": true, "mutual_defense": true, "peace": true,
                 "tribute": {"amount": 10, "payer": "me", "tides": 10}}}
    {"type": "propose_treaty", "to": 300, "clauses": {"protection": {"protector": "them"},
     "tribute": {"amount": 5, "payer": "me", "tides": 20}}}      # a protection contract
    {"type": "accept_treaty", "treaty": 88}
    {"type": "break_treaty", "treaty": 88}

Faction actions (declare_war, offer_peace, propose/accept/break_treaty, set_tax, kick,
faction_transfer) are taken by an independent for themselves, by a Kingdom's Monarch for
the Kingdom, and by a Commonwealth only through a passed ``propose``.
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
    "found_faction",
    "invite",
    "join",
    "leave",
    "kick",
    "set_tax",
    "faction_transfer",
    "propose",
    "vote",
    "propose_treaty",
    "accept_treaty",
    "break_treaty",
    "favor",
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
    "found_faction": 2,
    "invite": 2,
    "join": 2,
    "leave": 2,
    "kick": 2,
    "set_tax": 2,
    "faction_transfer": 2,
    "propose": 2,
    "vote": 2,
    "propose_treaty": 1,
    "accept_treaty": 1,
    "break_treaty": 1,
    "favor": 11,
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
FACTION_ACTIONS = (
    "declare_war",
    "offer_peace",
    "propose_treaty",
    "accept_treaty",
    "break_treaty",
    "set_tax",
    "kick",
    "faction_transfer",
)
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


def validate(
    world: World, balance: Balance, pid: int, order: dict[str, Any], as_party: bool = False
) -> list[str]:
    """Return a list of problems with the order (empty list = valid right now).

    ``as_party`` skips the "may you act for your party" check; it is used for proposals
    that a Commonwealth has voted through.
    """
    try:
        if order.get("type") in FACTION_ACTIONS and not as_party:
            from tidewatch.rules.factions import can_act_for_party

            ok, why = can_act_for_party(world, pid)
            if not ok:
                return [why]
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
    if otype == "favor":
        from tidewatch.rules.factions import faction_of

        if faction_of(world, pid) is None:
            return ["you are not in a faction"]
        amount = _amount(order, "fp")
        if player.fp < amount:
            return [f"you have only {player.fp / 1000:.0f} FP"]
        return []
    if otype in (
        "found_faction",
        "invite",
        "join",
        "leave",
        "kick",
        "set_tax",
        "faction_transfer",
        "propose",
        "vote",
        "propose_treaty",
        "accept_treaty",
        "break_treaty",
    ):
        return _validate_faction(world, balance, pid, order, otype)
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


def _target_party(world: World, pid: int, raw: Any) -> int:
    from tidewatch.rules.diplomacy import party_members, party_of

    if isinstance(raw, bool) or not isinstance(raw, int):
        raise OrderError("the target must be a player or faction id")
    party = party_of(world, raw)
    if not party_members(world, party):
        raise OrderError(f"no such captain or faction {raw}")
    if party == party_of(world, pid):
        raise OrderError("that is your own side")
    return party


def _validate_diplomacy(world: World, pid: int, order: dict[str, Any], otype: str) -> list[str]:
    from tidewatch.rules.diplomacy import announced, at_war, party_name, party_protected

    target = _target_party(world, pid, order.get("target"))
    name = party_name(world, target)
    if otype == "declare_war":
        if at_war(world, pid, target) or announced(world, pid, target):
            return [f"you are already at war with {name}"]
        if party_protected(world, target):
            return [f"{name} is under a Harbor Charter"]
        return []
    if not at_war(world, pid, target):
        return [f"you are not at war with {name}"]
    return []


def _validate_faction(
    world: World, balance: Balance, pid: int, order: dict[str, Any], otype: str
) -> list[str]:
    from tidewatch.rules import diplomacy as dip
    from tidewatch.rules.factions import faction_of

    player = world.players[pid]
    fac = faction_of(world, pid)
    types = balance.factions["types"]
    if otype == "found_faction":
        ftype = _str(order, "faction_type")
        if ftype not in types:
            return [f"faction_type must be one of {', '.join(types)}"]
        name = _str(order, "name")
        if len(name) > 40:
            return ["name is too long (40 characters max)"]
        if any(
            f.name.lower() == name.lower() and f.state != "dissolved"
            for f in world.factions.values()
        ):
            return [f"a faction called {name} already exists"]
        if fac is not None:
            return ["leave your faction first"]
        if dip.enemy_parties(world, pid):
            return ["make peace before founding a faction"]
        cost = fp(types[ftype]["founding_cost"])
        if player.bank_gold < cost:
            return [f"founding a {ftype} costs {cost // 1000} gold (Bank)"]
        return []
    if otype == "join":
        target = world.factions.get(_int(order, "faction"))
        if target is None or target.state == "dissolved":
            return ["no such faction"]
        if fac is not None:
            return ["leave your current faction first"]
        if pid not in target.invites:
            return [f"you need an invitation to join {target.name}"]
        cooldown = int(balance.factions["join_cooldown"])
        if (
            player.left_faction_tide is not None
            and world.tide - player.left_faction_tide < cooldown
        ):
            return [f"you left a faction recently; wait {cooldown} Tides"]
        if dip.enemy_parties(world, pid):
            return ["make peace before joining a faction"]
        return []
    if otype == "vote":
        pr = world.proposals.get(_int(order, "proposal"))
        if pr is None or fac is None or int(pr["faction"]) != fac.id:
            return ["no such proposal in your faction"]
        if order.get("yes") is not None and not isinstance(order.get("yes"), bool):
            raise OrderError("'yes' must be true, false, or null to abstain")
        _say(order)
        return []
    if fac is None and otype in (
        "invite",
        "leave",
        "kick",
        "set_tax",
        "faction_transfer",
        "propose",
    ):
        return ["you are not in a faction"]
    if otype == "leave":
        return []
    if otype == "invite":
        assert fac is not None
        target = _int(order, "player")
        tp = world.players.get(target)
        if tp is None or tp.state not in ("active", "idle"):
            return ["no such captain"]
        if tp.faction is not None:
            return [f"{tp.name} is already in a faction"]
        if fac.type == "kingdom" and fac.leader != pid:
            return [f"only the Monarch of {fac.name} can invite"]
        return []
    if otype == "propose":
        assert fac is not None
        if fac.type != "commonwealth" or fac.state != "active":
            return ["only an established Commonwealth votes on proposals"]
        _say(order)
        action = order.get("action")
        if not isinstance(action, dict) or action.get("type") not in FACTION_ACTIONS:
            return [f"the action must be one of {', '.join(FACTION_ACTIONS)}"]
        return validate(world, balance, pid, action, as_party=True)
    if otype == "kick":
        assert fac is not None
        target = _int(order, "player")
        if target not in fac.members or target == pid:
            return ["that captain is not a (different) member"]
        return []
    if otype == "set_tax":
        assert fac is not None
        rate = order.get("rate")
        if isinstance(rate, bool) or not isinstance(rate, int | float):
            raise OrderError("'rate' must be a number like 0.15")
        if not 0 <= fp(rate) <= fp(types[fac.type]["max_tax"]):
            return [f"tax must be between 0 and {types[fac.type]['max_tax']}"]
        return []
    if otype == "faction_transfer":
        assert fac is not None
        to = _int(order, "to")
        if to not in fac.members:
            return ["you can only pay faction members from the treasury"]
        if fac.treasury < _amount(order, "amount"):
            return ["not enough gold in the treasury"]
        return []
    mine = dip.party_of(world, pid)
    if otype == "propose_treaty":
        to = _target_party(world, pid, order.get("to"))
        clauses = order.get("clauses")
        if not isinstance(clauses, dict) or not clauses:
            raise OrderError("'clauses' must be an object")
        allowed = {
            "peace",
            "nap",
            "alliance",
            "mutual_defense",
            "tribute",
            "protection",
            "duration",
        }
        bad = set(clauses) - allowed
        if bad:
            return [f"unknown clauses {sorted(bad)}; use {sorted(allowed)}"]
        max_d = int(balance.factions["treaties"]["max_duration"])
        if "nap" in clauses and not (
            isinstance(clauses["nap"], int) and 1 <= clauses["nap"] <= max_d
        ):
            return [f"'nap' is a number of Tides, 1 to {max_d}"]
        if clauses.get("peace") and not dip.parties_at_war(world, mine, to):
            return ["a peace clause needs a war to end"]
        if (
            (clauses.get("alliance") or clauses.get("nap"))
            and dip.parties_at_war(world, mine, to)
            and not clauses.get("peace")
        ):
            return ["you are at war: include 'peace': true"]
        if "protection" in clauses:
            pr = clauses["protection"]
            if not isinstance(pr, dict) or pr.get("protector") not in ("me", "them"):
                return ["protection needs {'protector': 'me' or 'them'}"]
            protected = to if pr["protector"] == "me" else mine
            if dip.is_faction(world, protected):
                return ["only independent captains can be protected"]
            if "duration" not in clauses and "tribute" not in clauses:
                return ["a protection contract needs a 'duration' or a 'tribute'"]
        if "duration" in clauses and not (
            isinstance(clauses["duration"], int) and 1 <= clauses["duration"] <= max_d
        ):
            return [f"'duration' must be 1 to {max_d} Tides"]
        if "tribute" in clauses:
            tr = clauses["tribute"]
            if not isinstance(tr, dict) or tr.get("payer") not in ("me", "them"):
                return ["tribute needs 'amount', 'payer' ('me' or 'them') and 'tides'"]
            if not (isinstance(tr.get("tides"), int) and 1 <= tr["tides"] <= max_d):
                return [f"tribute 'tides' must be 1 to {max_d}"]
            _amount(tr, "amount")
        return []
    t = world.treaties.get(_int(order, "treaty"))
    if t is None or mine not in t["parties"]:
        return ["no such treaty involving you"]
    if otype == "accept_treaty":
        if t["state"] != "proposed" or int(t["proposed_by"]) == mine:
            return ["that treaty is not waiting for your acceptance"]
        return []
    if t["state"] != "active":
        return ["that treaty is not in force"]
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
    if island.flags.get("blockade_tides", 0) > 0:
        from tidewatch.rules.blockade import blockaders
        from tidewatch.rules.diplomacy import party_of

        ships = blockaders(world, island)
        if ships and not any(party_of(world, f.owner) == party_of(world, pid) for f in ships):
            return [f"{island.name} is blockaded: no goods move through its harbour"]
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
    "found_faction": ("faction_type", "name"),
    "invite": ("player",),
    "join": ("faction",),
    "leave": (),
    "kick": ("player",),
    "set_tax": ("rate",),
    "faction_transfer": ("to", "amount"),
    "propose": ("action", "say"),
    "vote": ("proposal", "yes", "say"),
    "propose_treaty": ("to", "clauses"),
    "accept_treaty": ("treaty",),
    "break_treaty": ("treaty",),
    "favor": ("fp",),
}


SAY_MAX = 140


def _say(order: dict[str, Any]) -> None:
    """A vote or proposal may carry a short remark for the record ("say")."""
    say = order.get("say")
    if say is not None and (not isinstance(say, str) or len(say) > SAY_MAX):
        raise OrderError(f"'say' must be text of at most {SAY_MAX} characters")


def normalize(world: World, balance: Balance, order: dict[str, Any]) -> dict[str, Any]:
    """Return a canonical copy of a valid order (stable keys, no extras)."""
    otype = order["type"]
    out: dict[str, Any] = {"type": otype}
    for k in _KEEP[otype]:
        if k in order and order[k] is not None:
            out[k] = order[k]
    return out
