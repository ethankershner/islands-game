"""Resolve one Tide (docs/02 2.4).

Phases run in a fixed order. Phases not yet implemented in M1 are kept as named
no-ops so the order of operations is fixed from the start.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from tidewatch.balance import Balance
from tidewatch.engine.dispatch import Dispatch, IslandSummary
from tidewatch.fixed import fmt, fp
from tidewatch.model import World
from tidewatch.rules import bank, freight, market
from tidewatch.rules import construction as con
from tidewatch.rules import orders as ords
from tidewatch.rules.buildings import add_goods, bank_for, housing_cap, storage_cap
from tidewatch.rules.economy import IslandLedger, run_economy
from tidewatch.rules.events import CRITICAL, ECONOMY, ORDERS, RESULTS, EventLog
from tidewatch.rules.governance import extra_islands
from tidewatch.rules.movement import move_fleet, plan_route
from tidewatch.rules.population import PopResult, feed_crews, update_population
from tidewatch.rules.production import ProductionResult, run_production

PHASES: tuple[tuple[int, str], ...] = (
    (0, "lock"),
    (1, "diplomacy"),
    (2, "governance"),
    (3, "movement"),
    (4, "detection"),
    (5, "sea_combat"),
    (6, "island_actions"),
    (7, "cargo_trade"),
    (8, "production"),
    (9, "construction"),
    (10, "population"),
    (11, "economy"),
    (12, "world_npcs"),
    (13, "storm"),
    (14, "reports"),
)


@dataclass
class TideContext:
    world: World
    balance: Balance
    tide: int
    log: EventLog = field(default_factory=EventLog)
    orders: dict[int, list[tuple[int, dict[str, Any]]]] = field(default_factory=dict)
    treasury_before: dict[int, int] = field(default_factory=dict)
    production: dict[int, ProductionResult] = field(default_factory=dict)
    population: dict[int, PopResult] = field(default_factory=dict)
    ledgers: dict[int, IslandLedger] = field(default_factory=dict)
    market_result: market.ClearResult | None = None
    construction_spent: dict[int, int] = field(default_factory=dict)
    bank_moves: dict[int, int] = field(default_factory=dict)  # island -> treasury change
    dispatches: dict[int, Dispatch] = field(default_factory=dict)

    def orders_for(self, phase: int) -> list[tuple[int, dict[str, Any]]]:
        return self.orders.get(phase, [])

    def revalidate(self, pid: int, order: dict[str, Any]) -> bool:
        errors = ords.validate(self.world, self.balance, pid, order)
        if errors:
            self.log.add(
                pid, ORDERS, f"Order failed ({order.get('type')}): {'; '.join(errors)}", order=order
            )
            return False
        return True


# --- phases --------------------------------------------------------------------


def phase_lock(ctx: TideContext) -> None:
    w = ctx.world
    for _, isl in sorted(w.islands.items()):
        ctx.treasury_before[isl.id] = isl.treasury
    for pid in sorted(w.pending_orders):
        for order in w.pending_orders[pid]:
            phase = ords.ORDER_PHASE.get(str(order.get("type")), 0)
            if phase == 0:
                ctx.log.add(pid, ORDERS, f"Order ignored: unknown type {order.get('type')!r}")
                continue
            ctx.orders.setdefault(phase, []).append((pid, order))
    w.pending_orders = {}


def phase_movement(ctx: TideContext) -> None:
    w, b = ctx.world, ctx.balance
    for pid, order in ctx.orders_for(3):
        if not ctx.revalidate(pid, order):
            continue
        fleet = w.fleets[order["fleet"]]
        route = plan_route(w, fleet, ords.parse_waypoints(w, order["to"]))
        assert route is not None
        fleet.path = route
        fleet.progress = 0
        ctx.log.add(pid, ORDERS, f"{fleet.name}: setting sail ({len(route)} hexes)", fleet=fleet.id)
    for _, fleet in sorted(w.fleets.items()):
        if not fleet.path:
            continue
        res = move_fleet(w, fleet, b)
        if res.arrived_island is not None:
            isl = w.islands[res.arrived_island]
            ctx.log.add(fleet.owner, RESULTS, f"{fleet.name} arrived at {isl.name}", fleet=fleet.id)
        elif res.blocked:
            ctx.log.add(
                fleet.owner, CRITICAL, f"{fleet.name} could not continue its route", fleet=fleet.id
            )
        elif res.hexes_moved:
            ctx.log.add(
                fleet.owner,
                RESULTS,
                f"{fleet.name} sailed {res.hexes_moved} hexes to {list(res.end)}, "
                f"{len(fleet.path)} to go",
                fleet=fleet.id,
            )


def _load_unload(ctx: TideContext, pid: int, order: dict[str, Any]) -> None:
    w, b = ctx.world, ctx.balance
    fleet = w.fleets[order["fleet"]]
    assert fleet.docked_island is not None
    isl = w.islands[fleet.docked_island]
    store = w.storage_at(isl, pid)
    goods = ords.parse_goods(b, order["goods"])
    moved: dict[str, int] = {}
    if order["type"] == "load":
        free = ords.cargo_capacity(fleet, b) - fleet.cargo_used()
        for res, amt in sorted(goods.items()):
            n = max(0, min(amt, store.get(res, 0), free))
            if n:
                store[res] -= n
                add_goods(fleet.cargo, res, n)
                free -= n
                moved[res] = n
    else:
        own = isl.owner == pid
        cap = storage_cap(isl, b) if own else 10**15
        for res, amt in sorted(goods.items()):
            n = max(0, min(amt, fleet.cargo.get(res, 0), cap - store.get(res, 0)))
            if n:
                fleet.cargo[res] -= n
                add_goods(store, res, n)
                moved[res] = n
    verb = "loaded" if order["type"] == "load" else "unloaded"
    text = ", ".join(f"{fmt(v)} {k}" for k, v in sorted(moved.items())) or "nothing"
    short = any(moved.get(k, 0) < v for k, v in goods.items())
    ctx.log.add(
        pid,
        RESULTS,
        f"{fleet.name} {verb} {text} at {isl.name}" + (" (less than ordered)" if short else ""),
        fleet=fleet.id,
    )


def phase_cargo(ctx: TideContext) -> None:
    """Cargo, freight and the Exchange, in that order."""
    w, b = ctx.world, ctx.balance
    for pid, order in ctx.orders_for(7):
        if not ctx.revalidate(pid, order):
            continue
        otype = order["type"]
        if otype in ("load", "unload"):
            _load_unload(ctx, pid, order)
        elif otype == "post_freight":
            collateral = order.get("collateral")
            c = freight.post(
                w,
                b,
                pid,
                order["origin"],
                order["dest"],
                ords.parse_goods(b, order["goods"]),
                fp(order["reward"]),
                fp(collateral) if collateral is not None else None,
                int(order["deadline"]),
                ctx.tide,
            )
            ctx.log.add(
                pid,
                ORDERS,
                f"Posted freight #{c.id}: {w.islands[c.origin].name} -> "
                f"{w.islands[c.dest].name}, reward {fmt(c.reward)}",
            )
        elif otype == "accept_freight":
            c = freight.accept(w, pid, order["contract"], order["fleet"])
            ctx.log.add(pid, ORDERS, f"Accepted freight #{c.id} (collateral {fmt(c.collateral)})")
            ctx.log.add(c.poster, RESULTS, f"Freight #{c.id} was accepted by {w.players[pid].name}")
        elif otype == "cancel_freight":
            freight.cancel(w, order["contract"])
            ctx.log.add(pid, ORDERS, f"Cancelled freight #{order['contract']}")
        elif otype == "post_order":
            port = w.islands[order["port"]]
            o = market.post_order(
                w,
                b,
                pid,
                port,
                order["side"],
                order["resource"],
                fp(order["qty"]),
                fp(order["price"]),
                ctx.tide,
            )
            ctx.log.add(
                pid,
                ORDERS,
                f"Posted {o.side} order #{o.id}: {fmt(o.qty)} {o.resource} "
                f"at {fmt(o.price, 2)} at {port.name}",
            )
        elif otype == "cancel_order":
            o = market.cancel_order(w, order["order"])
            if o is not None:
                ctx.log.add(pid, ORDERS, f"Cancelled order #{o.id}")
    freight.process(w, b, ctx.tide, ctx.log)
    ctx.market_result = market.clear(w, b, ctx.tide, ctx.log)
    freight.prune(w, ctx.tide)


def phase_production(ctx: TideContext) -> None:
    w, b = ctx.world, ctx.balance
    for pid, order in ctx.orders_for(8):
        if not ctx.revalidate(pid, order):
            continue
        isl = w.islands[order["island"]]
        isl.priorities = list(order["order"])
        ctx.log.add(
            pid, ORDERS, f"{isl.name}: worker priorities set to {', '.join(isl.priorities)}"
        )
    extra_cache: dict[int, int] = {}
    for _, isl in sorted(w.islands.items()):
        if not isl.settled or isl.owner is None:
            continue
        extra = 0
        if isl.owner is not None:
            if isl.owner not in extra_cache:
                extra_cache[isl.owner] = extra_islands(w, isl.owner, b)
            extra = extra_cache[isl.owner]
        res = run_production(isl, b, extra)
        ctx.production[isl.id] = res
        if res.wasted:
            ctx.log.add(isl.owner, ECONOMY, f"{isl.name}: storage full, some goods were lost")


def phase_construction(ctx: TideContext) -> None:
    w, b = ctx.world, ctx.balance
    for pid, order in ctx.orders_for(9):
        if not ctx.revalidate(pid, order):
            continue
        isl = w.islands[order["island"]]
        otype = order["type"]
        if otype == "build":
            p = con.enqueue_build(w, isl, order["building"])
        elif otype == "upgrade":
            p = con.enqueue_upgrade(isl, order["building_id"])
        elif otype == "demolish":
            p = con.enqueue_demolish(isl, order["building_id"])
        elif otype == "upgrade_hall":
            p = con.enqueue_hall_upgrade(isl)
        else:
            p = con.enqueue_ship(isl, order["class"], order.get("name"))
        ctx.log.add(pid, ORDERS, f"{isl.name}: queued {con.describe(p)}", island=isl.id)
    for _, isl in sorted(w.islands.items()):
        if not isl.settled or isl.owner is None:
            continue
        bank = bank_for(isl, w.players.get(isl.owner))
        before = isl.treasury + (bank.bank_gold if bank is not None else 0)
        con.advance_build_queue(isl, b, ctx.log, bank)
        con.advance_ship_queue(w, isl, b, ctx.log, bank)
        after = isl.treasury + (bank.bank_gold if bank is not None else 0)
        if before > after:
            ctx.construction_spent[isl.id] = before - after


def phase_population(ctx: TideContext) -> None:
    w, b = ctx.world, ctx.balance
    crew_food: dict[int, int] = {}
    for cf in feed_crews(w, b):
        fleet = w.fleets[cf.fleet_id]
        crew_food[fleet.home_island] = crew_food.get(fleet.home_island, 0) + cf.from_home
        if cf.shortfall > 0:
            ctx.log.add(
                fleet.owner,
                CRITICAL,
                f"{fleet.name}: the crew is going hungry ({cf.crew_lost} lost)",
                fleet=fleet.id,
            )
    extra_cache: dict[int, int] = {}
    for _, isl in sorted(w.islands.items()):
        if not isl.settled or isl.owner is None:
            continue
        extra = 0
        if isl.owner is not None:
            if isl.owner not in extra_cache:
                extra_cache[isl.owner] = extra_islands(w, isl.owner, b)
            extra = extra_cache[isl.owner]
        prod = ctx.production.get(isl.id)
        res = update_population(
            isl,
            b,
            food_produced=prod.food if prod else 0,
            crew_food_from_island=crew_food.get(isl.id, 0),
            extra_islands=extra,
            tide=ctx.tide,
        )
        ctx.population[isl.id] = res
        if res.starving:
            ctx.log.add(
                isl.owner,
                CRITICAL,
                f"{isl.name}: STARVATION, pop {res.pop_before} -> {res.pop_after}",
            )
        elif res.food_flow < 0:
            stock = isl.storage.get("food", 0)
            tides_left = stock // -res.food_flow
            if tides_left <= 10:
                ctx.log.add(
                    isl.owner,
                    CRITICAL,
                    f"{isl.name}: eating more food than it produces; stores last about "
                    f"{tides_left} more Tides",
                )


def phase_economy(ctx: TideContext) -> None:
    w, b = ctx.world, ctx.balance
    ctx.ledgers = run_economy(w, b, ctx.tide)
    for iid, led in sorted(ctx.ledgers.items()):
        if led.unpaid:
            isl = w.islands[iid]
            ctx.log.add(
                isl.owner, CRITICAL, f"{isl.name}: could not pay {fmt(led.unpaid)} gold of upkeep"
            )
    # Bank orders resolve after income and upkeep.
    for pid, order in ctx.orders_for(11):
        if not ctx.revalidate(pid, order):
            continue
        player = w.players[pid]
        amount = fp(order["amount"])
        if order["type"] == "deposit":
            isl = w.islands[order["island"]]
            before = isl.treasury
            got = bank.deposit(player, isl, amount, b)
            ctx.bank_moves[isl.id] = ctx.bank_moves.get(isl.id, 0) + isl.treasury - before
            ctx.log.add(pid, ECONOMY, f"Deposited {fmt(got)} gold from {isl.name} into the Bank")
        elif order["type"] == "withdraw":
            isl = w.islands[order["island"]]
            got = bank.withdraw(player, isl, amount, b)
            ctx.bank_moves[isl.id] = ctx.bank_moves.get(isl.id, 0) + got
            ctx.log.add(pid, ECONOMY, f"Withdrew {fmt(got)} gold from the Bank to {isl.name}")
        else:
            to = w.players[order["to"]]
            got = bank.transfer(player, to, amount, b)
            ctx.log.add(pid, ECONOMY, f"Sent {fmt(got)} gold to {to.name}")
            ctx.log.add(to.id, ECONOMY, f"Received {fmt(got)} gold from {player.name}")
    for pid, paid in sorted(bank.free_port_storage_fees(w, b).items()):
        if paid:
            ctx.log.add(pid, ECONOMY, f"Free Port storage rent: {fmt(paid)} gold")
    for _, player in sorted(w.players.items()):
        f = bank.storage_fee(player, b)
        if f:
            ctx.log.add(player.id, ECONOMY, f"Bank storage fee: {fmt(f)} gold")


def phase_reports(ctx: TideContext) -> None:
    w, b = ctx.world, ctx.balance
    for _, player in sorted(w.players.items()):
        d = Dispatch(player.id, player.name, ctx.tide, events=ctx.log.for_player(player.id))
        d.bank_gold = player.bank_gold
        d.open_orders = sum(1 for o in w.market_orders.values() if o.player == player.id)
        d.open_contracts = sum(
            1
            for c in w.contracts.values()
            if player.id in (c.poster, c.hauler) and c.state in ("open", "accepted", "loaded")
        )
        for isl in w.islands_of(player.id):
            pop = ctx.population.get(isl.id)
            prod = ctx.production.get(isl.id)
            led = ctx.ledgers.get(isl.id)
            d.islands.append(
                IslandSummary(
                    island_id=isl.id,
                    name=isl.name,
                    pop_before=pop.pop_before if pop else isl.pop,
                    pop_after=isl.pop,
                    pop_cap=housing_cap(isl, b),
                    happiness=isl.happiness,
                    food_flow=pop.food_flow if pop else 0,
                    food_stock=isl.storage.get("food", 0),
                    treasury_before=ctx.treasury_before.get(isl.id, isl.treasury),
                    treasury_after=isl.treasury,
                    commerce=led.commerce if led else 0,
                    upkeep_paid=led.paid if led else 0,
                    upkeep_unpaid=led.unpaid if led else 0,
                    construction=ctx.construction_spent.get(isl.id, 0),
                    bank_moves=ctx.bank_moves.get(isl.id, 0),
                    gathered=dict(prod.gathered) if prod else {},
                    produced=dict(prod.produced) if prod else {},
                    wasted=dict(prod.wasted) if prod else {},
                    workers_used=prod.workers_used if prod else 0,
                    workers_short=prod.workers_short if prod else 0,
                )
            )
        ctx.dispatches[player.id] = d


def _noop(ctx: TideContext) -> None:
    return None


PHASE_FUNCS: dict[int, Callable[[TideContext], None]] = {
    0: phase_lock,
    1: _noop,
    2: _noop,
    3: phase_movement,
    4: _noop,
    5: _noop,
    6: _noop,
    7: phase_cargo,
    8: phase_production,
    9: phase_construction,
    10: phase_population,
    11: phase_economy,
    12: _noop,
    13: _noop,
    14: phase_reports,
}


def run_tide(
    world: World, balance: Balance, stats: dict[str, Any] | None = None
) -> dict[int, Dispatch]:
    """Advance the world by one Tide in place and return each player's Dispatch.

    If ``stats`` is given, it is filled with world-level numbers for this Tide (used by
    the simulation harness): market fills, fees, production and population results.
    """
    ctx = TideContext(world=world, balance=balance, tide=world.tide + 1)
    for number, _name in PHASES:
        PHASE_FUNCS[number](ctx)
    world.tide = ctx.tide
    check_invariants(world)
    if stats is not None:
        stats["market"] = ctx.market_result
        stats["production"] = ctx.production
        stats["population"] = ctx.population
        stats["ledgers"] = ctx.ledgers
        stats["events"] = ctx.log.events
    return ctx.dispatches


def check_invariants(world: World) -> None:
    """Cheap sanity checks after every Tide; a failure is a rules bug."""
    for _, isl in sorted(world.islands.items()):
        if isl.pop < 0:
            raise AssertionError(f"island {isl.id} has negative pop")
        if isl.treasury < 0:
            raise AssertionError(f"island {isl.id} has negative treasury")
        for res, v in isl.storage.items():
            if v < 0:
                raise AssertionError(f"island {isl.id} has negative {res}")
    for _, fleet in sorted(world.fleets.items()):
        for res, v in fleet.cargo.items():
            if v < 0:
                raise AssertionError(f"fleet {fleet.id} has negative {res}")
        for s in fleet.ships.values():
            if s.crew < 0:
                raise AssertionError(f"ship {s.id} has negative crew")
