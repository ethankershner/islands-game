"""NPC Captain military planning (M3): defence, war, peace, raids and plunder.

All NPCs defend themselves when at war (soldiers, a Fort, merchants that surrender
their cargo rather than die) and look for peace after a while. Warlords build warships,
declare war on weaker neighbours, raid them and occupy what they can. Corsairs hunt the
shipping of a rich trader near the Free Ports. Ambition is scaled by Vigor, so as humans
arrive NPCs stop starting wars (docs/10 10.0).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from tidewatch.fixed import Q, fp, mul, ratio
from tidewatch.hexgrid import distance
from tidewatch.model import Fleet, Island
from tidewatch.rng import Rng
from tidewatch.rules import politics
from tidewatch.rules.buildings import can_pay, has_building, shipyard_level
from tidewatch.rules.combat import fleet_power
from tidewatch.rules.conquest import occupation_threshold
from tidewatch.rules.diplomacy import (
    allied,
    enemies_of,
    enemy_parties,
    has_nap,
    is_protected,
    party_name,
    party_of,
    war_key,
)
from tidewatch.rules.factions import can_act_for_party, faction_of
from tidewatch.rules.movement import is_open_sea
from tidewatch.rules.raids import defence_strength, marine_capacity

if TYPE_CHECKING:
    from tidewatch.npc.planner import Npc

WARLIKE = ("warlord", "corsair")
# What an NPC gives up first to fit a Barracks in wartime. The iron chain goes last: an
# ore island's smelter is what others trade with it for (trade assessment 2026-12-05).
SACRIFICE_ORDER = (
    "market",
    "warehouse",
    "watchtower",
    "resin_tapper",
    "hemp_field",
    "weavery",
    "spice_grove",
    "sawmill",
    "lumber_camp",
    "quarry",
    "armory",
    "mine",
    "foundry",
    "workshop",
    "smelter",
)
MIN_WARSHIP_GUNS = 4
SCOUT_RANGE = 14


def _count(island: Island, btype: str) -> int:
    built = sum(1 for b in island.buildings.values() if b.type == btype)
    queued = sum(1 for p in island.build_queue if p.kind == "build" and p.target == btype)
    return built + queued


def is_warship_fleet(f: Fleet, balance: Any) -> bool:
    """Built for war: not merchants, colonists or the starting scout sloop."""
    classes = {s.cls for s in f.ships.values()}
    if classes & {"merchantman", "settlers_barque"}:
        return False
    if classes == {"sloop"} and len(f.ships) == 1 and f.name.startswith("Sloop of "):
        return False
    return any(balance.ships[s.cls].guns >= MIN_WARSHIP_GUNS for s in f.ships.values())


def warships(n: Npc) -> list[Fleet]:
    """Fleets built for war: not merchants, colonists or the starting scout sloop."""
    return [f for f in n.world.fleets_of(n.pid) if is_warship_fleet(f, n.balance)]


def party_war_power(n: Npc) -> int:
    """The war fleets of this captain's whole side (a Monarch counts the kingdom's)."""
    mine = party_of(n.world, n.pid)
    return sum(
        fleet_power(f, n.balance)
        for _, f in sorted(n.world.fleets.items())
        if f.owner in n.world.players
        and party_of(n.world, f.owner) == mine
        and is_warship_fleet(f, n.balance)
    )


def war_power(n: Npc) -> int:
    return sum(fleet_power(f, n.balance) for f in warships(n))


def enemy_power(n: Npc, party: int) -> int:
    """Another side's strength as this NPC believes it (intel only; npc.estimates)."""
    from tidewatch.npc.estimates import party_power

    return party_power(n, party)


