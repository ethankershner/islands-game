"""Building and ship construction (Tide phase 9; docs/04 4.3, docs/06 6.2)."""

from __future__ import annotations

from tidewatch.balance import Balance
from tidewatch.model import Building, Fleet, Island, Player, Project, Ship, World
from tidewatch.rules.buildings import (
    add_goods,
    can_pay,
    demolish_refund,
    has_building,
    level_cost,
    pay,
    required_hall_level,
    shipyard_count,
    shipyard_level,
    slots_total,
    slots_used,
)
from tidewatch.rules.events import CRITICAL, RESULTS, EventLog

# --- validation (shared by order validation and the engine) --------------------


def check_owned_settled(island: Island | None, player_id: int) -> list[str]:
    if island is None:
        return ["no such island"]
    if island.owner != player_id or not island.settled:
        return [f"{island.name} is not your island"]
    return []


def check_build(island: Island, btype: str, balance: Balance) -> list[str]:
    bdef = balance.buildings.get(btype)
    if bdef is None:
        return [f"unknown building '{btype}'"]
    errors: list[str] = []
    if len(island.build_queue) >= balance.max_queue:
        errors.append(f"build queue is full ({balance.max_queue})")
    if slots_used(island) >= slots_total(island, balance):
        errors.append(f"no free building slots on {island.name}")
    if bdef.gather is not None:
        g = bdef.gather
        if g.source == "fertility" and island.fertility <= 0:
            errors.append(f"{island.name} has no fertile land")
        elif g.source == "fishing" and island.fishing <= 0:
            errors.append(f"{island.name} has no fishing grounds")
        elif g.source == "deposit" and island.deposits.get(g.resource, 0) <= 0:
            errors.append(f"{island.name} has no {g.resource} deposit")
    if bdef.requires_building and not has_building(island, bdef.requires_building):
        errors.append(f"requires a completed {bdef.requires_building}")
    return errors


def _queued_for(island: Island, building_id: int) -> bool:
    return any(p.building_id == building_id for p in island.build_queue)


def check_upgrade(island: Island, building_id: int, balance: Balance) -> list[str]:
    b = island.buildings.get(building_id)
    if b is None:
        return ["no such building on this island"]
    errors: list[str] = []
    target = b.level + 1
    if target > balance.max_level():
        errors.append(f"{b.type} is already at max level")
    elif island.hall_level < required_hall_level(target, balance):
        errors.append(
            f"level {target} requires Governor's Hall level {required_hall_level(target, balance)}"
        )
    if _queued_for(island, building_id):
        errors.append("this building already has a queued project")
    if len(island.build_queue) >= balance.max_queue:
        errors.append(f"build queue is full ({balance.max_queue})")
    return errors


def check_demolish(island: Island, building_id: int, balance: Balance) -> list[str]:
    errors: list[str] = []
    if building_id not in island.buildings:
        errors.append("no such building on this island")
    elif _queued_for(island, building_id):
        errors.append("this building already has a queued project")
    if len(island.build_queue) >= balance.max_queue:
        errors.append(f"build queue is full ({balance.max_queue})")
    return errors


def check_hall_upgrade(island: Island, balance: Balance) -> list[str]:
    target = island.hall_level + 1
    errors: list[str] = []
    if target not in balance.hall_upgrades:
        errors.append("Governor's Hall is already at max level")
    if any(p.kind == "hall_upgrade" for p in island.build_queue):
        errors.append("a Hall upgrade is already queued")
    if len(island.build_queue) >= balance.max_queue:
        errors.append(f"build queue is full ({balance.max_queue})")
    return errors


def check_ship(island: Island, cls: str, balance: Balance) -> list[str]:
    sdef = balance.ships.get(cls)
    if sdef is None:
        return [f"unknown ship class '{cls}'"]
    errors: list[str] = []
    if sdef.requires_faction:
        errors.append(f"{cls} can only be built by the {sdef.requires_faction} faction")
    if shipyard_level(island) < sdef.shipyard_level:
        errors.append(f"{cls} requires a Shipyard of level {sdef.shipyard_level}")
    if len(island.ship_queue) >= balance.max_queue:
        errors.append(f"shipyard queue is full ({balance.max_queue})")
    return errors


