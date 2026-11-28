from __future__ import annotations

from conftest import first_player, home_of

from tidewatch.balance import Balance
from tidewatch.fixed import fp
from tidewatch.model import Building, Island, World
from tidewatch.rules.buildings import housing_cap, storage_cap
from tidewatch.rules.economy import run_economy
from tidewatch.rules.population import feed_crews, update_population
from tidewatch.rules.production import assign_workers, run_production


def _bare_island(balance: Balance, **kw) -> Island:
    isl = Island(
        id=1,
        name="Test",
        q=0,
        r=0,
        size="medium",
        terrain="flat",
        fertility=fp(1),
        fishing=fp(1),
        deposits={"timber": fp(1)},
        harbor_quality="fair",
        owner=1,
        settled=True,
        hall_level=1,
        pop=50,
    )
    for k, v in kw.items():
        setattr(isl, k, v)
    return isl


def test_farm_output_scales_with_fertility(balance: Balance) -> None:
    isl = _bare_island(balance, fertility=fp(0.8))
    isl.buildings[10] = Building(10, "farm")
    res = run_production(isl, balance)
    assert res.gathered["food"] == fp(20)


def test_understaffed_building_produces_proportionally(balance: Balance) -> None:
    isl = _bare_island(balance, pop=5)
    isl.buildings[10] = Building(10, "farm")  # needs 10 workers
    res = run_production(isl, balance)
    assert res.workers_short == 5
    assert res.gathered["food"] == fp(12.5)


def test_worker_priority_food_first(balance: Balance) -> None:
    isl = _bare_island(balance, pop=12)
    isl.buildings[10] = Building(10, "lumber_camp")
    isl.buildings[11] = Building(11, "farm")
    assign_workers(isl, balance)
    assert isl.buildings[11].workers == 10
    assert isl.buildings[10].workers == 2
    isl.priorities = ["raw", "food"]
    assign_workers(isl, balance)
    assert isl.buildings[10].workers == 8
    assert isl.buildings[11].workers == 4


def test_processing_limited_by_inputs(balance: Balance) -> None:
    isl = _bare_island(balance, storage={"timber": fp(10)})
    isl.buildings[10] = Building(10, "sawmill")
    res = run_production(isl, balance)
    # half a batch: 10 timber -> 5 planks
    assert res.produced["planks"] == fp(5)
    assert isl.storage["timber"] == 0


def test_storage_cap_wastes_excess(balance: Balance) -> None:
    isl = _bare_island(balance, storage={"food": fp(495)})
    isl.buildings[10] = Building(10, "farm")
    res = run_production(isl, balance)
    assert isl.storage["food"] == storage_cap(isl, balance) == fp(500)
    assert res.wasted["food"] == fp(20)


def test_level_two_output(balance: Balance) -> None:
    isl = _bare_island(balance)
    isl.buildings[10] = Building(10, "farm", level=2)
    res = run_production(isl, balance)
    assert isl.buildings[10].workers == 15
    assert res.gathered["food"] == fp(45)


def test_starting_island_has_food_surplus_and_grows(world: World, balance: Balance) -> None:
    """Regression test for the starting food bug (crews were not counted)."""
    pid = first_player(world)
    home = home_of(world, pid)
    prod = run_production(home, balance)
    crews = feed_crews(world, balance)
    from_home = sum(c.from_home for c in crews if world.fleets[c.fleet_id].home_island == home.id)
    assert from_home == fp(10)  # 20 crew x 0.5
    pop = update_population(
        home,
        balance,
        food_produced=prod.food,
        crew_food_from_island=from_home,
        extra_islands=0,
        tide=1,
    )
    assert pop.food_flow > 0
    assert not pop.starving
    assert pop.grew >= 1


def test_starvation_shrinks_pop(balance: Balance) -> None:
    isl = _bare_island(balance, pop=40, storage={})
    res = update_population(
        isl, balance, food_produced=0, crew_food_from_island=0, extra_islands=0, tide=1
    )
    assert res.starving
    assert isl.pop == 38
    assert isl.happiness < 60


def test_growth_capped_by_housing(balance: Balance) -> None:
    isl = _bare_island(balance, pop=40, storage={"food": fp(400)})
    cap = housing_cap(isl, balance)
    assert cap == 40  # medium base housing, no Housing building
    res = update_population(
        isl, balance, food_produced=fp(100), crew_food_from_island=0, extra_islands=0, tide=1
    )
    assert res.grew == 0
    assert isl.pop == 40


def test_commerce_and_upkeep(world: World, balance: Balance) -> None:
    pid = first_player(world)
    home = home_of(world, pid)
    before = home.treasury
    led = run_economy(world, balance, tide=1)[home.id]
    commerce = 40 * fp(balance.population["commerce_per_pop"])
    assert led.commerce == commerce
    assert led.building_upkeep == fp(5)  # five L1 buildings
    assert led.ship_upkeep == fp(6)  # sloop 2 + merchantman 4
    assert home.treasury == before + commerce - fp(11)


def test_unpaid_upkeep_flags_island(world: World, balance: Balance) -> None:
    home = home_of(world, first_player(world))
    home.treasury = 0
    home.pop = 0
    led = run_economy(world, balance, tide=3)[home.id]
    assert led.unpaid > 0
    assert home.flags["unpaid_upkeep_tide"] == 3
    assert home.treasury == 0
