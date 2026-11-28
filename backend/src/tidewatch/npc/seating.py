"""Seating NPC Captains at world creation (docs/10 10.0)."""

from __future__ import annotations

from tidewatch.balance import Balance
from tidewatch.fixed import Q, fp
from tidewatch.model import Island, World
from tidewatch.rng import Rng
from tidewatch.rules.spawn import add_player, settle_home


def _names(seed: int, balance: Balance, n: int) -> list[str]:
    rng = Rng(seed, "npc", "names")
    first = [str(x) for x in balance.npc["names"]["first"]]
    last = [str(x) for x in balance.npc["names"]["last"]]
    combos = [f"{f} {lname}" for f in first for lname in last]
    rng.shuffle(combos)
    return [combos[i % len(combos)] + ("" if i < len(combos) else f" {i}") for i in range(n)]


def seat_npcs(world: World, balance: Balance, islands: list[Island], seed: int) -> None:
    weights = [(str(k), int(v)) for k, v in balance.npc["archetype_weights"].items()]
    names = _names(seed, balance, len(islands))
    for idx, isl in enumerate(islands):
        rng = Rng(seed, "npc", "seat", idx)
        archetype = rng.weighted_choice(weights)
        traits = {str(t): rng.randint(0, Q) for t in balance.npc["traits"]}
        player = add_player(world, names[idx], kind="npc")
        player.npc = {"archetype": archetype, "traits": traits, "memory": {}}
        settle_home(world, player, isl, balance)
    world.seats = len(islands)


def vigor(world: World, balance: Balance) -> int:
    """World-wide NPC ambition, fixed-point 0..1000 (docs/10 10.0)."""
    if world.seats <= 0:
        return Q
    humans = sum(
        1 for p in world.players.values() if p.kind in ("human", "test") and p.state == "active"
    )
    floor = fp(balance.npc["vigor"]["floor"])
    v = Q - (humans * Q) // world.seats
    return max(floor, min(Q, v))
