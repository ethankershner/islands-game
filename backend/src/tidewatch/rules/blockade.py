"""Blockades: closing an enemy island's harbour until it starves or surrenders (docs/07 7.8).

A fleet on a ``blockade`` mission, sitting on an island it is at war with, holds a
blockade. Each Tide of it:

1. **The island is cut off.** Its Exchange is closed and production falls (supplies cut
   off). After ``starve_after`` Tides the fishing stops and farm output falls a little more
   every Tide, so food stores drain and, once they are gone, people starve and leave.
   Happiness falls with every Tide (``population.py``).
2. **The guns duel.** The island's fort and its docked ships fire on the blockaders, and
   the blockaders fire back on the fort and the ships. Bomb ketches add their mortars
   against the fort. A battered fort fires less; a blockade that has lost too much hull
   (by its stance) breaks off and sails clear.
3. **Relief fleets fight.** A defender's fleet that sails in meets the blockaders in an
   ordinary sea battle (``combat.py``). While a battle is fought at the island the siege
   is *contested* and makes no progress.
4. **Siege progress** climbs (faster while the island is starving or in unrest, slower
   while its fort still stands). At 100 the island surrenders: the blockader with the
   most marines lands and takes it. With no marines to land, the island pays a tribute
   once and holds out, at the end of its strength, until someone can.

Every blockade keeps a per-Tide record (ships and their hull, progress, food, people,
the fort, events) so it can be followed from start to finish in the client.
"""

from __future__ import annotations

from typing import Any

from tidewatch.balance import Balance
from tidewatch.fixed import Q, fp, mul, ratio
from tidewatch.model import Fleet, Island, World
from tidewatch.rng import Rng
from tidewatch.rules import combat
from tidewatch.rules.diplomacy import allied, at_war, chronicle, party_of
from tidewatch.rules.events import CRITICAL, RESULTS, EventLog
from tidewatch.rules.orders import cargo_capacity

# How a blockade ends.
OUTCOMES = {
    "taken": "the island surrendered to the blockader",
    "fell": "the island was taken by someone else (an occupation, a raid)",
    "broken": "the blockaders were sunk or driven off",
    "lifted": "the blockaders sailed away, or peace was made",
}


def _cfg(balance: Balance) -> dict[str, Any]:
    return dict(balance.combat["blockade"])


def blockaders(world: World, island: Island) -> list[Fleet]:
    """Fleets holding a blockade of the island (in a battle there too)."""
    if island.owner is None:
        return []
    return [
        f
        for _, f in sorted(world.fleets.items())
        if f.mission
        and f.mission.get("type") == "blockade"
        and f.mission.get("island") == island.id
        and f.hex == island.hex
        and f.ships
        and at_war(world, f.owner, island.owner)
    ]


def defenders(world: World, island: Island, tide: int) -> list[Fleet]:
    """The owner's fleets at the island, and those of faction-mates and allies."""
    if island.owner is None:
        return []
    mine = party_of(world, island.owner)
    return [
        f
        for _, f in sorted(world.fleets.items())
        if f.hex == island.hex
        and f.ships
        and (f.owner == island.owner or allied(world, party_of(world, f.owner), mine, tide))
        and not (f.mission and f.mission.get("type") == "blockade")
    ]


def active_for(world: World, island_id: int) -> dict[str, Any] | None:
    for _, b in sorted(world.blockades.items()):
        if b["island"] == island_id and b.get("end") is None:
            return b
    return None


def fort_guns(island: Island, balance: Balance) -> int:
    from tidewatch.rules.raids import fort_level

    lvl = fort_level(island)
    return int(balance.combat["island"]["fort_guns"][lvl]) if lvl else 0


def fort_strength(island: Island) -> int:
    """The fort's strength, 0-100 (battered by blockades, repaired after)."""
    return int(island.flags.get("fort_strength", 100))


def _max_hull(fleets: list[Fleet], balance: Balance) -> int:
    return sum(balance.ships[s.cls].hull for f in fleets for s in f.ships.values())


def _ships(fleets: list[Fleet], side: str, balance: Balance) -> list[dict[str, Any]]:
    return [
        {
            "id": s.id,
            "name": s.name,
            "cls": s.cls,
            "side": side,
            "fleet": f.id,
            "owner": f.owner,
            "hull": s.hull,
            "max": balance.ships[s.cls].hull,
        }
        for f in fleets
        for _, s in sorted(f.ships.items())
    ]


