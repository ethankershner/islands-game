"""Building levels, costs, capacities and goods-storage helpers."""

from __future__ import annotations

from tidewatch.balance import GOLD, Balance, BuildingDef
from tidewatch.fixed import Q, fp, mul
from tidewatch.model import Building, Island, Player


def level_cost(bdef: BuildingDef, level: int, balance: Balance) -> dict[str, int]:
    """Cost to build (level 1) or upgrade to ``level``."""
    if level <= 1:
        return dict(bdef.cost)
    up = balance.upgrade_levels[level]
    cost = {k: v * up.cost_mult for k, v in bdef.cost.items()}
    for k, v in up.extra_cost.items():
        cost[k] = cost.get(k, 0) + v
    return cost


def workers_needed(bdef: BuildingDef, level: int, balance: Balance) -> int:
    if level <= 1:
        return bdef.workers
    return (bdef.workers * balance.upgrade_levels[level].workers_mult) // Q


def output_mult(level: int, balance: Balance) -> int:
    if level <= 1:
        return Q
    return balance.upgrade_levels[level].output_mult


def required_hall_level(level: int, balance: Balance) -> int:
    if level <= 1:
        return 1
    return balance.upgrade_levels[level].hall_level


def buildings_of_type(island: Island, btype: str) -> list[Building]:
    return [b for _, b in sorted(island.buildings.items()) if b.type == btype]


def has_building(island: Island, btype: str) -> bool:
    return any(b.type == btype for b in island.buildings.values())


def slots_used(island: Island) -> int:
    """Completed buildings plus queued new buildings (they reserve a slot)."""
    queued = sum(1 for p in island.build_queue if p.kind == "build")
    return len(island.buildings) + queued


def slots_total(island: Island, balance: Balance) -> int:
    bonus = sum(
        balance.hall_upgrades[lvl].slot_bonus
        for lvl in range(2, island.hall_level + 1)
        if lvl in balance.hall_upgrades
    )
    return balance.sizes[island.size].slots + bonus


def housing_cap(island: Island, balance: Balance) -> int:
    cap = balance.sizes[island.size].base_housing if island.settled else 0
    for b in island.buildings.values():
        bdef = balance.buildings[b.type]
        if bdef.housing:
            cap += bdef.housing.get(b.level, 0)
    return cap


def storage_cap(island: Island, balance: Balance) -> int:
    """Per-resource storage capacity (fixed-point)."""
    cap = balance.hall_storage if island.settled else 0
    for b in island.buildings.values():
        bdef = balance.buildings[b.type]
        if bdef.storage:
            cap += bdef.storage.get(b.level, 0)
    return cap


def commerce_mult(island: Island, balance: Balance) -> int:
    best = Q
    for b in island.buildings.values():
        cm = balance.buildings[b.type].commerce_mult
        if cm is not None and cm > best:
            best = cm
    return best


def shipyard_level(island: Island) -> int:
    levels = [b.level for b in island.buildings.values() if b.type == "shipyard"]
    return max(levels) if levels else 0


def shipyard_count(island: Island) -> int:
    return sum(1 for b in island.buildings.values() if b.type == "shipyard")


def upkeep(island: Island, balance: Balance) -> int:
    """Gold upkeep per Tide for the island's completed buildings (fixed-point)."""
    return sum(b.level for b in island.buildings.values()) * balance.upkeep_per_level


def demolish_refund(bdef: BuildingDef, level: int, balance: Balance) -> dict[str, int]:
    cost = level_cost(bdef, level, balance)
    return {k: mul(v, balance.demolish_refund) for k, v in cost.items() if k != GOLD}


# --- goods ---------------------------------------------------------------------


def can_pay(island: Island, cost: dict[str, int], bank: Player | None = None) -> list[str]:
    """Return a list of shortfalls (empty if the island can pay).

    ``bank`` is the owner's account when the island can reach the Bank (``bank_for``).
    """
    missing: list[str] = []
    for res, amount in sorted(cost.items()):
        if res == GOLD:
            have = island.treasury + (bank.bank_gold if bank is not None else 0)
        else:
            have = island.storage.get(res, 0)
        if have < amount:
            missing.append(res)
    return missing


def bank_for(island: Island, owner: Player | None) -> Player | None:
    """The owner's Bank account, if this island can reach it (has a Counting House)."""
    if owner is not None and has_building(island, "counting_house"):
        return owner
    return None


def pay(island: Island, cost: dict[str, int], bank: Player | None = None) -> None:
    """Pay a cost from storage; gold comes from the treasury first, then the Bank."""
    for res, amount in cost.items():
        if res == GOLD:
            from_treasury = min(island.treasury, amount)
            island.treasury -= from_treasury
            rest = amount - from_treasury
            if rest:
                if bank is None or bank.bank_gold < rest:
                    raise AssertionError(f"island {island.id} cannot pay {amount} gold")
                bank.bank_gold -= rest
        else:
            island.storage[res] = island.storage.get(res, 0) - amount
            if island.storage[res] < 0:
                raise AssertionError(f"negative storage of {res} on island {island.id}")


def add_goods(store: dict[str, int], res: str, amount: int) -> None:
    store[res] = store.get(res, 0) + amount


def take_goods(store: dict[str, int], res: str, amount: int) -> int:
    """Take up to ``amount``; return how much was actually taken."""
    have = store.get(res, 0)
    taken = min(have, amount)
    store[res] = have - taken
    return taken


def units(n: int) -> int:
    """Whole units to fixed-point (for readability in rules code)."""
    return fp(n)
