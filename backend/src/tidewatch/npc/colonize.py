"""NPC colonization: how NPC Captains grow past one island (docs/10 10.0, docs/07 7.9).

Without this, every NPC filled its home island by about Tide 100 and then sat on a
growing pile of gold with nothing to spend it on (watched simulation, seed 77).

An NPC that wants to expand, while Vigor allows (no new colonies below 0.5):

1. **Wants a Shipyard** once the home is Hall L2 or nearly full, scored with the other
   buildings (higher for the last free slot, so it isn't crowded out); a full island at
   its top Hall level demolishes a peacetime leftover (a Barracks, Market, Warehouse...)
   to make room.
2. **Picks a target:** the best unclaimed island within reach, by size, deposits, land
   and fishing, minus distance and minus rival flags nearby.
3. **Builds a Settler's Barque**, then embarks 40 colonists and loads the Founding Kit
   (buying what it lacks through its usual trade "wants"), and moves charter-fee gold to
   the Bank if needed.
4. **Sails and colonizes.** One colony at a time, then a cooldown.

How far each archetype expands is in ``npc.yaml`` ``colonize`` (Builders most, Corsairs
least); greedy captains want one island more. Nobody colonizes with a war on their doorstep
(an enemy island within ``war_front`` hexes of home); a distant war doesn't stop it.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from tidewatch.fixed import Q, fp
from tidewatch.hexgrid import distance
from tidewatch.model import Fleet, Island
from tidewatch.rng import Rng
from tidewatch.rules.buildings import can_pay, has_building, level_cost, slots_total, slots_used
from tidewatch.rules.conquest import colonize_cost
from tidewatch.rules.diplomacy import enemies_of

if TYPE_CHECKING:
    from tidewatch.npc.planner import Npc

BARQUE = "settlers_barque"
SIZE_VALUE = {"islet": 1, "small": 2, "medium": 4, "large": 6, "huge": 8}
# Peacetime buildings a full island gives up, first to last, to fit a Shipyard.
MAKE_ROOM = ("barracks", "market", "warehouse", "watchtower", "spice_grove", "resin_tapper")


def _cfg(n: Npc) -> dict[str, Any]:
    return dict(n.balance.npc["colonize"])


def ambition(n: Npc) -> int:
    """How many islands this NPC wants to hold in all (0 = doesn't colonize now)."""
    c = _cfg(n)
    if n.vigor < fp(n.balance.npc["vigor"]["no_colonies_below"]):
        return 0
    want = int(c["max_islands"].get(n.archetype, 2))
    if n.traits.get("greed", 0) > fp(0.6):
        want += 1
    return want


def war_nearby(n: Npc) -> bool:
    """An enemy island within the colonize ``war_front`` of home. (A war across the map,
    declared by one's Commonwealth, stopped every member expanding: seed 5.)"""
    w = n.world
    reach = int(_cfg(n).get("war_front", 12))
    return any(
        distance(i.hex, n.home.hex) <= reach for e in enemies_of(w, n.pid) for i in w.islands_of(e)
    )


def wants_to_expand(n: Npc) -> bool:
    from tidewatch.npc.military import WARLIKE

    w = n.world
    if war_nearby(n):
        return False
    if n.archetype in WARLIKE and enemies_of(w, n.pid):
        return False  # a warlord at war wants its slipway for warships, not a Barque
    held = w.islands_of(n.pid)
    if len(held) >= ambition(n):
        return False
    if any(i.flags.get("founding_remaining", 0) > 0 for i in held):
        return False  # one colony at a time
    # Grow the home economy first: an early Shipyard became the top building idea and
    # then waited on planks and tools, blocking everything else (simulation, seed 77).
    c, home = _cfg(n), n.home
    full = slots_total(home, n.balance) - slots_used(home) <= 1
    ready = home.hall_level >= 2 or full
    return ready and w.tide >= int(c["start_tide"]) and home.pop >= int(c["min_home_pop"])


def candidates(n: Npc) -> list[tuple[int, dict[str, Any], dict[str, int], str]]:
    """A Shipyard for an NPC that wants to expand (scored with the other buildings)."""
    b, home = n.balance, n.home
    if has_building(home, "shipyard") or any(
        p.kind == "build" and p.target == "shipyard" for p in home.build_queue
    ):
        return []
    if not wants_to_expand(n) or slots_total(home, b) - slots_used(home) <= 0:
        return []
    cost = level_cost(b.buildings["shipyard"], 1, b)
    c = _cfg(n)
    last_slot = slots_total(home, b) - slots_used(home) <= 1
    score = int(c["shipyard_score_last_slot"] if last_slot else c["shipyard_score"])
    order = {"type": "build", "island": home.id, "building": "shipyard"}
    return [(score, order, cost, "a Shipyard, to build a Settler's Barque")]


def _make_room(n: Npc) -> None:
    """A full island at its top Hall level gives up a peacetime building for a Shipyard."""
    b, home = n.balance, n.home
    if has_building(home, "shipyard") or home.build_queue or not wants_to_expand(n):
        return
    if slots_total(home, b) - slots_used(home) > 0 or home.hall_level + 1 in b.hall_upgrades:
        return
    from tidewatch.npc.military import WARLIKE

    for btype in MAKE_ROOM:
        if btype == "barracks" and n.archetype in WARLIKE:
            continue
        if btype == "watchtower" and n.archetype == "schemer":
            continue
        victim = next((x for _, x in sorted(home.buildings.items()) if x.type == btype), None)
        if victim is not None:
            n.submit(
                {"type": "demolish", "island": home.id, "building_id": victim.id},
                f"demolish the {btype} to make room for a Shipyard (expansion)",
            )
            return


def score_target(n: Npc, isl: Island) -> int:
    """How much this NPC would like to settle an island (higher is better)."""
    c = _cfg(n)
    d = distance(isl.hex, n.home.hex)
    score = SIZE_VALUE.get(isl.size, 2) * 10
    score += 4 * sum(1 for v in isl.deposits.values() if v > 0)
    score += (isl.fertility * 6) // Q + (3 if isl.fishing > 0 else 0)
    score -= d * int(c["distance_penalty"])
    for other in n.world.islands.values():
        if other.owner not in (None, n.pid) and distance(other.hex, isl.hex) <= 4:
            score -= int(c["rival_penalty"])
    return score


def _settleable(n: Npc, isl: Island) -> bool:
    """Open to settle under the rules (the same checks as colonize_problems)."""
    if isl.settled or isl.owner is not None or isl.npc_type is not None or isl.spawn:
        return False
    min_d = int(n.balance.combat["colonize"]["min_distance_to_others"])
    return not any(
        o.owner not in (None, n.pid) and distance(o.hex, isl.hex) <= min_d
        for o in n.world.islands.values()
    )


def pick_target(n: Npc) -> Island | None:
    reach = int(_cfg(n)["range"])
    best: tuple[tuple[int, int], Island] | None = None
    for _, isl in sorted(n.world.islands.items()):
        if distance(isl.hex, n.home.hex) > reach or not _settleable(n, isl):
            continue
        key = (score_target(n, isl), -isl.id)
        if best is None or key > best[0]:
            best = (key, isl)
    return best[1] if best else None


def _barque_fleet(n: Npc) -> Fleet | None:
    for f in n.world.fleets_of(n.pid):
        if any(s.cls == BARQUE for s in f.ships.values()):
            return f
    return None


def _want(n: Npc, goods: dict[str, int]) -> None:
    wants = n.memory.setdefault("wants", {})
    for r, q in goods.items():
        if r != "gold" and q > 0:
            wants[r] = max(int(wants.get(r, 0)), q)


def plan_colonization(n: Npc) -> None:
    w, b, home = n.world, n.balance, n.home
    mem: dict[str, Any] = n.memory.setdefault("colony", {})
    barque = _barque_fleet(n)
    # A barque already under way is left to its mission.
    if barque is not None and barque.mission and barque.mission.get("type") == "colonize":
        return
    # Colonists already aboard: carry on unless war broke out (boarding them shrinks
    # the home below the planning threshold, which must not strand the ship).
    committed = barque is not None and barque.colonists > 0 and "target" in mem
    if committed and war_nearby(n):
        committed = False
    if not committed and not wants_to_expand(n):
        mem.clear()
        return
    if not committed and w.tide < int(mem.get("next_tide", 0)):
        return
    _make_room(n)

    # Keep (or choose) the target.
    target = w.islands.get(int(mem["target"])) if "target" in mem else None
    if target is None or not _settleable(n, target):
        rng = Rng(w.seed, w.tide, "npc-colonize", n.pid)
        chance = fp(_cfg(n)["start_chance"].get(n.archetype, 0.05))
        if "target" not in mem and not rng.chance(chance):
            return
        target = pick_target(n)
        if target is None:
            mem.clear()
            mem["next_tide"] = w.tide + int(_cfg(n)["cooldown_tides"])
            return
        mem["target"] = target.id
        n.reasons.append(f"plan a colony on {target.name}")

    cc = b.combat["colonize"]
    kit = {str(r): fp(q) for r, q in cc["kit"].items()}

    # 1. A Settler's Barque.
    if barque is None:
        if not has_building(home, "shipyard"):
            return  # the Shipyard is scored in construction
        cost = dict(b.ships[BARQUE].cost)
        if any(p.target == BARQUE for p in home.ship_queue):
            # A keel laid when the goods were there may wait on goods since spent: keep
            # wanting them, or the Barque (and every ship after it) waits forever
            # (simulation, seed 77: warlords never built a warship after Tide 100).
            if not any(p.target == BARQUE and p.started for p in home.ship_queue):
                _want(n, {r: q - home.storage.get(r, 0) for r, q in cost.items()})
            return
        bank = n.player if has_building(home, "counting_house") else None
        if not can_pay(home, cost, bank):
            n.submit(
                {"type": "build_ship", "island": home.id, "class": BARQUE},
                f"build a Settler's Barque for {target.name}",
            )
        else:
            _want(n, {r: q - home.storage.get(r, 0) for r, q in cost.items()})
        return
    if barque.docked_island != home.id:
        if not barque.path:
            n.submit(
                {"type": "move", "fleet": barque.id, "to": [{"island": home.id}]},
                "bring the Settler's Barque home",
            )
        return

    # 2. Colonists, the Founding Kit, and the charter fee.
    need_people = int(cc["colonists"]) - barque.colonists
    ready = need_people <= 0
    if need_people > 0:
        if home.pop - 5 - need_people >= int(_cfg(n)["min_home_pop_after"]):
            n.submit(
                {"type": "embark", "fleet": barque.id, "count": need_people, "unit": "colonists"},
                f"embark colonists for {target.name}",
            )
        else:
            n.reasons.append("wait for the home population to grow before sending colonists")
    short = {r: q - barque.cargo.get(r, 0) for r, q in kit.items() if barque.cargo.get(r, 0) < q}
    if short:
        ready = False
        loadable = {r: min(q, home.storage.get(r, 0)) for r, q in short.items()}
        loadable = {r: (q // Q) for r, q in loadable.items() if q >= Q}
        if loadable:
            n.submit(
                {"type": "load", "fleet": barque.id, "goods": loadable},
                f"load the Founding Kit for {target.name}",
            )
        _want(n, {r: q - home.storage.get(r, 0) for r, q in short.items()})
    fee = colonize_cost(w, b, n.pid)
    if n.player.bank_gold < fee:
        ready = False
        gap = (fee - n.player.bank_gold) // Q + 50
        if home.treasury >= fp(gap):
            n.submit(
                {"type": "deposit", "island": home.id, "amount": gap},
                "move the colony charter fee to the Bank",
            )
    if not ready:
        return

    # 3. Sail.
    if n.submit(
        {"type": "colonize", "fleet": barque.id, "island": target.id},
        f"sail to found a colony on {target.name}",
    ):
        mem.clear()
        mem["next_tide"] = w.tide + int(_cfg(n)["cooldown_tides"])