def _contested(world: World, island: Island) -> bool:
    """A sea battle is being fought at the island."""
    return any((int(b["hex"][0]), int(b["hex"][1])) == island.hex for b in world.battles.values())


def _duel(
    world: World,
    balance: Balance,
    island: Island,
    attackers: list[Fleet],
    docked: list[Fleet],
    rng: Rng,
    events: list[str],
) -> None:
    """One exchange of fire between the blockade and the island's fort and docked ships."""
    c = _cfg(balance)
    guns = fort_guns(island, balance)
    strength = fort_strength(island)
    bc = balance.combat["battle"]
    stats = combat.RoundStats()
    # The island's fire.
    fire_def = 0
    if guns and strength > 0:
        fire_def += mul(
            fp(guns) * strength // 100, rng.fp_between(fp(bc["random_min"]), fp(bc["random_max"]))
        )
    fire_def += sum(combat._fire(s, f, balance, rng) for f in docked for s in f.ships.values())
    # The blockade's fire, plus mortars (against the fort only).
    fire_att = sum(combat._fire(s, f, balance, rng) for f in attackers for s in f.ships.values())
    bombard = fp(sum(balance.ships[s.cls].bombard for f in attackers for s in f.ships.values()))
    if fire_def > 0:
        dealt = combat._apply_damage(world, balance, fire_def, attackers, rng, stats)
        if dealt:
            who = (
                "The fort and harbour ships"
                if guns and docked
                else ("The fort" if guns else "Ships in the harbour")
            )
            events.append(f"{who} hit the blockade for {dealt} hull")
    to_ships = fire_att // 2 if docked else 0
    if to_ships:
        dealt = combat._apply_damage(world, balance, to_ships, docked, rng, stats)
        if dealt:
            events.append(f"The blockade hit ships in the harbour for {dealt} hull")
    if guns and strength > 0:
        to_fort = fire_att - to_ships + bombard
        full = fp(guns * int(c["fort_toughness"]))
        lost = max(1, (to_fort * 100) // full) if to_fort > 0 else 0
        island.flags["fort_strength"] = max(0, strength - lost)
        if lost:
            events.append(
                f"The fort was hit (strength {strength}% -> {island.flags['fort_strength']}%)"
                + (" by mortars" if bombard else "")
            )
            if island.flags["fort_strength"] == 0:
                events.append("The fort's guns are SILENCED")
    for s in stats.crits:
        events.append(f"Critical hit: {s}")
    combat._sink_and_capture(world, balance, attackers, docked, rng, stats)
    combat._sink_and_capture(world, balance, docked, attackers, rng, stats)
    for name in stats.sunk:
        events.append(f"{name} SANK")
    for f in attackers + docked:
        if not f.ships:
            world.fleets.pop(f.id, None)


def _break_off(
    world: World, balance: Balance, island: Island, attackers: list[Fleet], events: list[str]
) -> list[Fleet]:
    """Blockaders battered past their stance's limit lift the blockade and sail clear."""
    keep: list[Fleet] = []
    for f in attackers:
        if f.id not in world.fleets or not f.ships:
            continue
        cur = sum(s.hull for s in f.ships.values())
        full = _max_hull([f], balance)
        lost = ratio(full - cur, full) if full else 0
        if lost >= combat._stance(balance, f.stance, "withdraw_at"):
            dest = combat._withdraw_hex(world, f, island.hex)
            if dest is not None:
                f.q, f.r = dest
            f.mission = None
            f.path = []
            f.progress = 0
            events.append(f"{f.name} broke off the blockade, too badly damaged to stay")
        else:
            keep.append(f)
    return keep


def _surrender(
    world: World,
    balance: Balance,
    island: Island,
    attackers: list[Fleet],
    bl: dict[str, Any],
    tide: int,
    log: EventLog,
    events: list[str],
) -> bool:
    """Progress has reached the top: land and take the island, or exact a tribute."""
    from tidewatch.rules.conquest import transfer_island

    c = _cfg(balance)
    need = int(balance.combat["occupation"]["min_marines"])
    by_owner: dict[int, int] = {}
    for f in attackers:
        by_owner[f.owner] = by_owner.get(f.owner, 0) + f.marines
    if by_owner:
        owner, marines = max(sorted(by_owner.items()), key=lambda kv: kv[1])
        if marines >= need:
            for f in attackers:
                if f.owner == owner:
                    f.marines = 0
                    f.mission = None
            name = world.players[owner].name
            events.append(f"{island.name} SURRENDERED: {name} landed {marines} marines")
            bl["winner"] = owner
            transfer_island(world, balance, island, owner, marines, tide, log)
            return True
    if not bl.get("tribute"):
        share = fp(c["tribute_share"])
        gold = mul(island.treasury, share)
        food = mul(island.storage.get("food", 0), share)
        island.treasury -= gold
        island.storage["food"] = island.storage.get("food", 0) - food
        payee = attackers[0].owner if attackers else bl["attacker"]
        if payee in world.players:
            world.players[payee].bank_gold += gold
        for f in attackers[:1]:
            free = max(0, cargo_capacity(f, balance) - f.cargo_used())
            if min(food, free) > 0:
                f.cargo["food"] = f.cargo.get("food", 0) + min(food, free)
        bl["tribute"] = gold // Q
        events.append(
            f"{island.name} would surrender, but nobody can land to take it: it paid "
            f"{gold // Q} gold and {food // Q} food in tribute and holds out"
        )
        log.add(payee, RESULTS, f"{island.name} paid {gold // Q} gold in tribute to lift the siege")
    else:
        events.append(f"{island.name} is ready to surrender: land marines to take it")
    return False


def _end(
    world: World, balance: Balance, bl: dict[str, Any], outcome: str, tide: int, log: EventLog
) -> None:
    bl["end"] = tide
    bl["outcome"] = outcome
    isl = world.islands.get(int(bl["island"]))
    name = isl.name if isl else "the island"
    texts = {
        "taken": f"The blockade of {name} ended: the island surrendered",
        "fell": f"The blockade of {name} ended: the island fell",
        "broken": f"The blockade of {name} was BROKEN",
        "lifted": f"The blockade of {name} is lifted",
    }
    defender = int(bl["defender"])
    attacker = int(bl["attacker"])
    log.add(defender if defender in world.players else None, RESULTS, texts[outcome])
    log.add(attacker if attacker in world.players else None, RESULTS, texts[outcome])
    if outcome == "broken" and isl is not None:
        chronicle(
            world,
            tide,
            "blockade_broken",
            f"{name} broke the blockade of {world.players[attacker].name}"
            if attacker in world.players
            else f"{name} broke its blockade",
            island=isl.id,
            a=defender,
            b=attacker,
        )
    # Keep only the most recent ended blockades.
    ended = sorted(k for k, v in world.blockades.items() if v.get("end") is not None)
    for k in ended[: max(0, len(ended) - int(_cfg(balance)["keep_ended"]))]:
        del world.blockades[k]


def _verdict(bl: dict[str, Any]) -> None:
    """Who is winning, for the record (and the client)."""
    snap = bl["history"][-1] if bl["history"] else None
    if snap is None:
        return
    a, d = snap["attack_power"], snap["defence_power"]
    if snap["progress"] >= 80 or (a > 2 * max(d, 1) and snap["gain"] > 0):
        bl["leading"] = "attacker"
    elif (snap["gain"] == 0 and d >= a) or d > a:
        bl["leading"] = "defender"
    else:
        bl["leading"] = "attacker"


def update_blockades(world: World, balance: Balance, tide: int, log: EventLog) -> set[int]:
    """Run every blockade for a Tide. Returns the ids of blockaded islands."""
    c = _cfg(balance)
    blocked: set[int] = set()
    unrest_at = int(balance.population["happiness"]["effects"]["unrest_threshold"])
    for _, isl in sorted(world.islands.items()):
        bl = active_for(world, isl.id)
        attackers = blockaders(world, isl)
        if bl is not None and isl.owner != bl["defender"]:
            outcome = "taken" if bl.get("winner") == isl.owner else "fell"
            _end(world, balance, bl, outcome, tide, log)
            bl = None
            isl.flags.pop("blockade_tides", None)
            if attackers:
                attackers = blockaders(world, isl)
        if not attackers:
            if bl is not None:
                peace = not at_war(world, int(bl["attacker"]), int(bl["defender"]))
                _end(world, balance, bl, "lifted" if peace else _why_gone(world, bl), tide, log)
            isl.flags.pop("blockade_tides", None)
            if "fort_strength" in isl.flags:
                s = fort_strength(isl) + int(100 * fp(c["fort_repair"]) // Q)
                if s >= 100:
                    del isl.flags["fort_strength"]
                else:
                    isl.flags["fort_strength"] = s
            continue

        blocked.add(isl.id)
        events: list[str] = []
        if bl is None and isl.owner is not None:
            lead = attackers[0].owner
            bid = world.new_id()
            bl = {
                "id": bid,
                "island": isl.id,
                "attacker": lead,
                "defender": isl.owner,
                "start": tide,
                "end": None,
                "outcome": None,
                "progress": 0,
                "history": [],
            }
            world.blockades[bid] = bl
            lead_name = world.players[lead].name
            log.add(isl.owner, CRITICAL, f"{isl.name} is under BLOCKADE by {lead_name}")
            log.add(lead, RESULTS, f"Your fleet has closed the harbour of {isl.name}")
            chronicle(
                world,
                tide,
                "blockade",
                f"{lead_name} blockaded {isl.name} ({world.players[isl.owner].name})",
                island=isl.id,
                a=lead,
                b=isl.owner or 0,
            )
            events.append(f"{lead_name} closed the harbour")
        n = isl.flags.get("blockade_tides", 0) + 1
        isl.flags["blockade_tides"] = n
        if n == int(c["starve_after"]):
            events.append("The fishing boats can't put out: food is running short")
            log.add(isl.owner, CRITICAL, f"{isl.name}: the blockade has stopped the fishing")

        rng = Rng(world.seed, tide, "blockade", isl.id)
        contested = _contested(world, isl)
        if bl is None:  # (an unowned island can't be blockaded: see blockaders)
            continue
        free = [f for f in attackers if f.battle is None]
        docked = [
            f for f in defenders(world, isl, tide) if f.battle is None and f.docked_island == isl.id
        ]
        if contested:
            events.append("A sea battle is fought for the harbour")
        if free:
            _duel(world, balance, isl, free, docked, rng, events)
            before = len(free)
            free = _break_off(world, balance, isl, free, events)
            if before and not free:
                bl["broke_off"] = True
        attackers = blockaders(world, isl)

        gain = 0
        if attackers and not contested:
            gain = int(c["progress_base"])
            if isl.storage.get("food", 0) <= 0:
                gain += int(c["progress_starving"])
                events.append(f"{isl.name} is starving")
            if isl.happiness < unrest_at:
                gain += int(c["progress_unrest"])
            bombard = sum(balance.ships[s.cls].bombard for f in attackers for s in f.ships.values())
            gain += mul(fp(bombard), fp(c["progress_per_bombard"])) // Q
            if fort_guns(isl, balance) and fort_strength(isl) > 50:
                gain = mul(fp(gain), fp(c["fort_slows"])) // Q
            bl["progress"] = min(int(c["surrender_at"]), int(bl["progress"]) + gain)

        defence = defenders(world, isl, tide)
        guns = fort_guns(isl, balance)
        snap = {
            "t": tide,
            "progress": int(bl["progress"]),
            "gain": gain,
            "contested": contested,
            "food": isl.storage.get("food", 0) // Q,
            "pop": isl.pop,
            "happiness": isl.happiness,
            "fort": fort_strength(isl) if guns else None,
            "fort_guns": guns * fort_strength(isl) // 100 if guns else 0,
            "attack_power": combat.side_power(attackers, balance) // Q,
            "defence_power": (
                combat.side_power(defence, balance) + fp(guns * fort_strength(isl) // 100)
            )
            // Q,
            "ships": _ships(attackers, "a", balance) + _ships(defence, "d", balance),
            "events": events,
        }
        bl["history"].append(snap)
        keep = int(c["history_tides"])
        if len(bl["history"]) > keep:
            bl["history"] = bl["history"][-keep:]

        surrender = bool(attackers) and int(bl["progress"]) >= int(c["surrender_at"])
        if (
            surrender
            and not contested
            and _surrender(world, balance, isl, attackers, bl, tide, log, events)
        ):
            isl.flags.pop("blockade_tides", None)
            blocked.discard(isl.id)
            _end(world, balance, bl, "taken", tide, log)
            continue
        _verdict(bl)
        if attackers and n > 1 and isl.storage.get("food", 0) <= 0:
            log.add(
                isl.owner, CRITICAL, f"{isl.name} has no food left: the blockade is starving it"
            )
    return blocked


def _why_gone(world: World, bl: dict[str, Any]) -> str:
    """Broken (sunk, struck, or sailed off badly hurt) or lifted (left in good order)."""
    if bl.get("broke_off"):
        return "broken"
    last = bl["history"][-1] if bl["history"] else None
    if last is None:
        return "lifted"
    ships = [s for s in last["ships"] if s["side"] == "a"]
    alive = {sid for f in world.fleets.values() for sid in f.ships}
    if not ships or all(s["id"] not in alive for s in ships):
        return "broken"
    hull = sum(s["hull"] for s in ships)
    full = sum(s["max"] for s in ships)
    return "broken" if full and hull * 10 < full * 6 else "lifted"


def food_modifier(island: Island, balance: Balance) -> int:
    """Multiplier on the island's food gathering under blockade (fixed-point)."""
    c = _cfg(balance)
    n = int(island.flags.get("blockade_tides", 0)) - int(c["starve_after"]) + 1
    if n <= 0:
        return Q
    return max(Q - fp(c["food_cut_max"]), Q - n * fp(c["food_cut_per_tide"]))


def fishing_stopped(island: Island, balance: Balance) -> bool:
    return int(island.flags.get("blockade_tides", 0)) >= int(_cfg(balance)["starve_after"])


def production_cut(island: Island, balance: Balance) -> int:
    return fp(_cfg(balance)["production_cut"]) if island.flags.get("blockade_tides", 0) else 0


# --- views -----------------------------------------------------------------------------


def summary(world: World, bl: dict[str, Any]) -> dict[str, Any]:
    isl = world.islands.get(int(bl["island"]))
    last = bl["history"][-1] if bl["history"] else {}

    def name(pid: int) -> str:
        return world.players[pid].name if pid in world.players else "?"

    return {
        "id": bl["id"],
        "island": bl["island"],
        "island_name": isl.name if isl else "?",
        "hex": [isl.q, isl.r] if isl else None,
        "attacker": bl["attacker"],
        "attacker_name": name(int(bl["attacker"])),
        "defender": bl["defender"],
        "defender_name": name(int(bl["defender"])),
        "start": bl["start"],
        "end": bl.get("end"),
        "outcome": bl.get("outcome"),
        "winner": bl.get("winner"),
        "winner_name": name(int(bl["winner"])) if bl.get("winner") is not None else None,
        "progress": bl["progress"],
        "leading": bl.get("leading"),
        "tribute": bl.get("tribute"),
        "attack_power": last.get("attack_power", 0),
        "defence_power": last.get("defence_power", 0),
        "ships_a": sum(1 for s in last.get("ships", []) if s["side"] == "a"),
        "ships_d": sum(1 for s in last.get("ships", []) if s["side"] == "d"),
    }


def detail(world: World, balance: Balance, bl: dict[str, Any]) -> dict[str, Any]:
    out = summary(world, bl)
    out["history"] = bl["history"]
    out["surrender_at"] = int(_cfg(balance)["surrender_at"])
    out["starve_after"] = int(_cfg(balance)["starve_after"])
    return out


def visible_to(
    world: World, balance: Balance, bl: dict[str, Any], pid: int, seen: set[Any]
) -> bool:
    """Parties to a blockade always see it; others only while they watch the island."""
    me = party_of(world, pid)
    for side in (int(bl["attacker"]), int(bl["defender"])):
        if side in world.players and party_of(world, side) == me:
            return True
    isl = world.islands.get(int(bl["island"]))
    return isl is not None and isl.hex in seen


__all__ = [
    "OUTCOMES",
    "active_for",
    "blockaders",
    "defenders",
    "detail",
    "fishing_stopped",
    "food_modifier",
    "fort_strength",
    "production_cut",
    "summary",
    "update_blockades",
    "visible_to",
]
