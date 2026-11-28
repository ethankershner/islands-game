"""Fleet routing and movement (Tide phase 3; docs/06 6.6).

Each Tide is split into ``substeps`` (12). In each sub-step a fleet advances
``speed / substeps`` hexes; fractional progress carries over between Tides.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from tidewatch.balance import Balance
from tidewatch.fixed import Q, fp, mul, ratio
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
        owner = world.players.get(fleet_owner)
        # Free Ports turn away captains with 100+ Infamy (docs/08 8.5).
        return owner is None or owner.infamy < fp(100)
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
        speed = mul(sdef.speed, factor)
        if s.dismasted:
            speed = mul(speed, fp(balance.combat["crits"]["dismasted_speed"]))
        speeds.append(speed)
    speed = min(speeds)
    if fleet.stance == "run_silent":
        speed = max(Q // 2, speed - Q)
    return speed


HOSTILE_MISSIONS = ("raid", "occupy", "blockade", "colonize")  # may enter the island hex


def can_enter(world: World, fleet: Fleet, island: Island) -> bool:
    """A fleet may enter an island hex to dock, or as the target of its mission."""
    if can_dock(world, fleet.owner, island):
        return True
    m = fleet.mission
    return bool(m and m.get("island") == island.id and m.get("type") in HOSTILE_MISSIONS)


@dataclass
class _MoveState:
    speed: int
    acc: int
    start: Hex
    moved: int = 0
    arrived: int | None = None
    blocked: bool = False
    stopped: bool = False
    moved_this_step: bool = False


@dataclass
class Contact:
    hex: Hex
    a: int
    b: int


def _advance(world: World, fleet: Fleet, st: _MoveState, k: int, n: int) -> None:
    st.moved_this_step = False
    st.acc += (st.speed * k) // n - (st.speed * (k - 1)) // n
    while st.acc >= Q and fleet.path:
        nxt = fleet.path[0]
        island = world.island_at(nxt)
        if island is not None and not can_enter(world, fleet, island):
            fleet.path.clear()
            st.blocked = True
            return
        fleet.path.pop(0)
        fleet.q, fleet.r = nxt
        fleet.docked_island = None
        st.acc -= Q
        st.moved += 1
        st.moved_this_step = True
        if island is not None:
            if can_dock(world, fleet.owner, island):
                fleet.docked_island = island.id
            if not fleet.path:
                st.arrived = island.id
        # Stop at the first step of each sub-step so contacts are checked hex by hex.
        if st.acc < Q:
            return


def parley_key(a: int, b: int) -> str:
    lo, hi = (a, b) if a < b else (b, a)
    return f"{lo}:{hi}"


def move_all(
    world: World,
    balance: Balance,
    hostile: Callable[[int, int], bool],
    engage: Callable[[list[Fleet], list[Fleet]], bool] | None = None,
    tide: int = 0,
) -> tuple[dict[int, MoveResult], list[Contact]]:
    """Move every fleet in interleaved sub-steps and find contacts between hostile fleets.

    A contact happens when hostile fleets share a hex after a sub-step (docked fleets that
    didn't move are in harbour and don't count), or swap hexes during one, **and** at least
    one side wants to fight (``engage``). Fleets in a contact stop moving for the rest of
    the Tide. Fleets that met last Tide without a battle (one escaped or surrendered)
    ignore each other for a Tide so they can part ways (playtest run-002 W4).
    """

    def recently_parleyed(xs: list[Fleet], ys: list[Fleet]) -> bool:
        return all(
            tide - world.parleys.get(parley_key(x.id, y.id), -99) <= 1 for x in xs for y in ys
        )

    def is_contact(xs: list[Fleet], ys: list[Fleet]) -> bool:
        if not xs or not ys or recently_parleyed(xs, ys):
            return False
        return engage is None or engage(xs, ys) or engage(ys, xs)

    n = balance.substeps
    states: dict[int, _MoveState] = {}
    for fid, f in sorted(world.fleets.items()):
        if f.battle is not None:
            continue
        states[fid] = _MoveState(fleet_speed(f, balance), f.progress, f.hex)
    contacts: list[Contact] = []
    met: set[tuple[int, int]] = set()  # (fleet, enemy owner) pairs already in contact
    for k in range(1, n + 1):
        prev = {fid: world.fleets[fid].hex for fid in states}
        for fid, st in states.items():
            f = world.fleets[fid]
            if st.stopped or not f.path or st.speed <= 0:
                st.moved_this_step = False
                continue
            _advance(world, f, st, k, n)
        # Same-hex contacts.
        by_hex: dict[Hex, list[Fleet]] = {}
        for fid, st in states.items():
            f = world.fleets[fid]
            if f.docked_island is not None and not st.moved_this_step:
                continue
            by_hex.setdefault(f.hex, []).append(f)
        for h, fleets in sorted(by_hex.items()):
            owners = sorted({f.owner for f in fleets})
            for i, a in enumerate(owners):
                for b in owners[i + 1 :]:
                    if not hostile(a, b):
                        continue
                    involved = [f for f in fleets if f.owner in (a, b)]
                    new = [f for f in involved if (f.id, b if f.owner == a else a) not in met]
                    if not new:
                        continue
                    if not is_contact(
                        [f for f in involved if f.owner == a], [f for f in involved if f.owner == b]
                    ):
                        continue
                    contacts.append(Contact(h, a, b))
                    for f in involved:
                        met.add((f.id, b if f.owner == a else a))
                        states[f.id].stopped = True
                        f.docked_island = None
        # Swaps (passing through each other between sub-steps).
        movers = [fid for fid, st in states.items() if st.moved_this_step]
        for i, fa in enumerate(movers):
            for fb in movers[i + 1 :]:
                A, B = world.fleets[fa], world.fleets[fb]
                if A.owner == B.owner or not hostile(A.owner, B.owner):
                    continue
                if prev[fa] == B.hex and prev[fb] == A.hex and A.hex != B.hex:
                    if (fa, B.owner) in met or not is_contact([A], [B]):
                        continue
                    B.q, B.r = A.hex
                    contacts.append(Contact(A.hex, A.owner, B.owner))
                    for f in (A, B):
                        met.add((f.id, B.owner if f is A else A.owner))
                        states[f.id].stopped = True
                        f.docked_island = None
    results: dict[int, MoveResult] = {}
    for fid, st in states.items():
        f = world.fleets[fid]
        if st.stopped:
            f.progress = 0
        else:
            f.progress = st.acc if f.path else 0
        results[fid] = MoveResult(fid, st.start, f.hex, st.moved, st.arrived, st.blocked)
    return results, contacts


def move_fleet(world: World, fleet: Fleet, balance: Balance) -> MoveResult:
    """Move a single fleet for one Tide, ignoring everyone else (used by tests/tools)."""
    st = _MoveState(fleet_speed(fleet, balance), fleet.progress, fleet.hex)
    if not fleet.path or st.speed <= 0:
        return MoveResult(fleet.id, st.start, st.start, 0, None, blocked=bool(fleet.path))
    n = balance.substeps
    for k in range(1, n + 1):
        _advance(world, fleet, st, k, n)
        if not fleet.path or st.blocked:
            break
    fleet.progress = st.acc if fleet.path else 0
    return MoveResult(fleet.id, st.start, fleet.hex, st.moved, st.arrived, st.blocked)
