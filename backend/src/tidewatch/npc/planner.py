"""NPC Captain planner: rules-based, deterministic utility scoring (docs/10 10.0).

Each Tide, before orders lock, every NPC Captain looks at what it can legitimately see
and submits ordinary orders through the normal validation. M2 covers the economy:

- Construction: score candidate buildings by need (food, housing, deposits, refining,
  storage, Bank access, markets) and build the best one it can afford. Missing
  materials become "wants".
- Banking: deposit surplus treasury gold once it has a Counting House.
- Trade: a merchant ship runs trips to the nearest Free Port: sell surplus, buy wants,
  come home. Each step is a separate Tide because movement (phase 3) happens before
  cargo (phase 7).
- Freight: Builders whose ship is busy buy at a Free Port and post a freight contract
  home. Traders accept nearby contracts and haul them.

Vigor (fewer NPC ambitions as humans arrive) scales construction and trade appetite.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from tidewatch.balance import GOLD, Balance
from tidewatch.fixed import Q, fp, mul, scale_int
from tidewatch.hexgrid import distance
from tidewatch.model import Fleet, Island, Player, World
from tidewatch.npc.seating import vigor
from tidewatch.rules import orders as ords
from tidewatch.rules.buildings import (
    bank_for,
    can_pay,
    has_building,
    housing_cap,
    level_cost,
    slots_total,
    slots_used,
    storage_cap,
)
from tidewatch.rules.market import company_prices, sellable_at

CONSTRUCTION_GOODS = ("timber", "stone", "planks", "iron", "tools", "fiber", "canvas", "resin")


@dataclass
class Npc:
    world: World
    balance: Balance
    player: Player
    home: Island
    archetype: str
    traits: dict[str, int]
    memory: dict[str, Any]
    vigor: int
    orders: list[dict[str, Any]] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)

    @property
    def pid(self) -> int:
        return self.player.id

    def cfg(self, key: str) -> Any:
        return self.balance.npc["planner"][key]

    def submit(self, order: dict[str, Any], why: str) -> bool:
        errors = ords.validate(self.world, self.balance, self.pid, order)
        if errors:
            self.reasons.append(f"skipped {order['type']}: {'; '.join(errors)}")
            return False
        self.orders.append(ords.normalize(self.world, self.balance, order))
        self.reasons.append(why)
        return True


def _units(x: int) -> float:
    return x / Q


def _merchant(world: World, pid: int) -> Fleet | None:
    for f in world.fleets_of(pid):
        if any(s.cls == "merchantman" for s in f.ships.values()):
            return f
    return None


def _nearest_free_port(world: World, home: Island) -> Island | None:
    ports = world.free_ports()
    if not ports:
        return None
    return min(ports, key=lambda p: (distance(p.hex, home.hex), p.id))


def food_demand(world: World, balance: Balance, island: Island) -> int:
    per = fp(balance.population["food_per_pop"])
    crew_per = fp(balance.population["crew_food_per_head"])
    crew = sum(
        s.crew
        for f in world.fleets.values()
        if f.home_island == island.id
        for s in f.ships.values()
    )
    return island.pop * per + crew * crew_per


def food_production_estimate(island: Island, balance: Balance) -> int:
    total = 0
    for b in island.buildings.values():
        g = balance.buildings[b.type].gather
        if g is None or g.resource != "food":
            continue
        mult = Q if b.level <= 1 else balance.upgrade_levels[b.level].output_mult
        src = island.fertility if g.source == "fertility" else island.fishing
        total += mul(mul(g.base, mult), src)
    return total


# --- construction ------------------------------------------------------------------


def _count(island: Island, btype: str) -> int:
    built = sum(1 for b in island.buildings.values() if b.type == btype)
    queued = sum(1 for p in island.build_queue if p.kind == "build" and p.target == btype)
    return built + queued


def _candidates(
    n: Npc, island: Island | None = None
) -> list[tuple[int, dict[str, Any], dict[str, int], str]]:
    """(score, order, cost, reason) for each building idea on an island (home by default)."""
    w, b = n.world, n.balance
    home = island or n.home
    out: list[tuple[int, dict[str, Any], dict[str, int], str]] = []
    free = slots_total(home, b) - slots_used(home)

    def add_build(btype: str, score: int, why: str) -> None:
        if free <= 0:
            return
        cost = level_cost(b.buildings[btype], 1, b)
        out.append((score, {"type": "build", "island": home.id, "building": btype}, cost, why))

    demand = food_demand(w, b, home)
    produce = food_production_estimate(home, b)
    if produce - demand < mul(demand, fp(0.15)):
        if home.fertility >= fp(0.6):
            add_build("farm", 100, "food is tight: build a farm")
        if home.fishing > 0:
            add_build("fishery", 95, "food is tight: build a fishery")
    cap = housing_cap(home, b)
    if home.pop >= cap - 4 and produce - demand >= mul(demand, fp(0.1)):
        add_build("housing", 80, "population is near the housing cap")

    gatherers = {
        "timber": "lumber_camp",
        "stone": "quarry",
        "ore": "mine",
        "fiber": "hemp_field",
        "resin": "resin_tapper",
        "spice": "spice_grove",
    }
    for res, btype in gatherers.items():
        rich = home.deposits.get(res, 0)
        if rich and _count(home, btype) == 0:
            value = mul(b.base_value[res], rich) // Q
            score = 76 if res == "ore" else 50 + min(30, value * 2)  # ore: the iron trade
            add_build(btype, score, f"exploit the {res} deposit")

    # Refine what the island makes, or what piles up in its stores (timber and ore come
    # from deposits, the start stock and trade). Planks and tools gate every Hall upgrade,
    # Shipyard and Settler's Barque: without a Workshop, NPCs stalled for 150 Tides
    # buying tools ten at a time (watched simulation, seed 77).
    stock = home.storage
    if _count(home, "sawmill") == 0 and (
        has_building(home, "lumber_camp") or stock.get("timber", 0) >= fp(150)
    ):
        add_build("sawmill", 60, "turn timber into planks")
    if has_building(home, "hemp_field") and _count(home, "weavery") == 0:
        add_build("weavery", 45, "turn fiber into canvas")
    # Refining specialists (trade assessment 2026-12-05: in 200 Tides nobody built a
    # smelter, workshop, armory or foundry; every tool came from the Company). An ore
    # island smelts, then makes tools, or casts cannon if warlike (see _specialty), buying
    # the timber, planks and iron it lacks (see _input_wants).
    smelts = has_building(home, "smelter")
    craft = _specialty(n)
    if _count(home, "smelter") == 0 and (
        has_building(home, "mine") or stock.get("ore", 0) >= fp(150)
    ):
        add_build("smelter", 70 if home.deposits.get("ore") else 50, "turn ore into iron")
    if _count(home, "workshop") == 0 and (
        (smelts and craft == "workshop") or stock.get("iron", 0) >= fp(20)
    ):
        add_build(
            "workshop",
            78 if smelts else 66,
            "make tools (Hall upgrades, shipyards and ships need them)",
        )
    if _count(home, "foundry") == 0 and smelts:
        if craft == "foundry":
            add_build("foundry", 78, "cast cannon for our warships, and to sell")
        elif has_building(home, "workshop"):
            add_build("foundry", 52, "cast cannon for warships (to sell)")
    if _count(home, "armory") == 0 and smelts and has_building(home, "workshop"):
        add_build("armory", 46, "make arms for soldiers and marines")
    if _count(home, "counting_house") == 0 and home.treasury > fp(300):
        add_build("counting_house", 72, "reach the Bank (trade gold lives there)")
    cap_goods = storage_cap(home, b)
    if _count(home, "warehouse") == 0 and any(
        v > mul(cap_goods, fp(0.7)) for v in home.storage.values()
    ):
        add_build("warehouse", 65, "storage is nearly full")
    if _count(home, "market") == 0 and home.pop >= 55:
        add_build("market", 55, "more commerce and a trading port")

    # Hall upgrade once the island is full.
    if (
        free <= 0
        and home.hall_level + 1 in b.hall_upgrades
        and not any(p.kind == "hall_upgrade" for p in home.build_queue)
    ):
        cost = dict(b.hall_upgrades[home.hall_level + 1].cost)
        out.append(
            (
                75,
                {"type": "upgrade_hall", "island": home.id},
                cost,
                "island is full: upgrade the Hall",
            )
        )

    # Upgrades of producers once the Hall allows it.
    if home.hall_level >= 2:
        for _, bld in sorted(home.buildings.items()):
            if bld.level >= home.hall_level or bld.type not in (
                "farm",
                "fishery",
                "lumber_camp",
                "quarry",
                "mine",
                "hemp_field",
                "sawmill",
                "housing",
            ):
                continue
            cost = level_cost(b.buildings[bld.type], bld.level + 1, b)
            out.append(
                (
                    40,
                    {"type": "upgrade", "island": home.id, "building_id": bld.id},
                    cost,
                    f"upgrade {bld.type} to L{bld.level + 1}",
                )
            )
    return out


# What a full island with a smelter gives up to fit its specialty: a toolmaker or gun
# founder is worth more than a second farm's worth of stone or a hemp field (trade
# assessment 2026-12-05).
SPECIALTY_ROOM = (
    "market",
    "warehouse",
    "watchtower",
    "resin_tapper",
    "hemp_field",
    "weavery",
    "quarry",
)
SPECIALTIES = {
    "workshop": "build a Workshop: our iron makes tools",
    "foundry": "build a Foundry: our iron casts cannon",
}


def _specialty(n: Npc) -> str:
    """What a smelting island makes of its iron. A Hall L1 island has room for one of a
    Workshop or a Foundry: warlike captains cast cannon for their warships, the rest make
    tools, and each buys what the other makes."""
    from tidewatch.npc.military import WARLIKE

    return "foundry" if n.archetype in WARLIKE else "workshop"


def _room_for_specialty(n: Npc) -> bool:
    """A smelting island's next building is its specialty (a Workshop or a Foundry):
    built as soon as it can pay, with a plot kept for it until then, and a full island
    first clears a low-value building. True when nothing else should be built."""
    home, b = n.home, n.balance
    craft = _specialty(n)
    if not has_building(home, "smelter") or any(has_building(home, t) for t in SPECIALTIES):
        return False
    free = slots_total(home, b) - slots_used(home)
    if free > 0:
        cost = level_cost(b.buildings[craft], 1, b)
        if can_pay(home, cost, bank_for(home, n.player)):
            from tidewatch.rules.diplomacy import enemies_of

            hungry = food_production_estimate(home, b) < mul(
                food_demand(n.world, b, home), fp(1.1)
            )
            at_war = bool(enemies_of(n.world, n.pid))
            if free > 1 or hungry or (at_war and not has_building(home, "barracks")):
                return False  # room to spare, a farm first, or at war a Barracks first
            # Hold the plot for it (a farm took it while iron came in, seed 77) and buy
            # what's missing.
            n.memory["wants"] = {
                r: q - home.storage.get(r, 0)
                for r, q in cost.items()
                if r != GOLD and q > home.storage.get(r, 0)
            }
            n.reasons.append(f"keep a plot for a {craft.title()}: buying its materials")
            return True
        return n.submit(
            {"type": "build", "island": home.id, "building": craft}, SPECIALTIES[craft]
        )
    for btype in SPECIALTY_ROOM:
        victim = next((x for _, x in sorted(home.buildings.items()) if x.type == btype), None)
        if victim is not None:
            return n.submit(
                {"type": "demolish", "island": home.id, "building_id": victim.id},
                f"demolish the {btype} to make room for a {craft.title()}",
            )
    return False


FOOD_BUILDINGS = ("farm", "fishery")


def _hurry(n: Npc, wants: dict[str, int]) -> None:
    """A hungry island buys what its farm or fishery lacks first, at the Company's price:
    a warlord raided down to its barracks bid for timber at 95% and climbing, and starved
    for 13 Tides waiting for 20 timber (seed 42, Tide 48)."""
    home = n.home
    if food_production_estimate(home, n.balance) >= food_demand(n.world, n.balance, home):
        return
    n.memory["first"] = sorted(set(n.memory.get("first", [])) | set(wants))
    n.memory["urgent"] = sorted(set(n.memory.get("urgent", [])) | set(wants))


def _food_wants(n: Npc) -> None:
    """An island eating more than it grows, with less than ``food_reserve_tides`` of food
    left, buys ``food_import_tides`` of the shortfall, urgently: a raid that burns the farm
    and fishery leaves the island nothing to eat until a new farm's timber arrives."""
    home, b = n.home, n.balance
    demand = food_demand(n.world, b, home)
    short = demand - food_production_estimate(home, b)
    have = home.storage.get("food", 0)
    if short <= 0 or have >= demand * int(n.cfg("food_reserve_tides")):
        return
    need = short * int(n.cfg("food_import_tides")) - have
    if need < Q:
        return
    wants = n.memory.setdefault("wants", {})
    wants["food"] = max(int(wants.get("food", 0)), need)
    n.memory["first"] = sorted(set(n.memory.get("first", [])) | {"food"})
    n.memory["urgent"] = sorted(set(n.memory.get("urgent", [])) | {"food"})
    n.reasons.append("want food: the island is going hungry")


