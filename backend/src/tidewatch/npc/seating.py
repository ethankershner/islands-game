"""Seating NPC Captains at world creation (docs/10 10.0)."""

from __future__ import annotations

from typing import Any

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
    form_npc_factions(world, balance, seed)


def form_npc_factions(world: World, balance: Balance, seed: int) -> None:
    """Group NPCs by neighbourhood into Kingdoms and Commonwealths (docs/10 10.0)."""
    from tidewatch.hexgrid import distance
    from tidewatch.model import Faction

    cfg = balance.npc["factions"]
    npcs = [p for _, p in sorted(world.players.items()) if p.kind == "npc" and p.home_island]
    if len(npcs) < 4:
        return
    rng = Rng(seed, "npc", "factions")
    k = max(2, len(npcs) // int(cfg["npcs_per_faction"]))
    homes = {p.id: world.islands[p.home_island] for p in npcs}  # type: ignore[index]
    # Farthest-point seeds, then nearest-seed assignment.
    seeds = [npcs[0]]
    while len(seeds) < k:
        seeds.append(
            max(
                (p for p in npcs if p not in seeds),
                key=lambda p: (
                    min(distance(homes[p.id].hex, homes[s.id].hex) for s in seeds),
                    -p.id,
                ),
            )
        )
    groups: dict[int, list[Any]] = {s.id: [] for s in seeds}
    for p in npcs:
        if rng.chance(fp(cfg["independent_share"])) and p not in seeds:
            continue
        s = min(seeds, key=lambda s: (distance(homes[p.id].hex, homes[s.id].hex), s.id))
        groups[s.id].append(p)
    for i, (sid, members) in enumerate(sorted(groups.items())):
        if not members:
            continue
        ftype = "commonwealth" if i % 2 == 1 and len(members) >= 3 else "kingdom"
        base = homes[sid].name
        name = f"{base} Commonwealth" if ftype == "commonwealth" else f"Kingdom of {base}"
        leader = None
        if ftype == "kingdom":
            leader = max(
                members,
                key=lambda p: (
                    p.npc["archetype"] == "warlord",
                    p.npc["traits"]["aggression"],
                    -p.id,
                ),
            ).id
        lo, hi = cfg["kingdom_tax"]
        tax = (
            fp(cfg["commonwealth_tax"])
            if ftype == "commonwealth"
            else rng.fp_between(fp(lo), fp(hi))
        )
        fac = Faction(
            id=world.new_id(),
            name=name,
            type=ftype,
            members=[m.id for m in members],
            leader=leader,
            tax_rate=(tax // 10) * 10,
            founded_tide=0,
            state="active",
        )
        world.factions[fac.id] = fac
        for m in members:
            m.faction = fac.id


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
