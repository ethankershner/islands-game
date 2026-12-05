from __future__ import annotations

from tidewatch.balance import Balance
from tidewatch.fixed import fp
from tidewatch.hexgrid import distance
from tidewatch.model import World
from tidewatch.worldgen import generate_world


def test_same_seed_same_world(balance: Balance) -> None:
    a = generate_world(7, balance, players=2).to_json()
    b = generate_world(7, balance, players=2).to_json()
    assert a == b
    assert generate_world(8, balance, players=2).to_json() != a


def test_islands_are_spaced_and_inside_the_storm(world: World, balance: Balance) -> None:
    gap = int(balance.worldgen["min_island_distance"])
    isls = list(world.islands.values())
    assert len(isls) >= 40
    for i, a in enumerate(isls):
        assert distance(a.hex, (0, 0)) < world.radius
        for b in isls[i + 1 :]:
            assert distance(a.hex, b.hex) >= gap


def test_interdependence_rules(world: World, balance: Balance) -> None:
    ship_set = set(balance.worldgen["shipbuilding_set"])
    for isl in world.islands.values():
        assert sum(1 for r in isl.deposits if r in ship_set) <= 2, isl.name
        if isl.size == "islet":
            assert "spice" not in isl.deposits
    present = {r for isl in world.islands.values() for r in isl.deposits}
    assert set(balance.worldgen["deposit_weights"]) <= present


def test_spawn_islands_meet_requirements(world: World, balance: Balance) -> None:
    homes = [i for i in world.islands.values() if i.is_home]
    assert len(homes) == 3
    spawnable = homes + [i for i in world.islands.values() if i.spawn]
    assert len(spawnable) >= int(balance.worldgen["spawn"]["open_spawn_islands"]) + 3
    for isl in spawnable:
        assert isl.size == "medium"
        assert isl.fertility >= fp(0.8)
        assert isl.fishing >= fp(0.8)
        assert "timber" in isl.deposits or "stone" in isl.deposits


def test_starting_package(world: World, balance: Balance) -> None:
    for pid, player in world.players.items():
        home = world.islands[player.home_island]  # type: ignore[index]
        types = sorted(b.type for b in home.buildings.values())
        for t in ("farm", "fishery", "harbor", "housing"):
            assert t in types
        assert any(t in types for t in ("lumber_camp", "quarry"))
        assert home.pop == 40
        assert home.treasury == fp(500)
        assert len(world.fleets_of(pid)) == 2


def test_every_size_appears_including_huge(world: World, balance: Balance) -> None:
    from tidewatch.rules.buildings import slots_total

    sizes = {i.size for i in world.islands.values()}
    assert sizes == {"islet", "small", "medium", "large", "huge"}
    huge = next(i for i in world.islands.values() if i.size == "huge")
    assert slots_total(huge, balance) == 15 and len(huge.deposits) >= 3