def _feed_queue(n: Npc) -> None:
    """A project waiting in the queue keeps wanting what it lacks: a farm queued when the
    goods were there sat unstarted for 140 Tides, and nothing else got built (seed 77)."""
    from tidewatch.rules.construction import project_cost

    home, b = n.home, n.balance
    p = home.build_queue[0]
    if p.started:
        return
    cost = project_cost(p, home, b)
    bank = bank_for(home, n.player)
    missing = can_pay(home, cost, bank)
    wants = n.memory.setdefault("wants", {})
    for r in missing:
        if r != GOLD and cost[r] > home.storage.get(r, 0):
            wants[r] = max(int(wants.get(r, 0)), cost[r] - home.storage.get(r, 0))
    if GOLD in missing and bank is None and n.player.bank_gold > cost[GOLD]:
        short = cost[GOLD] - home.treasury
        n.submit(
            {"type": "withdraw", "island": home.id, "amount": short // Q + 20},
            f"bring gold home from the Bank for the {p.target}",
        )
    if missing:
        n.reasons.append(f"want {', '.join(sorted(missing))} for the queued {p.target}")
    if p.target in FOOD_BUILDINGS:
        _hurry(n, wants)


def plan_construction(n: Npc) -> None:
    from tidewatch.npc import military

    n.memory["wants"] = {}
    n.memory["first"] = []
    n.memory["urgent"] = []
    if n.home.build_queue:
        _feed_queue(n)
        return
    if _room_for_specialty(n):
        return
    from tidewatch.npc import colonize

    econ_mult = fp(1.2) if n.archetype == "builder" else fp(0.9)
    war_mult = fp(1.5) if n.archetype in military.WARLIKE else fp(1.0)
    scored = []
    groups = (
        (_candidates(n), econ_mult),
        (military.candidates(n), war_mult),
        (colonize.candidates(n), econ_mult),
    )
    for group, mult in groups:
        for score, order, cost, why in group:
            s = mul(mul(fp(score), mult), max(n.vigor, fp(0.5)))
            scored.append((s, order, cost, why))
    scored.sort(key=lambda t: (-t[0], str(t[1])))
    bank = bank_for(n.home, n.player)
    for _, order, cost, why in scored:
        if ords.validate(n.world, n.balance, n.pid, order):
            continue
        missing = can_pay(n.home, cost, bank)
        if not missing:
            n.submit(order, why)
            return
        # Remember what we lack for the best idea we can't afford yet; keep looking for
        # something cheaper only if the shortfall is gold (we can't buy our way out).
        wants = {
            r: cost[r] - n.home.storage.get(r, 0)
            for r in missing
            if r != GOLD and cost[r] > n.home.storage.get(r, 0)
        }
        if wants:
            n.memory["wants"] = wants
            n.reasons.append(f"want {', '.join(sorted(wants))} for: {why}")
            if order.get("building") in FOOD_BUILDINGS:
                _hurry(n, wants)
            return


REFINERIES = ("sawmill", "weavery", "smelter", "workshop", "armory", "foundry")


# Refineries worth feeding from the market. A sawmill or weavery runs on the island's own
# timber or fiber: bought at the Company's price, 20 timber cost more than 10 planks fetch.
FED = ("smelter", "workshop", "armory", "foundry")


def _input_wants(n: Npc) -> None:
    """Keep a few Tides of inputs for the island's iron-chain refineries: what's short is
    wanted, so it isn't sold and the merchant bids for it at the Free Port."""
    b, home = n.balance, n.home
    tides = int(n.cfg("input_stock_tides"))
    need: dict[str, int] = {}
    for _, bld in sorted(home.buildings.items()):
        if bld.type not in FED:
            continue
        process = b.buildings[bld.type].process
        for res, q in (process.inputs if process is not None else {}).items():
            need[res] = need.get(res, 0) + q * tides
    wants = n.memory.setdefault("wants", {})
    for res, q in sorted(need.items()):
        have = home.storage.get(res, 0)
        if have < q // 2:
            wants[res] = max(int(wants.get(res, 0)), q - have)
            n.reasons.append(f"want {res} for the refineries")


def plan_colony_construction(n: Npc) -> None:
    """Grow each colony too: the best economic building it can pay for itself.

    Colonies pay from their own treasury and stores (or the Bank, with a Counting House
    there). They don't post wants: the trade loop serves the home island.
    """
    b = n.balance
    econ_mult = fp(1.2) if n.archetype == "builder" else fp(0.9)
    for isl in n.world.islands_of(n.pid):
        if isl.id == n.home.id or not isl.settled or isl.build_queue:
            continue
        bank = bank_for(isl, n.player)
        scored = sorted(
            ((mul(fp(s), econ_mult), o, c, why) for s, o, c, why in _candidates(n, isl)),
            key=lambda t: (-t[0], str(t[1])),
        )
        for _, order, cost, why in scored:
            if ords.validate(n.world, b, n.pid, order):
                continue
            if not can_pay(isl, cost, bank):
                n.submit(order, f"{isl.name}: {why}")
                break


# --- banking ----------------------------------------------------------------------


def plan_bank(n: Npc) -> None:
    keep = fp(n.cfg("bank_keep_treasury"))
    if not has_building(n.home, "counting_house"):
        # Without a Counting House, use the (pricier) courier only when trade money runs low.
        if n.player.bank_gold < fp(200) and n.home.treasury > keep + fp(200):
            amount = (n.home.treasury - keep) // Q
            n.submit(
                {"type": "deposit", "island": n.home.id, "amount": amount},
                "send gold to the Bank by courier",
            )
        return
    if n.home.treasury > keep + fp(100):
        amount = (n.home.treasury - keep) // Q
        n.submit(
            {"type": "deposit", "island": n.home.id, "amount": amount}, "bank surplus treasury gold"
        )


# --- trade ------------------------------------------------------------------------


def _surplus(n: Npc) -> dict[str, int]:
    """Goods at home above what the NPC wants to keep, in whole-unit fixed-point."""
    b, home = n.balance, n.home
    reserve_tides = int(n.cfg("food_reserve_tides"))
    keep_goods = fp(n.cfg("goods_reserve"))
    cap = storage_cap(home, b)
    frac = fp(n.cfg("sell_surplus_fraction"))
    if n.archetype == "trader":
        frac = mul(frac, fp(0.8))
    # What our own refineries make is for sale, past a small reserve: a toolmaker that
    # kept half its warehouse in tools sold none (trade assessment 2026-12-05).
    made: set[str] = set()
    for _, bld in sorted(home.buildings.items()):
        process = b.buildings[bld.type].process
        if bld.type in REFINERIES and bld.type != "sawmill" and process is not None:
            made |= set(process.outputs)
    out: dict[str, int] = {}
    for res, have in sorted(home.storage.items()):
        if have <= 0:
            continue
        if res == "food":
            keep = food_demand(n.world, b, home) * reserve_tides
        elif res in n.memory.get("wants", {}):
            continue
        elif res in made:
            keep = fp(n.cfg("made_goods_reserve"))
        elif res in CONSTRUCTION_GOODS:
            keep = max(keep_goods, mul(cap, frac))
        else:
            keep = mul(cap, mul(frac, fp(0.5)))
        extra = have - keep
        if extra >= fp(5):
            out[res] = (extra // Q) * Q
    return out


def _fit(goods: dict[str, int], room: int, values: dict[str, int]) -> dict[str, int]:
    """What fits in the hold, the most valuable goods first: biggest-pile-first filled it
    with stone and left a toolmaker's tools at home (seed 5)."""
    out: dict[str, int] = {}
    for res, q in sorted(goods.items(), key=lambda kv: (-values.get(kv[0], 0), kv[0])):
        if room <= 0:
            break
        take = min(q, (room // Q) * Q)
        if take > 0:
            out[res] = take
            room -= take
    return out


def _goods_order(goods: dict[str, int]) -> dict[str, float]:
    return {r: _units(q) for r, q in sorted(goods.items()) if q > 0}


def _best_port(n: Npc, sell: dict[str, int], wants: dict[str, int]) -> Island | None:
    """The Free Port to sail to: the nearest, unless one a little farther has captains
    bidding for our cargo or offering what we want (every Free Port's book is public)."""
    w = n.world
    near = _nearest_free_port(w, n.home)
    if near is None:
        return None
    if n.memory.get("urgent"):
        return near  # a hungry island takes no detour
    reach = distance(near.hex, n.home.hex) + int(n.cfg("port_detour"))
    best, best_score = near, 0
    for port in sorted(w.free_ports(), key=lambda p: p.id):
        d = distance(port.hex, n.home.hex)
        if d > reach:
            continue
        # Goods we left in storage there: worth fetching or selling.
        score = sum(
            mul(q, n.balance.base_value[r]) for r, q in w.storage_at(port, n.pid).items() if q >= Q
        )
        for _, o in sorted(w.market_orders.items()):
            if o.port != port.id or o.player == n.pid:
                continue
            if o.side == "buy" and o.resource in sell:
                score += mul(min(o.qty, sell[o.resource]), o.price)
            elif o.side == "sell" and o.resource in wants:
                score += mul(min(o.qty, wants[o.resource]), o.price)
        score -= fp(10) * (d - distance(near.hex, n.home.hex))  # a little for the detour
        if score > best_score:
            best, best_score = port, score
    return best


def plan_trade(n: Npc) -> None:
    w, b = n.world, n.balance
    ship = _merchant(w, n.pid)
    port = _nearest_free_port(w, n.home)
    if ship is None or port is None:
        return
    trip = n.memory.setdefault("trip", {"stage": "home"})
    stage = trip.get("stage", "home")

    if stage == "home":
        if ship.docked_island != n.home.id:
            if not ship.path:  # stranded somewhere: go home
                n.submit(
                    {"type": "move", "fleet": ship.id, "to": [{"island": n.home.id}]}, "return home"
                )
                trip.update(stage="inbound")
            return
        if ship.cargo and any(ship.cargo.values()):
            n.submit(
                {"type": "unload", "fleet": ship.id, "goods": _goods_order(ship.cargo)},
                "unload the hold at home",
            )
            return
        if n.archetype == "trader" and _try_freight(n, ship, trip):
            return
        room = ords.cargo_capacity(ship, b) - ship.cargo_used()
        sell = _fit(_surplus(n), room, b.base_value)
        wants = n.memory.get("wants", {})
        appetite = mul(fp(n.cfg("min_trip_cargo")), max(Q, 2 * Q - n.vigor))
        if sum(sell.values()) >= appetite or (wants and n.player.bank_gold > fp(50)):
            port = _best_port(n, sell, wants) or port
            if sell:
                n.submit(
                    {"type": "load", "fleet": ship.id, "goods": _goods_order(sell)},
                    f"load surplus for {port.name}",
                )
            trip.update(stage="loading", port=port.id, wants={r: q for r, q in wants.items()})
        return

    if stage == "loading":
        if n.submit(
            {"type": "move", "fleet": ship.id, "to": [{"island": trip["port"]}]}, "sail to market"
        ):
            trip["stage"] = "outbound"
        else:
            trip["stage"] = "home"
        return

    if stage == "outbound":
        if ship.docked_island == trip.get("port"):
            trip.update(stage="at_port", step=0, since=w.tide)
        else:
            return

    if stage in ("outbound", "at_port"):
        _at_port(n, ship, trip)
        return

    if stage == "inbound":
        if ship.docked_island == n.home.id:
            trip.clear()
            trip["stage"] = "home"
            plan_trade(n)  # unload right away
        elif not ship.path:
            n.submit(
                {"type": "move", "fleet": ship.id, "to": [{"island": n.home.id}]}, "return home"
            )
        return

    if stage.startswith("freight"):
        _continue_freight(n, ship, trip)


def _mine_at(n: Npc, port: Island, side: str, res: str | None = None) -> list[Any]:
    return [
        o
        for _, o in sorted(n.world.market_orders.items())
        if o.player == n.pid
        and o.port == port.id
        and o.side == side
        and (res is None or o.resource == res)
    ]


def _ask(n: Npc, port: Island, res: str) -> int:
    """What we ask for a good: near base value, a step lower for every visit it went
    unsold, down to the Company's buying price (where the Company takes it)."""
    w, b = n.world, n.balance
    c_buy, _ = company_prices(w, b, port.id, res)
    streak = int(n.memory.get("asks", {}).get(res, 0))
    mult = fp(n.cfg("ask_mult")) - streak * fp(n.cfg("ask_step"))
    if n.traits.get("greed", 0) > fp(0.5):
        mult += fp(0.1)
    ask = mul(b.base_value[res], mult)
    # At the floor, ask a little under the Company so a drift overnight can't strand it
    # (the Company's order rests first, so the trade is still at its price).
    return ask if ask > c_buy else mul(c_buy, fp(0.9))


def _bid(n: Npc, port: Island, res: str) -> int:
    """What we bid for a good we want: a little under base value, a step higher for
    every visit it went unbought, up to the Company's selling price."""
    w, b = n.world, n.balance
    _, c_sell = company_prices(w, b, port.id, res)
    if res in n.memory.get("urgent", []):
        return c_sell
    streak = int(n.memory.get("bids", {}).get(res, 0))
    mult = fp(n.cfg("bid_mult")) + streak * fp(n.cfg("bid_step"))
    return min(c_sell, mul(b.base_value[res], mult))


def _sell(n: Npc, port: Island, res: str, q: int, why: str) -> None:
    n.submit(
        {
            "type": "post_order",
            "port": port.id,
            "side": "sell",
            "resource": res,
            "qty": _units((q // Q) * Q),
            "price": _units(_ask(n, port, res)),
        },
        why,
    )


def _at_port(n: Npc, ship: Fleet, trip: dict[str, Any]) -> None:
    """A visit to the Free Port, as a market maker (trade assessment 2026-12-05).

    Step 0: withdraw what we left resting last visit (the price moves: an ask that went
    unsold comes down, a bid that went unfilled goes up), offer the hold, bid for wants.
    Step 1: offer what came back to our Free Port storage. Step 2: wait a Tide or two for
    bids to fill, raising those still short a few times (so a visit ends with the goods,
    from a captain if one offers them, else from the Company), then load what we bought.
    Step 3: sail home. Offers stay resting while we're away, so captains who come later
    can buy them.
    """
    w = n.world
    port = w.islands[trip["port"]]
    step = int(trip.get("step", 0))
    wants = {**trip.get("wants", {}), **n.memory.get("wants", {})}
    store = w.storage_at(port, n.pid)
    if step == 0:
        asks = n.memory.setdefault("asks", {})
        for res in sorted({o.resource for o in _mine_at(n, port, "sell")} | set(ship.cargo)):
            left = bool(_mine_at(n, port, "sell", res)) or store.get(res, 0) >= Q
            asks[res] = int(asks.get(res, 0)) + 1 if left else 0
        for o in _mine_at(n, port, "sell"):
            n.submit({"type": "cancel_order", "order": o.id}, f"reprice {o.resource}")
        for res, q in sorted(ship.cargo.items()):
            # Offer what home doesn't want; of a good it wants, only the excess.
            extra = sellable_at(w, port, n.pid, res) - int(wants.get(res, 0))
            if q >= Q and extra >= Q:
                _sell(n, port, res, min(extra, q), f"offer {res}")
        _post_buys(n, port, {"wants": wants})
        trip.update(step=1, since=w.tide, raises=0)
        return
    if step == 1:
        for res, q in sorted(store.items()):
            if q >= Q and res not in wants:
                _sell(n, port, res, q, f"offer {res} from the Free Port store")
        trip["step"] = 2
        return
    if step == 2:
        waiting = any(
            store.get(r, 0) < want for r, want in wants.items() if _mine_at(n, port, "buy", r)
        )
        if waiting and w.tide - int(trip["since"]) < int(n.cfg("market_wait")):
            return  # give our bids a little time
        if waiting and int(trip.get("raises", 0)) < int(n.cfg("market_raises")):
            _post_buys(n, port, {"wants": wants})  # still short: bid higher and wait again
            trip.update(raises=int(trip.get("raises", 0)) + 1, since=w.tide)
            return
        bought = {r: (q // Q) * Q for r, q in store.items() if r in wants and q >= Q}
        room = ords.cargo_capacity(ship, n.balance) - ship.cargo_used()
        # Leave in Free Port storage what home doesn't want, to make room: a hold full
        # of unsold iron sailed home and back for 30 Tides while the purchases waited
        # at the port (seed 77).
        leave = {
            r: ((q - int(wants.get(r, 0))) // Q) * Q
            for r, q in ship.cargo.items()
            if q - int(wants.get(r, 0)) >= Q
        }
        if bought and leave and n.submit(
            {"type": "unload", "fleet": ship.id, "goods": _goods_order(leave)},
            "leave unsold goods in the Free Port store",
        ):
            room += sum(leave.values())
        load = _fit(bought, room, n.balance.base_value)
        if load:
            n.submit(
                {"type": "load", "fleet": ship.id, "goods": _goods_order(load)}, "load purchases"
            )
        trip["step"] = 3
        return
    # step 3: sail home
    if n.submit({"type": "move", "fleet": ship.id, "to": [{"island": n.home.id}]}, "sail home"):
        trip.update(stage="inbound")


def _post_buys(n: Npc, port: Island, trip: dict[str, Any]) -> None:
    """Bid for what we want, minus what already waits in our Free Port storage. Every
    time we bid again for a good still wanted, the bid goes up (a bid still resting is
    withdrawn first); a good no longer wanted starts again from the bottom."""
    w = n.world
    wants: dict[str, int] = trip.get("wants", {})
    bids = n.memory.setdefault("bids", {})
    store = w.storage_at(port, n.pid)
    budget = mul(n.player.bank_gold, fp(0.7))
    for res in sorted(set(bids) - set(wants)):
        bids.pop(res, None)
    # Fund a warship's goods at war first, then the cheapest wants: bidding in
    # alphabetical order spent a poor warlord's budget on planks and tools for the Hall,
    # and the last 20 resin for a sloop never came (seed 5, Tides 200-300).
    first = n.memory.get("first", [])
    order = sorted(
        wants.items(),
        key=lambda kv: (kv[0] not in first, mul(kv[1], _bid(n, port, kv[0])), kv[0]),
    )
    for res, q in order:
        resting = _mine_at(n, port, "buy", res)
        if res in bids:
            bids[res] = int(bids[res]) + 1  # still wanted since we last bid: bid higher
        else:
            bids[res] = 0
        for o in resting:
            n.submit({"type": "cancel_order", "order": o.id}, f"raise the bid for {res}")
        # Buy a margin over the shortfall: buying exactly what one project lacked left the
        # next one a whole voyage behind (seed 5: 15 Tides for 10 planks and a tool).
        need = mul(q, fp(n.cfg("want_margin"))) - store.get(res, 0)
        price = _bid(n, port, res)
        if need < Q or price <= 0:
            continue
        units = min((need + Q - 1) // Q, (budget * Q // price) // Q)
        if units <= 0:
            continue
        if n.submit(
            {
                "type": "post_order",
                "port": port.id,
                "side": "buy",
                "resource": res,
                "qty": units,
                "price": _units(price),
            },
            f"bid for {res} at {price / Q:.1f}",
        ):
            budget -= mul(fp(units), price)


# --- freight ------------------------------------------------------------------------


def _try_freight(n: Npc, ship: Fleet, trip: dict[str, Any]) -> bool:
    w, b = n.world, n.balance
    room = ords.cargo_capacity(ship, b) - ship.cargo_used()
    min_rate = fp(n.cfg("freight_min_reward_per_unit"))
    best = None
    for _, c in sorted(w.contracts.items()):
        if c.state != "open" or c.poster == n.pid:
            continue
        units = sum(c.goods.values())
        if units <= 0 or units > room or n.player.bank_gold < c.collateral:
            continue
        origin, dest = w.islands[c.origin], w.islands[c.dest]
        trip_len = distance(n.home.hex, origin.hex) + distance(origin.hex, dest.hex)
        if trip_len > 30 or c.deadline_tide - w.tide < trip_len // 3 + 2:
            continue
        rate = (c.reward * Q) // units
        if rate < min_rate:
            continue
        score = (c.reward, -trip_len, -c.id)
        if best is None or score > best[0]:
            best = (score, c)
    if best is None:
        return False
    c = best[1]
    if n.submit(
        {"type": "accept_freight", "contract": c.id, "fleet": ship.id},
        f"haul freight #{c.id} for {c.reward / Q:.1f} gold",
    ):
        trip.update(stage="freight_accepted", contract=c.id)
        return True
    return False


def _continue_freight(n: Npc, ship: Fleet, trip: dict[str, Any]) -> None:
    w = n.world
    c = w.contracts.get(int(trip.get("contract", -1)))
    if c is None or c.hauler != n.pid or c.state in ("delivered", "expired", "cancelled", "late"):
        trip.clear()
        trip.update(stage="inbound")
        if ship.docked_island != n.home.id and not ship.path:
            n.submit(
                {"type": "move", "fleet": ship.id, "to": [{"island": n.home.id}]},
                "freight done: home",
            )
        return
    if ship.path:
        return
    if c.state == "accepted" and ship.docked_island != c.origin:
        n.submit(
            {"type": "move", "fleet": ship.id, "to": [{"island": c.origin}]},
            f"collect freight #{c.id}",
        )
    elif c.state == "loaded" and ship.docked_island != c.dest:
        n.submit(
            {"type": "move", "fleet": ship.id, "to": [{"island": c.dest}]},
            f"deliver freight #{c.id}",
        )


def plan_outsourcing(n: Npc) -> None:
    """Builders whose ship is away buy at the Free Port and post freight home."""
    if n.archetype != "builder":
        return
    w = n.world
    port = _nearest_free_port(w, n.home)
    if port is None:
        return
    out = n.memory.setdefault("outsourced", {})
    store = w.storage_at(port, n.pid)
    trip_stage = n.memory.get("trip", {}).get("stage", "home")
    # Goods waiting at the Free Port -> post a contract to bring them home.
    waiting = {r: (q // Q) * Q for r, q in store.items() if q >= Q}
    if waiting and trip_stage not in ("outbound", "at_port") and not out.get("contract"):
        units = sum(waiting.values()) // Q
        reward = max(5, scale_int(units, fp(n.cfg("freight_min_reward_per_unit"))) + 3)
        if n.player.bank_gold >= fp(reward) and n.submit(
            {
                "type": "post_freight",
                "origin": port.id,
                "dest": n.home.id,
                "goods": _goods_order(waiting),
                "reward": reward,
                "deadline": 15,
            },
            "hire a hauler to bring purchases home",
        ):
            out["contract"] = w.tide
        return
    if out.get("contract") and w.tide - int(out["contract"]) > 16:
        out.pop("contract", None)
    wants = n.memory.get("wants", {})
    if wants and trip_stage not in ("home", "loading") and not out.get("buy_tide"):
        _post_buys(n, port, {"wants": wants})
        out["buy_tide"] = w.tide
    elif out.get("buy_tide") and w.tide - int(out["buy_tide"]) > 4:
        out.pop("buy_tide", None)


# --- entry points -------------------------------------------------------------------


def plan(world: World, balance: Balance, pid: int) -> Npc | None:
    player = world.players[pid]
    if player.npc is None or player.home_island is None:
        return None
    home = world.islands.get(player.home_island)
    if home is None or home.owner != pid:
        owned = [i for i in world.islands_of(pid) if i.settled]
        if not owned:
            return None
        home = owned[0]
        player.home_island = home.id  # the old home fell: govern from another island
    n = Npc(
        world=world,
        balance=balance,
        player=player,
        home=home,
        archetype=str(player.npc.get("archetype", "builder")),
        traits={str(k): int(v) for k, v in player.npc.get("traits", {}).items()},
        memory=player.npc.setdefault("memory", {}),
        vigor=vigor(world, balance),
    )
    from tidewatch.npc.colonize import plan_colonization
    from tidewatch.npc.estimates import remember
    from tidewatch.npc.military import plan_military
    from tidewatch.npc.politics import plan_politics

    remember(n)
    plan_construction(n)
    _food_wants(n)
    _input_wants(n)
    plan_colony_construction(n)
    plan_politics(n)
    plan_military(n)
    plan_colonization(n)
    from tidewatch.npc.schemer import plan_intel

    plan_intel(n)
    plan_bank(n)
    plan_trade(n)
    plan_outsourcing(n)
    n.memory["last_reasons"] = n.reasons[-8:]
    return n


def submit_npc_orders(world: World, balance: Balance) -> int:
    """Plan and queue orders for every NPC Captain. Returns the number of orders."""
    total = 0
    for pid, player in sorted(world.players.items()):
        if player.kind != "npc" or player.state != "active":
            continue
        n = plan(world, balance, pid)
        if n is None:
            continue
        world.pending_orders.setdefault(pid, []).extend(n.orders)
        total += len(n.orders)
    return total
