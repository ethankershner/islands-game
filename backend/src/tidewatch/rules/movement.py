"""Fleet routing and movement (Tide phase 3; docs/06 6.6).

Each Tide is split into ``substeps`` (12). In each sub-step a fleet advances
``speed / substeps`` hexes; fractional progress carries over between Tides.
"""

from __future__ import annotations

from dataclasses import dataclass

from tidewatch.balance import Balance
from tidewatch.fixed import Q, mul, ratio
from tidewatch.hexgrid import Hex, find_path
from tidewatch.model import Fleet, Island, World
from tidewatch.rules.buildings import has_building


@dataclass
class MoveResult:
    fleet_id: int
    start: Hex
    end: Hex
    hexes_moved: int
    arrived_island: int | None
    blocked: bool


def is_open_sea(world: World, h: Hex) -> bool:
    return world.in_bounds(h) and world.island_at(h) is None


def is_trading_port(island: Island) -> bool:
    """A port where anyone may dock and trade: a Free Port, or a player's Harbor + Market."""
    if island.npc_type == "free_port":
        return True
    return (
        island.settled
        and island.owner is not None
        and has_building(island, "harbor")
        and has_building(island, "market")
    )


def can_dock(world: World, fleet_owner: int, island: Island) -> bool:
    """Free Ports, and any settled island with a Harbor (peaceful docking).

    Docking is not the same as trading: visitors can only keep goods or trade at a
    trading port (a Free Port, or a Harbor + Market). Hostility rules arrive in M3.
    """
    if island.npc_type == "free_port":
        return True
    return island.settled and has_building(island, "harbor")


def plan_route(world: World, fleet: Fleet, waypoints: list[Hex]) -> list[Hex] | None:
    """Chain A* paths through the waypoints. Islands may only be entered as waypoints."""
    full: list[Hex] = []
    cur = fleet.hex
    for wp in waypoints:
        leg = find_path(cur, wp, lambda h: is_open_sea(world, h))
        if leg is None:
            return None
        full.extend(leg)
        cur = wp
    return full


def fleet_speed(fleet: Fleet, balance: Balance) -> int:
    """Slowest ship's speed, reduced by undermanning (fixed-point hexes per Tide)."""
    if not fleet.ships:
        return 0
    speeds: list[int] = []
    for s in fleet.ships.values():
        sdef = balance.ships[s.cls]
        crew_frac = ratio(s.crew, sdef.crew) if sdef.crew else Q
        if crew_frac < balance.min_crew_to_sail:
            return 0
        factor = max(balance.min_crew_speed_factor, min(Q, crew_frac))
        speeds.append(mul(sdef.speed, factor))
    return min(speeds)


def move_fleet(world: World, fleet: Fleet, balance: Balance) -> MoveResult:
    start = fleet.hex
    moved = 0
    arrived: int | None = None
    blocked = False
    speed = fleet_speed(fleet, balance)
    if not fleet.path or speed <= 0:
        fleet.progress = 0 if not fleet.path else fleet.progress
        return MoveResult(fleet.id, start, start, 0, None, blocked=bool(fleet.path))

    n = balance.substeps
    acc = fleet.progress
    for k in range(1, n + 1):
        acc += (speed * k) // n - (speed * (k - 1)) // n
        while acc >= Q and fleet.path:
            nxt = fleet.path[0]
            island = world.island_at(nxt)
            if island is not None and not can_dock(world, fleet.owner, island):
                # Only possible if ownership changed since the order; stop here.
                fleet.path.clear()
                blocked = True
                break
            fleet.path.pop(0)
            fleet.q, fleet.r = nxt
            fleet.docked_island = None
            acc -= Q
            moved += 1
            if island is not None:
                fleet.docked_island = island.id
                if not fleet.path:
                    arrived = island.id
        if not fleet.path:
            break
    fleet.progress = acc if fleet.path else 0
    return MoveResult(fleet.id, start, fleet.hex, moved, arrived, blocked)
