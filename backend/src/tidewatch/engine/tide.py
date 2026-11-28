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
from tidewatch.model import Fleet, World
from tidewatch.rules import construction as con
from tidewatch.rules import orders as ords
from tidewatch.rules.buildings import add_goods, housing_cap, storage_cap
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


def _cargo_capacity(fleet: Fleet, balance: Balance) -> int:
    return sum(fp(balance.ships[s.cls].cargo) for s in fleet.ships.values())


def phase_cargo(ctx: TideContext) -> None:
    w, b = ctx.world, ctx.balance
    for pid, order in ctx.orders_for(7):
        if not ctx.revalidate(pid, order):
            continue
        fleet = w.fleets[order["fleet"]]
        assert fleet.docked_island is not None
        isl = w.islands[fleet.docked_island]
        goods = ords.parse_goods(b, order["goods"])
        moved: dict[str, int] = {}
        if order["type"] == "load":
            free = _cargo_capacity(fleet, b) - sum(fleet.cargo.values())
            for res, amt in sorted(goods.items()):
                n = max(0, min(amt, isl.storage.get(res, 0), free))
                if n:
                    isl.storage[res] -= n
                    add_goods(fleet.cargo, res, n)
                    free -= n
                    moved[res] = n
        else:
            cap = storage_cap(isl, b)
            for res, amt in sorted(goods.items()):
                n = max(0, min(amt, fleet.cargo.get(res, 0), cap - isl.storage.get(res, 0)))
                if n:
                    fleet.cargo[res] -= n
                    add_goods(isl.storage, res, n)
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
        if not isl.settled:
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
        if not isl.settled:
            continue
        con.advance_build_queue(isl, b, ctx.log)
        con.advance_ship_queue(w, isl, b, ctx.log)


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
        if not isl.settled:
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


def phase_economy(ctx: TideContext) -> None:
    ctx.ledgers = run_economy(ctx.world, ctx.balance, ctx.tide)
    for iid, led in sorted(ctx.ledgers.items()):
        if led.unpaid:
            isl = ctx.world.islands[iid]
            ctx.log.add(
                isl.owner, CRITICAL, f"{isl.name}: could not pay {fmt(led.unpaid)} gold of upkeep"
            )


def phase_reports(ctx: TideContext) -> None:
    w, b = ctx.world, ctx.balance
    for _, player in sorted(w.players.items()):
        d = Dispatch(player.id, player.name, ctx.tide, events=ctx.log.for_player(player.id))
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


def run_tide(world: World, balance: Balance) -> dict[int, Dispatch]:
    """Advance the world by one Tide in place and return each player's Dispatch."""
    ctx = TideContext(world=world, balance=balance, tide=world.tide + 1)
    for number, _name in PHASES:
        PHASE_FUNCS[number](ctx)
    world.tide = ctx.tide
    check_invariants(world)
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
