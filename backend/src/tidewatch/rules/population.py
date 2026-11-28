"""Food, growth, starvation and happiness (Tide phase 10; docs/04 4.2)."""

from __future__ import annotations

from dataclasses import dataclass

from tidewatch.balance import Balance
from tidewatch.fixed import fp, mul, scale_int
from tidewatch.model import Fleet, Island, World
from tidewatch.rules.buildings import housing_cap, take_goods


@dataclass
class CrewFeeding:
    fleet_id: int
    needed: int
    from_cargo: int
    from_home: int
    shortfall: int
    crew_lost: int


@dataclass
class PopResult:
    pop_before: int
    pop_after: int
    food_needed: int
    food_eaten: int
    crew_food_from_island: int
    food_flow: int  # this Tide's food production minus all food demand on the island
    starving: bool
    grew: int
    spice_eaten: int
    happiness_before: int
    happiness_after: int


def feed_crews(world: World, balance: Balance) -> list[CrewFeeding]:
    """Feed every fleet's crew (and colonists aboard).

    Food comes from the home island first (its supply line), and only from the hold when
    home can't cover it, so cargo such as a colony's Founding Kit isn't eaten on the way.
    """
    per_head = fp(balance.population["crew_food_per_head"])
    starve_rate = fp(balance.population["crew_starvation_rate"])
    results: list[CrewFeeding] = []
    for _, fleet in sorted(world.fleets.items()):
        crew = sum(s.crew for s in fleet.ships.values()) + fleet.colonists
        needed = crew * per_head
        from_home = 0
        home = world.islands.get(fleet.home_island)
        if home is not None and home.owner == fleet.owner:
            from_home = take_goods(home.storage, "food", needed)
        from_cargo = take_goods(fleet.cargo, "food", needed - from_home)
        shortfall = needed - from_cargo - from_home
        lost = 0
        if shortfall > 0:
            lost = _starve_crew(fleet, starve_rate)
        results.append(CrewFeeding(fleet.id, needed, from_cargo, from_home, shortfall, lost))
    return results


def _starve_crew(fleet: Fleet, rate: int) -> int:
    lost = 0
    for _, ship in sorted(fleet.ships.items()):
        if ship.crew <= 0:
            continue
        n = max(1, scale_int(ship.crew, rate))
        n = min(n, ship.crew)
        ship.crew -= n
        lost += n
    return lost


def happiness_target(
    island: Island,
    balance: Balance,
    *,
    starving: bool,
    spice_ok: bool,
    overcrowded: bool,
    unpaid_upkeep: bool,
    extra_islands: int,
) -> int:
    h = balance.population["happiness"]
    target = int(h["default"])
    if spice_ok:
        target += int(h["spice"])
    if starving:
        target += int(h["starvation"])
    if overcrowded:
        target += int(h["overcrowding"])
    if unpaid_upkeep:
        target += int(h["unpaid_upkeep"])
    target -= extra_islands * balance.governance_happiness_penalty
    return max(0, min(100, target))


def update_population(
    island: Island,
    balance: Balance,
    *,
    food_produced: int,
    crew_food_from_island: int,
    extra_islands: int,
    tide: int,
    growth_bonus: int = 0,
    happiness_bonus: int = 0,
) -> PopResult:
    p = balance.population
    pop_before = island.pop
    hap_before = island.happiness
    per_pop = fp(p["food_per_pop"])

    need = island.pop * per_pop
    eaten = take_goods(island.storage, "food", need)
    starving = eaten < need

    spice_need = island.pop * fp(p["spice_per_pop"])
    spice_eaten = 0
    spice_ok = False
    if island.pop > 0 and island.storage.get("spice", 0) >= spice_need > 0:
        spice_eaten = take_goods(island.storage, "spice", spice_need)
        spice_ok = True

    demand = need + crew_food_from_island
    flow = food_produced - demand
    cap = housing_cap(island, balance)
    unrest = island.happiness < int(p["happiness"]["effects"]["unrest_threshold"])

    grew = 0
    if starving:
        loss = max(1, scale_int(island.pop, fp(p["starvation_rate"])))
        island.pop = max(0, island.pop - loss)
    elif island.pop > cap:
        loss = max(1, scale_int(island.pop, fp(p["overcrowding_rate"])))
        island.pop = max(cap, island.pop - loss)
    elif (
        island.pop > 0
        and island.pop < cap
        and not unrest
        and demand > 0
        and (
            flow >= mul(demand, fp(p["growth_surplus_threshold"]))
            # Stockpiled food also supports growth, as long as stores aren't shrinking.
            or (
                flow >= 0 and island.storage.get("food", 0) >= demand * int(p["growth_stock_tides"])
            )
        )
    ):
        rate = fp(p["growth_rate"]) + (fp(p["spice_growth_bonus"]) if spice_ok else 0)
        rate += growth_bonus
        grew = max(int(p["growth_min"]), scale_int(island.pop, rate))
        grew = min(grew, cap - island.pop)
        island.pop += grew

    unpaid = island.flags.get("unpaid_upkeep_tide", -1) == tide - 1
    ravaged = island.flags.get("ravaged_until", -1) > tide
    target = happiness_target(
        island,
        balance,
        starving=starving,
        spice_ok=spice_ok,
        overcrowded=pop_before > cap,
        unpaid_upkeep=unpaid,
        extra_islands=extra_islands,
    )
    target = max(0, min(100, target + happiness_bonus))
    if ravaged:
        target = max(0, target + int(balance.combat["raid"]["ravaged_happiness"]))
    bc = balance.combat["blockade"]
    blockade = island.flags.get("blockade_tides", 0) - int(bc["starve_after"]) + 1
    if blockade > 0:
        # Each Tide of blockade past the threshold pushes happiness down further.
        target = max(0, target + min(8, blockade) * int(bc["happiness_per_tide"]))
    step = int(p["happiness"]["step"])
    if island.happiness < target:
        island.happiness = min(target, island.happiness + step)
    elif island.happiness > target:
        island.happiness = max(target, island.happiness - step)

    return PopResult(
        pop_before=pop_before,
        pop_after=island.pop,
        food_needed=need,
        food_eaten=eaten,
        crew_food_from_island=crew_food_from_island,
        food_flow=flow,
        starving=starving,
        grew=grew,
        spice_eaten=spice_eaten,
        happiness_before=hap_before,
        happiness_after=island.happiness,
    )
