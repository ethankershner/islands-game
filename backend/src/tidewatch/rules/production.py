"""Worker assignment and production (Tide phase 8; docs/04 4.2-4.3, 4.7)."""

from __future__ import annotations

from dataclasses import dataclass, field

from tidewatch.balance import Balance
from tidewatch.fixed import Q, fp, mul, ratio
from tidewatch.model import Island
from tidewatch.rules import blockade
from tidewatch.rules.buildings import add_goods, output_mult, storage_cap, workers_needed


@dataclass
class ProductionResult:
    gathered: dict[str, int] = field(default_factory=dict)
    consumed: dict[str, int] = field(default_factory=dict)
    produced: dict[str, int] = field(default_factory=dict)  # refined outputs
    wasted: dict[str, int] = field(default_factory=dict)
    workers_used: int = 0
    workers_short: int = 0
    modifier: int = Q

    @property
    def food(self) -> int:
        return self.gathered.get("food", 0) + self.produced.get("food", 0)


def worker_priority(island: Island, balance: Balance) -> list[str]:
    order = list(island.priorities) if island.priorities else list(balance.default_worker_priority)
    # Any category not listed goes last, in balance order.
    for cat in balance.default_worker_priority:
        if cat not in order:
            order.append(cat)
    return order


def assign_workers(island: Island, balance: Balance) -> tuple[int, int]:
    """Assign pop to buildings by category priority, then by building id.

    Returns (workers_used, workers_short).
    """
    free = island.pop
    short = 0
    for b in island.buildings.values():
        b.workers = 0
    for cat in worker_priority(island, balance):
        for _, b in sorted(island.buildings.items()):
            bdef = balance.buildings[b.type]
            if bdef.category != cat:
                continue
            need = workers_needed(bdef, b.level, balance)
            got = min(need, free)
            b.workers = got
            free -= got
            short += need - got
    return island.pop - free, short


def production_modifier(
    island: Island, balance: Balance, extra_islands: int, tide: int = 0, faction_bonus: int = 0
) -> int:
    """Combined happiness and overextension modifier (fixed-point, min 0)."""
    eff = balance.population["happiness"]["effects"]
    mod = Q
    if island.happiness < int(eff["unrest_threshold"]):
        mod += fp(eff["unrest_production"])
    elif island.happiness < int(eff["low_threshold"]):
        mod += fp(eff["low_production"])
    elif island.happiness > int(eff["high_threshold"]):
        mod += fp(eff["high_production"])
    mod += faction_bonus
    mod -= extra_islands * balance.governance_production_penalty
    if island.flags.get("ravaged_until", -1) > tide:
        mod += fp(balance.combat["raid"]["ravaged_production"])
    if island.flags.get("unrest_until", -1) > tide:
        mod += fp(balance.combat["occupation"]["unrest_production"])
    mod -= blockade.production_cut(island, balance)
    return max(0, mod)


def _source_mult(island: Island, source: str, resource: str) -> int:
    if source == "fertility":
        return island.fertility
    if source == "fishing":
        return island.fishing
    return island.deposits.get(resource, 0)


def run_production(
    island: Island,
    balance: Balance,
    extra_islands: int = 0,
    tide: int = 0,
    faction_bonus: int = 0,
) -> ProductionResult:
    """Gather raw goods, run processing in recipe order, then apply storage caps."""
    result = ProductionResult()
    result.workers_used, result.workers_short = assign_workers(island, balance)
    result.modifier = production_modifier(island, balance, extra_islands, tide, faction_bonus)
    mod = result.modifier

    # 1) Gathering.
    for _, b in sorted(island.buildings.items()):
        bdef = balance.buildings[b.type]
        if bdef.gather is None:
            continue
        need = workers_needed(bdef, b.level, balance)
        staffing = ratio(b.workers, need) if need else Q
        g = bdef.gather
        amount = mul(
            mul(mul(mul(g.base, output_mult(b.level, balance)), staffing), mod),
            _source_mult(island, g.source, g.resource),
        )
        if g.resource == "food" and island.flags.get("blockade_tides"):
            # A blockade stops the fishing and, Tide by Tide, eats into the harvest.
            if g.source == "fishing" and blockade.fishing_stopped(island, balance):
                amount = 0
            amount = mul(amount, blockade.food_modifier(island, balance))
        if amount > 0:
            add_goods(island.storage, g.resource, amount)
            add_goods(result.gathered, g.resource, amount)

    # 2) Processing, in recipe order; within a recipe, by building id.
    for recipe in balance.recipe_order:
        for _, b in sorted(island.buildings.items()):
            if b.type != recipe:
                continue
            bdef = balance.buildings[b.type]
            assert bdef.process is not None
            need = workers_needed(bdef, b.level, balance)
            staffing = ratio(b.workers, need) if need else Q
            batches = mul(mul(output_mult(b.level, balance), staffing), mod)  # fixed-point
            for res, per_batch in sorted(bdef.process.inputs.items()):
                available = island.storage.get(res, 0)
                batches = min(batches, ratio(available, per_batch))
            if batches <= 0:
                continue
            for res, per_batch in sorted(bdef.process.inputs.items()):
                used = mul(per_batch, batches)
                island.storage[res] = island.storage.get(res, 0) - used
                add_goods(result.consumed, res, used)
            for res, per_batch in sorted(bdef.process.outputs.items()):
                made = mul(per_batch, batches)
                add_goods(island.storage, res, made)
                add_goods(result.produced, res, made)

    # 3) Storage caps: anything above capacity is lost.
    cap = storage_cap(island, balance)
    for res in sorted(island.storage):
        if island.storage[res] > cap:
            add_goods(result.wasted, res, island.storage[res] - cap)
            island.storage[res] = cap
    return result
