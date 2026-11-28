"""Commerce income and upkeep (Tide phase 11; docs/04 4.4, docs/06 6.2)."""

from __future__ import annotations

from dataclasses import dataclass

from tidewatch.balance import Balance
from tidewatch.fixed import Q, fp, mul
from tidewatch.model import Island, World
from tidewatch.rules.buildings import commerce_mult, upkeep


@dataclass
class IslandLedger:
    island_id: int
    commerce: int = 0
    building_upkeep: int = 0
    ship_upkeep: int = 0
    paid: int = 0
    unpaid: int = 0

    @property
    def net(self) -> int:
        return self.commerce - self.paid


def commerce_income(island: Island, balance: Balance) -> int:
    base = island.pop * fp(balance.population["commerce_per_pop"])
    return mul(base, commerce_mult(island, balance))


def ship_upkeep_by_home(world: World, balance: Balance) -> dict[int, int]:
    totals: dict[int, int] = {}
    for _, fleet in sorted(world.fleets.items()):
        cost = sum(balance.ships[s.cls].upkeep for s in fleet.ships.values())
        totals[fleet.home_island] = totals.get(fleet.home_island, 0) + cost
    return totals


def run_economy(world: World, balance: Balance, tide: int) -> dict[int, IslandLedger]:
    ships = ship_upkeep_by_home(world, balance)
    ledgers: dict[int, IslandLedger] = {}
    for _, isl in sorted(world.islands.items()):
        if not isl.settled:
            continue
        led = IslandLedger(isl.id)
        led.commerce = commerce_income(isl, balance)
        isl.treasury += led.commerce
        from tidewatch.rules.factions import bonus

        led.building_upkeep = mul(
            upkeep(isl, balance), Q + bonus(world, balance, isl.owner, "building_upkeep")
        ) + isl.soldiers * fp(balance.combat["island"]["soldier_upkeep"])
        led.ship_upkeep = ships.get(isl.id, 0)
        due = led.building_upkeep + led.ship_upkeep
        led.paid = min(due, isl.treasury)
        led.unpaid = due - led.paid
        isl.treasury -= led.paid
        if led.unpaid > 0:
            isl.flags["unpaid_upkeep_tide"] = tide
        ledgers[isl.id] = led
    return ledgers