# --- enqueueing ----------------------------------------------------------------


def enqueue_build(world: World, island: Island, btype: str) -> Project:
    p = Project(kind="build", target=btype, building_id=world.new_id(), level=1)
    island.build_queue.append(p)
    return p


def enqueue_upgrade(island: Island, building_id: int) -> Project:
    b = island.buildings[building_id]
    p = Project(kind="upgrade", target=b.type, building_id=building_id, level=b.level + 1)
    island.build_queue.append(p)
    return p


def enqueue_demolish(island: Island, building_id: int) -> Project:
    b = island.buildings[building_id]
    p = Project(kind="demolish", target=b.type, building_id=building_id, level=b.level)
    island.build_queue.append(p)
    return p


def enqueue_hall_upgrade(island: Island) -> Project:
    p = Project(kind="hall_upgrade", target="governors_hall", level=island.hall_level + 1)
    island.build_queue.append(p)
    return p


def enqueue_ship(island: Island, cls: str, name: str | None) -> Project:
    p = Project(kind="ship", target=cls, name=name)
    island.ship_queue.append(p)
    return p


# --- costs and times -----------------------------------------------------------


def project_cost(p: Project, island: Island, balance: Balance) -> dict[str, int]:
    if p.kind == "build":
        return level_cost(balance.buildings[p.target], 1, balance)
    if p.kind == "upgrade":
        return level_cost(balance.buildings[p.target], p.level, balance)
    if p.kind == "hall_upgrade":
        return dict(balance.hall_upgrades[p.level].cost)
    if p.kind == "ship":
        return dict(balance.ships[p.target].cost)
    return {}  # demolish is free