def candidates(n: Npc) -> list[tuple[int, dict[str, Any], dict[str, int], str]]:
    """Military buildings, scored alongside the economic ones."""
    from tidewatch.rules.buildings import level_cost, slots_total, slots_used

    b, home = n.balance, n.home
    out: list[tuple[int, dict[str, Any], dict[str, int], str]] = []
    at_war = bool(enemies_of(n.world, n.pid))
    # Grow the economy first: peacetime military building waits for Hall L2, or a
    # warlord fills a Hall L1 island with a Barracks and Shipyard and never grows (M5 sims).
    warlike = n.archetype in WARLIKE and n.vigor >= fp(0.3) and home.hall_level >= 2
    free = slots_total(home, b) - slots_used(home)

    def add(btype: str, score: int, why: str) -> None:
        if free > 0:
            cost = level_cost(b.buildings[btype], 1, b)
            out.append((score, {"type": "build", "island": home.id, "building": btype}, cost, why))

    if _count(home, "barracks") == 0 and (at_war or warlike):
        add("barracks", 85 if at_war else 58, "train soldiers and marines")
    if _count(home, "shipyard") == 0 and warlike:
        add("shipyard", 62, "build warships")
    elif _count(home, "shipyard") == 0 and at_war and n.archetype in WARLIKE:
        # At war a warlord needs warships now, not after Hall L2 (300 Tides, 30 NPCs:
        # 3-4 warships launched, most warlords never had a yard). See _yard_room.
        add("shipyard", 70, "build warships: we're at war")
    if n.archetype == "schemer" and _count(home, "watchtower") == 0:
        add("watchtower", 60, "eyes on the sea: intel to trade")
    if at_war and _count(home, "fort") == 0:
        add("fort", 66, "coastal guns against raiders")
    if warlike and home.hall_level >= 2:
        for _, bld in sorted(home.buildings.items()):
            if bld.type == "shipyard" and bld.level < 2:
                cost = level_cost(b.buildings["shipyard"], 2, b)
                out.append(
                    (
                        56,
                        {"type": "upgrade", "island": home.id, "building_id": bld.id},
                        cost,
                        "a bigger shipyard for brigantines and frigates",
                    )
                )
            elif bld.type == "shipyard" and bld.level == 2 and home.hall_level >= 3:
                cost = level_cost(b.buildings["shipyard"], 3, b)
                out.append(
                    (
                        52,
                        {"type": "upgrade", "island": home.id, "building_id": bld.id},
                        cost,
                        "a great shipyard for galleons and ships of the line",
                    )
                )
    return out


def warship_class(n: Npc, home: Island, n_ships: int) -> str:
    """The warship to lay down next: the biggest the yard and the purse allow.

    A rich warlord with a great yard builds a ship of the line; frigates otherwise once
    the yard allows; a bomb ketch joins a fleet at war that already has a few ships, to
    shell forts in blockades.
    """
    from tidewatch.rules.buildings import bank_for

    b = n.balance
    yard = shipyard_level(home)
    bank = bank_for(home, n.player)
    gold = home.treasury + (bank.bank_gold if bank is not None else 0)

    def rich(cls: str, times: int = 2) -> bool:
        return gold >= b.ships[cls].cost.get("gold", 0) * times

    aggression = n.traits.get("aggression", 0)
    if yard >= 3 and aggression > fp(0.5) and rich("ship_of_the_line"):
        return "ship_of_the_line"
    if yard >= 2:
        at_war = bool(enemies_of(n.world, n.pid))
        has_ketch = any(s.cls == "bomb_ketch" for f in warships(n) for s in f.ships.values())
        if at_war and n_ships >= 3 and not has_ketch and n.archetype == "warlord":
            return "bomb_ketch"
        if rich("frigate"):
            return "frigate"
        return "brigantine"
    return "sloop"


def in_truce(n: Npc, a: int, b: int) -> bool:
    """Peace between parties a and b was made within the war ``truce_tides``. Without a
    truce a Commonwealth redeclared on the same Kingdom within days of every peace, and
    the war never left the map (simulation, seed 5)."""
    w = n.world
    since = w.tide - int(n.balance.npc["war"]["truce_tides"])
    for c in reversed(w.chronicle):
        if int(c["tide"]) < since:
            return False
        if c["kind"] == "peace" and {c.get("a"), c.get("b")} == {a, b}:
            return True
    return False


def _answer(n: Npc, fac: Any, by: int, target: int, yes: bool, say: str) -> None:
    """The Monarch's answer to a call to war, for the political record."""
    w = n.world
    tname = party_name(w, target)
    verb = "agreed to" if yes else "refused"
    politics.record(
        w,
        {
            "tide": w.tide,
            "type": "answer",
            "party": fac.id,
            "faction": fac.name,
            "by": n.pid,
            "by_name": n.player.name,
            "to": by,
            "to_name": w.players[by].name,
            "yes": yes,
            "say": say,
            "text": f"{verb} {w.players[by].name}'s call to war on {tname}",
        },
    )


