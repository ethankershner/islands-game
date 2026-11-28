from __future__ import annotations

from conftest import first_player, home_of

from tidewatch.balance import Balance
from tidewatch.engine.tide import run_tide
from tidewatch.fixed import fp
from tidewatch.hexgrid import disk, distance
from tidewatch.model import World
from tidewatch.rules import orders as ords
from tidewatch.rules.buildings import level_cost
from tidewatch.rules.movement import is_open_sea


def _submit(world: World, balance: Balance, pid: int, order: dict) -> None:
    assert ords.validate(world, balance, pid, order) == []
    world.pending_orders.setdefault(pid, []).append(ords.normalize(world, balance, order))


def test_level_costs(balance: Balance) -> None:
    farm = balance.buildings["farm"]
    assert level_cost(farm, 1, balance) == {"timber": fp(20), "gold": fp(30)}
    assert level_cost(farm, 2, balance) == {"timber": fp(40), "gold": fp(60), "tools": fp(10)}


def test_build_pays_on_start_and_completes_after_build_time(world: World, balance: Balance) -> None:
    pid = first_player(world)
    home = home_of(world, pid)
    _submit(world, balance, pid, {"type": "build", "island": home.id, "building": "housing"})
    # Production (phase 8) runs before construction (phase 9), so measure stone, which the
    # starting island doesn't gather unless it has a quarry.
    has_quarry = any(b.type == "quarry" for b in home.buildings.values())
    stone = home.storage["stone"]
    run_tide(world, balance)  # Tide 1: queued and started (2 Tides), 1 left
    assert home.build_queue and home.build_queue[0].started
    assert home.build_queue[0].remaining == 1
    reserved = home.build_queue[0].building_id
    assert reserved not in home.buildings
    if not has_quarry:
        assert home.storage["stone"] == stone - fp(20)
    run_tide(world, balance)  # Tide 2: completes
    assert not home.build_queue
    assert reserved in home.buildings
    assert home.buildings[reserved].type == "housing"


def test_slots_and_requirements_are_enforced(world: World, balance: Balance) -> None:
    pid = first_player(world)
    home = home_of(world, pid)
    errs = ords.validate(
        world, balance, pid, {"type": "build", "island": home.id, "building": "shipyard"}
    )
    assert not any("requires a completed harbor" in e for e in errs)  # the start has a harbor
    if "ore" not in home.deposits:
        errs = ords.validate(
            world, balance, pid, {"type": "build", "island": home.id, "building": "mine"}
        )
        assert any("no ore deposit" in e for e in errs)
    # Fill every free slot (queued builds reserve slots), then any further build is rejected.
    from tidewatch.model import Project
    from tidewatch.rules.buildings import slots_total, slots_used

    assert slots_total(home, balance) == 9  # Medium home island
    for _ in range(slots_total(home, balance) - slots_used(home)):
        home.build_queue.append(Project(kind="build", target="housing"))
    errs = ords.validate(
        world, balance, pid, {"type": "build", "island": home.id, "building": "housing"}
    )
    assert any("no free building slots" in e for e in errs)


def test_hall_upgrade_adds_a_slot(world: World, balance: Balance) -> None:
    from tidewatch.rules.buildings import slots_total

    home = home_of(world, first_player(world))
    before = slots_total(home, balance)
    home.hall_level = 2
    assert slots_total(home, balance) == before + 1


def test_upgrade_needs_hall_level(world: World, balance: Balance) -> None:
    pid = first_player(world)
    home = home_of(world, pid)
    farm = next(b for b in home.buildings.values() if b.type == "farm")
    errs = ords.validate(
        world, balance, pid, {"type": "upgrade", "island": home.id, "building_id": farm.id}
    )
    assert any("Governor's Hall level 2" in e for e in errs)


def test_cannot_order_other_players_assets(world: World, balance: Balance) -> None:
    a, b = sorted(world.players)[:2]
    home_b = home_of(world, b)
    assert ords.validate(
        world, balance, a, {"type": "build", "island": home_b.id, "building": "farm"}
    )
    fleet_b = world.fleets_of(b)[0]
    assert ords.validate(world, balance, a, {"type": "move", "fleet": fleet_b.id, "to": [[0, 0]]})


def test_bad_orders_are_rejected(world: World, balance: Balance) -> None:
    pid = first_player(world)
    assert ords.validate(world, balance, pid, {"type": "launch_rocket"})
    assert ords.validate(world, balance, pid, {"type": "build", "island": "x", "building": "farm"})
    fleet = world.fleets_of(pid)[0]
    assert ords.validate(world, balance, pid, {"type": "move", "fleet": fleet.id, "to": [[999, 0]]})
    assert ords.validate(
        world, balance, pid, {"type": "load", "fleet": fleet.id, "goods": {"gold": 5}}
    )


def test_fleet_sails_and_returns_home(world: World, balance: Balance) -> None:
    pid = first_player(world)
    home = home_of(world, pid)
    sloop = next(f for f in world.fleets_of(pid) if any(s.cls == "sloop" for s in f.ships.values()))
    # An open-sea hex exactly 8 hexes away.
    target = next(
        h for h in disk(8, home.hex) if distance(h, home.hex) == 8 and is_open_sea(world, h)
    )
    _submit(
        world,
        balance,
        pid,
        {"type": "move", "fleet": sloop.id, "to": [list(target), {"island": home.id}]},
    )
    run_tide(world, balance)  # speed 5: 5 hexes
    assert sloop.docked_island is None
    assert distance(sloop.hex, home.hex) >= 3
    for _ in range(5):
        run_tide(world, balance)
    assert sloop.docked_island == home.id
    assert sloop.hex == home.hex
    assert not sloop.path


def test_load_and_unload(world: World, balance: Balance) -> None:
    pid = first_player(world)
    home = home_of(world, pid)
    merchant = next(
        f for f in world.fleets_of(pid) if any(s.cls == "merchantman" for s in f.ships.values())
    )
    _submit(world, balance, pid, {"type": "load", "fleet": merchant.id, "goods": {"stone": 500}})
    stone = home.storage["stone"]
    run_tide(world, balance)
    assert merchant.cargo["stone"] == min(stone, fp(150))  # capacity 150
    _submit(world, balance, pid, {"type": "unload", "fleet": merchant.id, "goods": {"stone": 50}})
    run_tide(world, balance)
    assert merchant.cargo["stone"] == min(stone, fp(150)) - fp(50)


def test_ship_construction_takes_crew_from_pop(world: World, balance: Balance) -> None:
    from tidewatch.model import Building

    pid = first_player(world)
    home = home_of(world, pid)
    yard_id = world.new_id()
    home.buildings[yard_id] = Building(yard_id, "shipyard")
    home.storage.update(
        {"planks": fp(100), "canvas": fp(50), "resin": fp(20), "iron": fp(10), "cannon": fp(5)}
    )
    home.treasury = fp(1000)
    fleets_before = len(world.fleets_of(pid))
    _submit(
        world,
        balance,
        pid,
        {"type": "build_ship", "island": home.id, "class": "sloop", "name": "Gull"},
    )
    for _ in range(3):
        run_tide(world, balance)
    fleets = world.fleets_of(pid)
    assert len(fleets) == fleets_before + 1
    new = next(f for f in fleets if f.name == "Gull")
    assert next(iter(new.ships.values())).crew == 8
    assert new.docked_island == home.id