def project_time(p: Project, island: Island, balance: Balance) -> int:
    if p.kind == "build":
        return balance.buildings[p.target].build_time
    if p.kind == "upgrade":
        return balance.buildings[p.target].build_time
    if p.kind == "hall_upgrade":
        return balance.hall_upgrades[p.level].build_time
    if p.kind == "demolish":
        return balance.demolish_time
    if p.kind == "ship":
        base = balance.ships[p.target].build_time
        speed = balance.buildings["shipyard"].ship_build_speed.get(shipyard_level(island), 1000)
        return max(1, -(-(base * speed) // 1000))  # ceil
    raise ValueError(p.kind)


# --- advancing -----------------------------------------------------------------


def _start_if_possible(
    p: Project, island: Island, balance: Balance, log: EventLog, bank: Player | None = None
) -> bool:
    if p.started:
        return True
    # Re-check prerequisites that may have changed since queueing.
    if p.kind == "upgrade" and island.hall_level < required_hall_level(p.level, balance):
        log.add(
            island.owner,
            CRITICAL,
            f"{island.name}: upgrade of {p.target} waits for a higher Hall level",
        )
        return False
    if p.kind in ("upgrade", "demolish") and p.building_id not in island.buildings:
        return False
    cost = project_cost(p, island, balance)
    missing = can_pay(island, cost, bank)
    if missing:
        log.add(
            island.owner,
            CRITICAL,
            f"{island.name}: {describe(p)} is waiting for {', '.join(missing)}",
            island=island.id,
            missing=missing,
        )
        return False
    pay(island, cost, bank)
    p.started = True
    p.remaining = project_time(p, island, balance)
    log.add(
        island.owner,
        RESULTS,
        f"{island.name}: started {describe(p)} "
        + ("(finishes this Tide)" if p.remaining == 1 else f"({p.remaining} Tides)"),
        island=island.id,
    )
    return True


def describe(p: Project) -> str:
    nice = p.target.replace("_", " ")
    if p.kind == "build":
        return f"building a {nice}"
    if p.kind == "upgrade":
        return f"upgrading {nice} to L{p.level}"
    if p.kind == "demolish":
        return f"demolishing {nice}"
    if p.kind == "hall_upgrade":
        return f"upgrading the Governor's Hall to L{p.level}"
    return f"building a {nice}" + (f" '{p.name}'" if p.name else "")


def _complete_building_project(p: Project, island: Island, balance: Balance, log: EventLog) -> None:
    if p.kind == "build":
        assert p.building_id is not None
        island.buildings[p.building_id] = Building(p.building_id, p.target, 1)
        log.add(
            island.owner,
            RESULTS,
            f"{island.name}: {p.target.replace('_', ' ')} completed",
            island=island.id,
        )
    elif p.kind == "upgrade":
        assert p.building_id is not None
        b = island.buildings.get(p.building_id)
        if b is not None:
            b.level = p.level
            log.add(
                island.owner,
                RESULTS,
                f"{island.name}: {b.type.replace('_', ' ')} upgraded to L{b.level}",
            )
    elif p.kind == "demolish":
        assert p.building_id is not None
        b = island.buildings.pop(p.building_id, None)
        if b is not None:
            refund = demolish_refund(balance.buildings[b.type], b.level, balance)
            for res, amt in refund.items():
                add_goods(island.storage, res, amt)
            log.add(island.owner, RESULTS, f"{island.name}: {b.type.replace('_', ' ')} demolished")
    elif p.kind == "hall_upgrade":
        island.hall_level = p.level
        log.add(island.owner, RESULTS, f"{island.name}: Governor's Hall upgraded to L{p.level}")


def advance_build_queue(
    island: Island, balance: Balance, log: EventLog, bank: Player | None = None
) -> None:
    """One project at a time: start the head of the queue if needed, then progress it."""
    # Drop projects whose building no longer exists (e.g. demolished meanwhile).
    island.build_queue = [
        p
        for p in island.build_queue
        if not (p.kind in ("upgrade", "demolish") and p.building_id not in island.buildings)
    ]
    if not island.build_queue:
        return
    head = island.build_queue[0]
    if not _start_if_possible(head, island, balance, log, bank):
        return
    head.remaining -= 1
    if head.remaining <= 0:
        island.build_queue.pop(0)
        _complete_building_project(head, island, balance, log)


def advance_ship_queue(
    world: World, island: Island, balance: Balance, log: EventLog, bank: Player | None = None
) -> None:
    """Up to one ship per Shipyard is under construction at once."""
    yards = shipyard_count(island)
    if yards == 0 or not island.ship_queue:
        return
    active = island.ship_queue[:yards]
    finished: list[Project] = []
    for p in active:
        if not _start_if_possible(p, island, balance, log, bank):
            continue
        p.remaining -= 1
        if p.remaining <= 0:
            finished.append(p)
    for p in finished:
        island.ship_queue.remove(p)
        launch_ship(world, island, p.target, p.name, balance, log)


def launch_ship(
    world: World, island: Island, cls: str, name: str | None, balance: Balance, log: EventLog | None
) -> Fleet:
    """Create a new ship in its own docked fleet, crewed from the island's pop."""
    sdef = balance.ships[cls]
    crew = min(sdef.crew, island.pop)
    island.pop -= crew
    ship_id = world.new_id()
    ship_name = name or f"{cls.replace('_', ' ').title()} {ship_id}"
    ship = Ship(ship_id, cls, ship_name, sdef.hull, crew)
    fleet = Fleet(
        id=world.new_id(),
        owner=island.owner if island.owner is not None else 0,
        name=ship_name,
        q=island.q,
        r=island.r,
        home_island=island.id,
        docked_island=island.id,
    )
    fleet.ships[ship.id] = ship
    world.fleets[fleet.id] = fleet
    if log is not None:
        note = "" if crew == sdef.crew else f" (undermanned: {crew}/{sdef.crew} crew)"
        log.add(island.owner, RESULTS, f"{island.name}: launched {ship_name}{note}", fleet=fleet.id)
    return fleet