def _war_cry(n: Npc, tname: str) -> str:
    if n.archetype == "corsair":
        return f"{tname}'s merchantmen ride low with cargo. Let us hunt them."
    return f"{tname} is weaker than we are. Strike now, before they arm."


def _council_of_war(n: Npc, enemies: list[int], acts: bool) -> None:
    """A Monarch (of any temper) hears a vassal's call to war and may answer it.

    Without this, a warlord in a kingdom could never start a war, and kingdoms are most
    of the map: no NPC war in 300 Tides (simulation, seed 77).
    """
    w, b = n.world, n.balance
    urged = n.memory.get("war_urged")
    if not urged or enemies or not acts:
        return
    if w.tide - int(urged.get("tide", -99)) > 3:
        n.memory.pop("war_urged", None)
        return
    fac = faction_of(w, n.pid)
    if fac is None or fac.type != "kingdom" or fac.leader != n.pid:
        return
    target = int(urged["party"])
    mine = party_of(w, n.pid)
    if target == mine or allied(w, target, mine, w.tide) or in_truce(n, target, mine):
        return
    from tidewatch.npc.estimates import party_power

    ratio_ = fp(b.npc["war"]["power_ratio"])
    by = int(urged["by"])
    if party_war_power(n) <= mul(party_power(n, target), ratio_):
        n.reasons.append("the kingdom's fleet is not strong enough for the war urged on it")
        if not urged.get("answered"):
            urged["answered"] = True
            _answer(n, fac, by, target, False, "Our fleet is not strong enough. Not yet.")
        return
    rng = Rng(w.seed, w.tide, "npc-council", n.pid)
    if not rng.chance(fp(0.4) + n.traits.get("aggression", 500) // 2):
        return
    n.memory.pop("war_urged", None)
    _answer(n, fac, by, target, True, "So be it. Ready the fleet.")
    n.submit(
        {"type": "declare_war", "target": target},
        f"declare war on {party_name(w, target)}, as {w.players[int(urged['by'])].name} urged",
    )


def _war_candidates(n: Npc) -> list[int]:
    """Captains this NPC could make war on: near, unprotected, not friends."""
    w, home = n.world, n.home
    mine = party_of(w, n.pid)
    out = []
    for pid, p in sorted(w.players.items()):
        if pid == n.pid or p.state != "active" or is_protected(w, pid) or not p.home_island:
            continue
        their_party = party_of(w, pid)
        if their_party == mine or allied(w, their_party, mine, w.tide):
            continue
        ph = w.islands.get(p.home_island)
        if ph is None or ph.owner != pid or distance(ph.hex, home.hex) > SCOUT_RANGE:
            continue
        out.append(pid)
    return out


def _scout(n: Npc) -> None:
    """Warlike NPCs send their Sloop to look at a neighbour before deciding on war (M5).

    Under fog of war an NPC knows nothing of fleets in a rival's harbour (seen only from
    2 hexes), so without scouting it guesses and stays cautious.
    """
    from tidewatch.rules.movement import is_open_sea

    w, home = n.world, n.home
    sloop = next(
        (
            f
            for f in w.fleets_of(n.pid)
            if f.name.startswith("Sloop of ") and len(f.ships) == 1 and f.battle is None
        ),
        None,
    )
    if sloop is None:
        return
    mem = n.memory.setdefault("scout", {})
    target = mem.get("target")
    if target is not None:
        if sloop.path:
            return  # under way
        if sloop.docked_island == home.id or w.tide - int(mem.get("since", 0)) > 12:
            mem.clear()  # trip done (or gone stale)
        else:
            n.memory.setdefault("scouted", {})[str(target)] = w.tide
            n.submit({"type": "move", "fleet": sloop.id, "to": [{"island": home.id}]}, "scout home")
            return
    if sloop.docked_island != home.id or n.archetype not in (*WARLIKE, "schemer"):
        return
    scouted = n.memory.get("scouted", {})
    todo = [pid for pid in _war_candidates(n) if w.tide - int(scouted.get(str(pid), -99)) > 20]
    if not todo:
        return
    pid = min(
        todo,
        key=lambda p: (distance(w.islands[w.players[p].home_island].hex, home.hex), p),  # type: ignore[index]
    )
    ph = w.islands[w.players[pid].home_island]  # type: ignore[index]
    spot = next((h for h in sorted(_ring1(ph.hex)) if is_open_sea(w, h)), None)
    if spot is None:
        return
    n.submit(
        {"type": "move", "fleet": sloop.id, "to": [list(spot)]}, f"scout {w.players[pid].name}"
    )
    mem.update({"target": pid, "since": w.tide})


def _ring1(h: tuple[int, int]) -> list[tuple[int, int]]:
    from tidewatch.hexgrid import neighbors

    return neighbors(h)


def _want(n: Npc, cost: dict[str, int], first: bool = False) -> None:
    """Add a cost's shortfall to the wants; ``first`` puts those goods ahead of every
    other want when the merchant bids (a warship at war)."""
    wants = n.memory.setdefault("wants", {})
    if first:
        ahead = n.memory.setdefault("first", [])
        ahead.extend(r for r in sorted(cost) if r != "gold" and r not in ahead)
    for res, need in cost.items():
        if res == "gold":
            continue
        short = need - n.home.storage.get(res, 0)
        if short > 0:
            wants[res] = max(wants.get(res, 0), short)


def _yard_room(n: Npc, enemies: list[int]) -> None:
    """A full warlike island at war, with its Barracks, clears a low-value building for a
    Shipyard (never the farms, the iron chain or the harbour)."""
    from tidewatch.npc.planner import SPECIALTY_ROOM
    from tidewatch.rules.buildings import slots_total, slots_used

    home = n.home
    if (
        not enemies
        or n.archetype not in WARLIKE
        or home.build_queue
        or not has_building(home, "barracks")
        or has_building(home, "shipyard")
        or slots_used(home) < slots_total(home, n.balance)
    ):
        return
    for btype in SPECIALTY_ROOM:
        victim = next((x for _, x in sorted(home.buildings.items()) if x.type == btype), None)
        if victim is not None:
            n.submit(
                {"type": "demolish", "island": home.id, "building_id": victim.id},
                f"demolish the {btype} to make room for a Shipyard (war)",
            )
            return


def _train(n: Npc, unit: str, count: int) -> None:
    if count <= 0 or not has_building(n.home, "barracks"):
        return
    arms = n.home.storage.get("arms", 0) // Q
    k = min(count, arms, max(0, n.home.pop - 30))
    if k > 0:
        n.submit(
            {"type": "train", "island": n.home.id, "unit": unit, "count": k}, f"train {k} {unit}s"
        )
    if count > k:
        _want(n, {"arms": fp(count - k) + n.home.storage.get("arms", 0)})


def _training(island: Island, unit: str) -> int:
    return sum(int(t["count"]) for t in island.training if t["unit"] == unit)


def _hull_frac(f: Fleet, n: Npc) -> int:
    full = sum(n.balance.ships[s.cls].hull for s in f.ships.values())
    return ratio(sum(s.hull for s in f.ships.values()), full) if full else 0


def plan_military(n: Npc) -> None:
    w, b, home = n.world, n.balance, n.home
    rng = Rng(w.seed, w.tide, "npc-war", n.pid)
    enemies = enemies_of(w, n.pid)
    warlike = n.archetype in WARLIKE
    aggression = n.traits.get("aggression", 500)

    # Peace: accept offers and seek peace after a while (sooner for peaceful captains).
    # Only captains who act for their side (independents, Monarchs) offer peace directly;
    # Commonwealth NPCs propose it (see npc.politics).
    mine = party_of(w, n.pid)
    acts, _ = can_act_for_party(w, n.pid)
    for ep in enemy_parties(w, mine) if acts else []:
        war = w.wars.get(war_key(mine, ep), {})
        age = w.tide - int(war.get("since", w.tide))
        offered = f"{ep}:{mine}" in w.peace_offers
        losing = war_power(n) + defence_strength(home, b, w) < enemy_power(n, ep)
        patience = 30 if warlike else 10
        if offered and (not warlike or losing or age > patience):
            n.submit({"type": "offer_peace", "target": ep}, "accept peace")
        elif (
            f"{mine}:{ep}" not in w.peace_offers
            and ((losing and age > 5) or (age > patience and rng.chance(Q - aggression // 2)))
            and n.submit({"type": "offer_peace", "target": ep}, "seek peace")
        ):
            from tidewatch.npc.politics import say

            say(w, n.pid, ep, "peace_offer", n.archetype)

    # Defence. A full island makes room for a Barracks (playtest run-002 W3).
    if enemies and _count(home, "barracks") == 0 and not home.build_queue:
        from tidewatch.rules.buildings import slots_total, slots_used

        if slots_used(home) >= slots_total(home, b):
            for btype in SACRIFICE_ORDER:
                victim = next(
                    (x for _, x in sorted(home.buildings.items()) if x.type == btype), None
                )
                if victim is not None:
                    n.submit(
                        {"type": "demolish", "island": home.id, "building_id": victim.id},
                        f"demolish the {btype} to make room for a Barracks",
                    )
                    break
    if enemies:
        target = min(home.pop // 4, 10 + 10 * len(enemies))
        _train(n, "soldier", target - home.soldiers - _training(home, "soldier"))
        for f in w.fleets_of(n.pid):
            if f in warships(n):
                continue
            if not f.surrender_cargo or f.stance != "evasive":
                n.submit(
                    {
                        "type": "fleet_options",
                        "fleet": f.id,
                        "stance": "evasive",
                        "surrender_cargo": True,
                    },
                    "merchants avoid fights in wartime",
                )

    _yard_room(n, enemies)
    _council_of_war(n, enemies, acts)
    if not warlike:
        return
    ships = warships(n)

    # Fleet: merge warships docked at home, set them aggressive.
    docked = [f for f in ships if f.docked_island == home.id and f.battle is None]
    if len(docked) >= 2:
        main = min(docked, key=lambda f: f.id)
        for f in docked:
            if f.id != main.id and len(main.ships) + len(f.ships) <= 20:
                n.submit({"type": "merge", "fleet": f.id, "into": main.id}, "form the war fleet")
    for f in ships:
        if f.stance != "aggressive":
            n.submit(
                {"type": "fleet_options", "fleet": f.id, "stance": "aggressive"}, "war fleet stance"
            )

    # Build warships (and keep wanting the goods for one waiting on the slipway).
    for proj in home.ship_queue:
        if not proj.started and proj.target in b.ships and proj.target != "settlers_barque":
            _want(n, dict(b.ships[proj.target].cost), first=bool(enemies))
    if n.vigor >= fp(0.3) and has_building(home, "shipyard") and not home.ship_queue:
        target_ships = 3 + mul(fp(6), mul(aggression, n.vigor)) // Q
        n_ships = sum(len(f.ships) for f in ships)
        cls = warship_class(n, home, n_ships)
        if n_ships < target_ships:
            cost = dict(b.ships[cls].cost)
            if not can_pay(home, cost, n.player if has_building(home, "counting_house") else None):
                n.submit({"type": "build_ship", "island": home.id, "class": cls}, f"build a {cls}")
            else:
                _want(n, cost, first=bool(enemies))

    # Marines for the war fleet.
    if ships and has_building(home, "barracks"):
        cap = sum(marine_capacity(f, b) for f in ships)
        have = sum(f.marines for f in ships) + home.marines + _training(home, "marine")
        _train(n, "marine", min(cap - have, max(0, home.pop // 5)))

    if not enemies and n.vigor >= fp(0.3) and w.tide >= 10:
        _scout(n)

    # Declare war on a weaker neighbour (or, for corsairs, a rich one).
    min_vigor = fp(0.5) if n.archetype == "warlord" else fp(0.3)
    wcfg = b.npc["war"]
    if not enemies and ships and n.vigor >= min_vigor and w.tide >= int(wcfg["earliest_tide"]):
        own = party_war_power(n) if acts else war_power(n)
        best = None
        for pid, p in sorted(w.players.items()):
            if pid == n.pid or p.state != "active" or is_protected(w, pid) or not p.home_island:
                continue
            their_party = party_of(w, pid)
            if their_party == mine or allied(w, their_party, mine, w.tide):
                continue
            if in_truce(n, their_party, mine):
                continue
            bold = aggression >= fp(wcfg["break_pact_aggression"])
            if has_nap(w, their_party, mine, w.tide) and not bold:
                continue  # honour pacts unless aggressive enough to eat the infamy
            ph = w.islands.get(p.home_island)
            if ph is None or ph.owner != pid or distance(ph.hex, home.hex) > 14:
                continue
            if n.archetype == "corsair":
                # Bank balances are hidden: go after the shipping you've seen.
                from tidewatch.npc.estimates import merchants_seen

                score = merchants_seen(n, their_party) * 100 + len(w.islands_of(pid))
                ok = own > fp(15)
            else:
                from tidewatch.npc.estimates import target_power

                theirs = target_power(n, pid)
                score = -theirs
                ok = mul(theirs, fp(wcfg["power_ratio"])) < own
            if ok and (best is None or (score, -pid) > best[0]):
                best = ((score, -pid), pid)
        if best is not None and rng.chance(mul(aggression, fp(wcfg["declare_chance"]))):
            war = {"type": "declare_war", "target": party_of(w, best[1])}
            fac = faction_of(w, n.pid)
            if acts:
                n.submit(war, f"declare war on {party_name(w, party_of(w, best[1]))}")
            elif fac is not None and fac.type == "kingdom" and fac.leader in w.players:
                # A warlike vassal urges the Monarch (who decides: _council_of_war).
                monarch = w.players[fac.leader]
                tname = party_name(w, party_of(w, best[1]))
                if monarch.npc is not None:
                    mem = monarch.npc.setdefault("memory", {})
                    before = mem.get("war_urged") or {}
                    mem["war_urged"] = {"party": party_of(w, best[1]), "tide": w.tide, "by": n.pid}
                    if before.get("party") != party_of(w, best[1]) or before.get("by") != n.pid:
                        politics.record(
                            w,
                            {
                                "tide": w.tide,
                                "type": "urge",
                                "party": fac.id,
                                "faction": fac.name,
                                "by": n.pid,
                                "by_name": n.player.name,
                                "to": monarch.id,
                                "to_name": monarch.name,
                                "say": _war_cry(n, tname),
                                "text": f"urged {monarch.name} to war on {tname}",
                            },
                        )
                n.reasons.append(f"urge the Monarch to war on {tname}")
            else:
                if (
                    fac is not None
                    and fac.type == "commonwealth"
                    and not any(
                        int(p["faction"]) == fac.id and p["kind"] == "declare_war"
                        for p in w.proposals.values()
                    )
                ):
                    tname = party_name(w, party_of(w, best[1]))
                    n.submit(
                        {"type": "propose", "action": war, "say": _war_cry(n, tname)},
                        "propose a war",
                    )

    # Keep marines aboard in peacetime too, so a war can start with a raid.
    for f in ships:
        cap = marine_capacity(f, b)
        if f.docked_island == home.id and f.battle is None and home.marines > 0 and f.marines < cap:
            n.submit(
                {"type": "embark", "fleet": f.id, "count": min(home.marines, cap - f.marines)},
                "embark marines",
            )
            break

    # Campaign.
    if not enemies or not ships:
        return
    fleet = max(ships, key=lambda f: (len(f.ships), -f.id))
    if fleet.battle is not None or fleet.path:
        return
    enemy = enemies[0]
    targets = list(w.islands_of(enemy))
    if fleet.mission and fleet.mission.get("type") == "blockade":
        # Hold the blockade while the fleet can; break off to refit when badly hurt, or
        # when the island is no longer the enemy's (taken, or peace).
        from tidewatch.rules.blockade import active_for

        tgt = w.islands.get(int(fleet.mission["island"]))
        bl = active_for(w, tgt.id) if tgt is not None else None
        need = int(b.combat["occupation"]["min_marines"])
        # Starved to surrender with nobody to land: take the tribute, fetch marines.
        done = (
            bl is not None
            and bl.get("tribute") is not None
            and int(bl["progress"]) >= int(b.combat["blockade"]["surrender_at"])
            and fleet.marines < need
        )
        if tgt is None or tgt.owner not in enemies or _hull_frac(fleet, n) < fp(0.5) or done:
            n.submit({"type": "cancel_mission", "fleet": fleet.id}, "end the blockade")
            n.submit(
                {"type": "move", "fleet": fleet.id, "to": [{"island": home.id}]}, "return to refit"
            )
        return
    if fleet.mission:
        # Hunting missions go stale: rethink after 12 Tides or if the war target changed.
        m = fleet.mission
        if m.get("type") in ("patrol", "plunder") and (
            w.tide - int(m.get("since", w.tide)) > 12 or n.memory.get("hunting") != enemy
        ):
            n.submit({"type": "cancel_mission", "fleet": fleet.id}, "the hunt went cold")
        return
    if fleet.docked_island == home.id:
        if _hull_frac(fleet, n) < fp(0.7):
            return  # repairing
        if not targets:
            return
        nearest = min(targets, key=lambda i: (distance(i.hex, home.hex), i.id))
        # Without marines a warlord can't raid: it blockades (to starve the island and
        # take a tribute) with a real squadron, or hunts the enemy's shipping.
        if fleet.marines < 5 or (n.archetype == "corsair" and rng.chance(fp(0.5))):
            if n.archetype == "warlord" and len(fleet.ships) >= 2:
                n.submit(
                    {"type": "blockade", "fleet": fleet.id, "island": nearest.id},
                    f"blockade {nearest.name}",
                )
            else:
                _plunder(n, fleet, enemy)
            return
        _attack(n, fleet, nearest)
        return
    # Away from home.
    if _hull_frac(fleet, n) < fp(0.6) or (fleet.marines < 5 and n.archetype == "warlord"):
        n.submit(
            {"type": "move", "fleet": fleet.id, "to": [{"island": home.id}]}, "return to refit"
        )
        return
    here = w.island_at(fleet.hex)
    if here is not None and here.owner == enemy and fleet.marines >= 5:
        _attack(n, fleet, here)
    elif n.archetype == "corsair":
        _plunder(n, fleet, enemy)
    else:
        n.submit({"type": "move", "fleet": fleet.id, "to": [{"island": home.id}]}, "head home")


def _attack(n: Npc, fleet: Fleet, target: Island) -> None:
    need = int(n.balance.combat["occupation"]["min_marines"])
    big = target.pop > occupation_threshold(target, n.balance)
    from tidewatch.rules.raids import fort_level

    if big and n.archetype == "warlord" and (len(fleet.ships) >= 3 or fort_level(target)):
        # Too big to storm, and a squadron to spare or a fort that would make raiding
        # costly: close the harbour and starve it into surrender.
        n.submit(
            {"type": "blockade", "fleet": fleet.id, "island": target.id},
            f"blockade {target.name} until it surrenders",
        )
    elif not big and fleet.marines >= need:
        n.submit(
            {"type": "occupy", "fleet": fleet.id, "island": target.id}, f"occupy {target.name}"
        )
    elif fleet.marines >= 5:
        n.submit({"type": "raid", "fleet": fleet.id, "island": target.id}, f"raid {target.name}")


def _plunder(n: Npc, fleet: Fleet, enemy: int) -> None:
    w = n.world
    eh = w.players[enemy].home_island
    enemy_home = w.islands.get(eh) if eh else None
    if enemy_home is None:
        return
    ports = w.free_ports()
    port = (
        min(ports, key=lambda p: (distance(p.hex, enemy_home.hex), p.id)) if ports else enemy_home
    )
    # Lurk on open sea between the enemy and its market.
    center = None
    for h in sorted(
        (h for h in _ring(port.hex, 2) if is_open_sea(w, h)),
        key=lambda h: (distance(h, enemy_home.hex), h),
    ):
        center = h
        break
    if center is None:
        return
    if n.submit(
        {"type": "plunder", "fleet": fleet.id, "center": list(center), "radius": 3},
        f"hunt {w.players[enemy].name}'s shipping",
    ):
        n.memory["hunting"] = enemy


def _ring(c: tuple[int, int], r: int) -> list[tuple[int, int]]:
    from tidewatch.hexgrid import disk

    return [h for h in disk(r, c) if distance(h, c) == r]
