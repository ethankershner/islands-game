"""Occupation, colonization, elimination and respawn (docs/07 7.7, 7.9; docs/11 11.4a).

Occupation: a fleet on an ``occupy`` mission at an enemy island whose pop is at or
below the size's threshold lands its marines. If they beat the defence, they hold the
island as a garrison. After 3 consecutive Tides of holding (garrison alive, an occupier
fleet within 2 hexes), the island changes hands with 10 Tides of unrest.

Colonization: a Settler's Barque carrying 40 colonists and the Founding Kit, at an
uninhabited island, founds a colony over 5 defenceless Tides.

Elimination: a player who owns no islands is eliminated. Humans may respawn; NPC
Captains leave the world for good.
"""

from __future__ import annotations

from tidewatch.balance import Balance
from tidewatch.fixed import Q, fp, mul, ratio, scale_int
from tidewatch.hexgrid import distance
from tidewatch.model import Building, Fleet, Island, World
from tidewatch.rng import Rng
from tidewatch.rules.buildings import add_goods
from tidewatch.rules.diplomacy import at_war, chronicle, end_wars_of, hostile
from tidewatch.rules.events import CRITICAL, RESULTS, EventLog
from tidewatch.rules.orders import cargo_capacity
from tidewatch.rules.raids import defence_strength

# --- occupation ----------------------------------------------------------------------


def occupation_threshold(island: Island, balance: Balance) -> int:
    return balance.sizes[island.size].occupation_threshold


def _landing(
    world: World, balance: Balance, attackers: int, island: Island, rng: Rng
) -> tuple[bool, int, int]:
    """Marines vs the island's defence. Returns (attacker_won, attackers_lost, defenders_lost)."""
    c = balance.combat["island"]
    attack = attackers * fp(c["marine_strength"])
    defence = defence_strength(island, balance, world)
    if defence <= 0:
        return True, 0, 0
    a2, d2 = (attack // Q) ** 2, (defence // Q) ** 2
    won = rng.chance(ratio(a2, a2 + d2) if a2 + d2 else Q)
    total = attack + defence
    a_lost = scale_int(attackers, mul(ratio(defence, total), rng.fp_between(fp(0.6), Q)))
    d_frac = mul(ratio(attack, total), rng.fp_between(fp(0.6), Q))
    militia = scale_int(island.pop, fp(c["militia_share"]))
    d_lost = scale_int(island.soldiers, d_frac) + scale_int(militia, d_frac)
    if won:
        d_lost = island.soldiers + island.marines + scale_int(militia, d_frac)
        island.soldiers = 0
        island.marines = 0
    else:
        island.soldiers -= scale_int(island.soldiers, d_frac)
    island.pop = max(0, island.pop - scale_int(militia, d_frac))
    return won, min(attackers, max(1, a_lost)), d_lost


def process_occupations(world: World, balance: Balance, tide: int, log: EventLog) -> None:
    oc = balance.combat["occupation"]
    # New attempts.
    for _, fleet in sorted(world.fleets.items()):
        m = fleet.mission
        if not m or m.get("type") != "occupy" or fleet.battle is not None:
            continue
        isl = world.islands.get(int(m["island"]))
        if isl is None or isl.owner is None or fleet.hex != isl.hex or isl.id in world.occupations:
            continue
        if not hostile(world, fleet.owner, isl.owner):
            continue
        if isl.flags.get("founding_remaining", 0) > 0:
            continue  # colonies are handled by colonization
        name = world.players[fleet.owner].name
        if isl.pop > occupation_threshold(isl, balance):
            log.add(
                fleet.owner,
                RESULTS,
                f"{isl.name} has too many people to occupy "
                f"({isl.pop} > {occupation_threshold(isl, balance)}); raid it first",
            )
            fleet.mission = None
            continue
        if fleet.marines < int(oc["min_marines"]):
            log.add(
                fleet.owner, RESULTS, f"{fleet.name} needs {oc['min_marines']} marines to occupy"
            )
            fleet.mission = None
            continue
        rng = Rng(world.seed, tide, "occupy", fleet.id, isl.id)
        won, lost, _killed = _landing(world, balance, fleet.marines, isl, rng)
        fleet.marines -= lost
        if not won or fleet.marines <= 0:
            log.add(fleet.owner, CRITICAL, f"Landing on {isl.name} failed ({lost} marines lost)")
            log.add(isl.owner, CRITICAL, f"{isl.name} threw back a landing by {name}")
            fleet.mission = None
            continue
        world.occupations[isl.id] = {
            "occupier": fleet.owner,
            "garrison": fleet.marines,
            "progress": 0,
            "started": tide,
        }
        fleet.marines = 0
        fleet.mission = None
        log.add(
            fleet.owner,
            CRITICAL,
            f"Marines landed on {isl.name}: holding it ({oc['tides']} Tides to take it)",
        )
        log.add(
            isl.owner,
            CRITICAL,
            f"{isl.name} is being OCCUPIED by {name}! Relieve it within "
            f"{oc['tides']} Tides (train soldiers or land marines)",
        )

    # Ongoing occupations.
    for iid, occ in sorted(world.occupations.items()):
        isl = world.islands[iid]
        occupier = int(occ["occupier"])
        owner = isl.owner
        if owner is None or not at_war(world, occupier, owner):
            del world.occupations[iid]
            continue
        # Relief: soldiers trained or marines landed on the island fight the garrison
        # (docs/07 7.7). The cowed militia does not.
        if isl.soldiers + isl.marines > 0:
            rng = Rng(world.seed, tide, "garrison", iid)
            c = balance.combat["island"]
            relief = mul(
                isl.soldiers * fp(c["soldier_strength"]) + isl.marines * fp(c["marine_strength"]),
                Q + balance.terrain_defense.get(isl.terrain, 0),
            )
            garrison = int(occ["garrison"])
            attack = garrison * fp(c["marine_strength"])
            a2, d2 = (attack // Q) ** 2, (relief // Q) ** 2
            garrison_holds = rng.chance(ratio(a2, a2 + d2) if a2 + d2 else Q)
            total = attack + relief
            g_lost = scale_int(garrison, mul(ratio(relief, total), rng.fp_between(fp(0.6), Q)))
            r_frac = mul(ratio(attack, total), rng.fp_between(fp(0.6), Q))
            if garrison_holds:
                isl.soldiers, isl.marines = 0, 0
                occ["garrison"] = max(1, garrison - g_lost)
            else:
                isl.soldiers -= scale_int(isl.soldiers, r_frac)
                isl.marines -= scale_int(isl.marines, r_frac)
                occ["garrison"] = 0
        near = any(
            f.owner == occupier and distance(f.hex, isl.hex) <= int(oc["fleet_within"])
            for f in world.fleets.values()
        )
        if occ["garrison"] <= 0 or not near:
            del world.occupations[iid]
            why = "the garrison was beaten" if occ["garrison"] <= 0 else "no fleet stayed nearby"
            log.add(occupier, CRITICAL, f"Occupation of {isl.name} failed: {why}")
            log.add(owner, CRITICAL, f"{isl.name} is free again: {why}")
            continue
        occ["progress"] = int(occ["progress"]) + 1
        if occ["progress"] < int(oc["tides"]):
            log.add(occupier, RESULTS, f"Holding {isl.name}: {occ['progress']}/{oc['tides']}")
            continue
        transfer_island(world, balance, isl, occupier, int(occ["garrison"]), tide, log)
        del world.occupations[iid]


def transfer_island(
    world: World,
    balance: Balance,
    isl: Island,
    new_owner: int,
    garrison: int,
    tide: int,
    log: EventLog,
) -> None:
    old = isl.owner
    old_name = world.players[old].name if old is not None else "nobody"
    new_name = world.players[new_owner].name
    isl.owner = new_owner
    isl.is_home = False
    isl.soldiers = garrison
    isl.marines = 0
    isl.training = []
    isl.build_queue = [p for p in isl.build_queue if p.started]
    isl.ship_queue = []
    isl.flags["unrest_until"] = tide + int(balance.combat["occupation"]["unrest_tides"])
    isl.happiness = min(isl.happiness, 40)
    # The previous owner's ships based here need a new home port.
    if old is not None:
        others = world.islands_of(old)
        for f in world.fleets_of(old):
            if f.home_island == isl.id:
                f.home_island = others[0].id if others else 0
        for f in world.fleets.values():
            if f.docked_island == isl.id and f.owner == old:
                f.docked_island = None
    unrest = int(balance.combat["occupation"]["unrest_tides"])
    log.add(
        new_owner,
        CRITICAL,
        f"{isl.name} is now YOURS (taken from {old_name}). Expect "
        f"{unrest} Tides of unrest (-30% production).",
    )
    log.add(old, CRITICAL, f"{isl.name} has fallen to {new_name}")
    chronicle(
        world,
        tide,
        "island_taken",
        f"{new_name} took {isl.name} from {old_name}",
        island=isl.id,
        a=new_owner,
        b=old if old is not None else 0,
    )


# --- colonization ---------------------------------------------------------------------


def colonize_cost(world: World, balance: Balance, pid: int) -> int:
    cc = balance.combat["colonize"]
    owned = len(world.islands_of(pid))
    return mul(fp(cc["fee"]), Q + owned * fp(cc["fee_per_island"]))


def colonize_problems(
    world: World, balance: Balance, pid: int, fleet: Fleet, isl: Island
) -> list[str]:
    cc = balance.combat["colonize"]
    errors: list[str] = []
    if isl.settled or isl.owner is not None or isl.npc_type is not None:
        errors.append(f"{isl.name} is not uninhabited")
    if isl.spawn:
        errors.append(f"{isl.name} is reserved as a spawn island for new captains")
    min_d = int(cc["min_distance_to_others"])
    for other in world.islands.values():
        if other.owner not in (None, pid) and distance(other.hex, isl.hex) <= min_d:
            errors.append(f"{isl.name} is within {min_d} hexes of {other.name}")
            break
    if not any(s.cls == "settlers_barque" for s in fleet.ships.values()):
        errors.append("the fleet needs a Settler's Barque")
    if fleet.colonists < int(cc["colonists"]):
        errors.append(f"the fleet needs {cc['colonists']} colonists aboard (has {fleet.colonists})")
    for res, q in cc["kit"].items():
        if fleet.cargo.get(str(res), 0) < fp(q):
            errors.append(f"the Founding Kit needs {q} {res} in the hold")
    if world.players[pid].bank_gold < colonize_cost(world, balance, pid):
        errors.append(f"the charter fee is {colonize_cost(world, balance, pid) // Q} gold (Bank)")
    return errors


def process_colonies(world: World, balance: Balance, tide: int, log: EventLog) -> None:
    cc = balance.combat["colonize"]
    # Founding starts.
    for _, fleet in sorted(world.fleets.items()):
        m = fleet.mission
        if not m or m.get("type") != "colonize" or fleet.battle is not None:
            continue
        isl = world.islands.get(int(m["island"]))
        if isl is None or fleet.hex != isl.hex:
            continue
        problems = colonize_problems(world, balance, fleet.owner, fleet, isl)
        fleet.mission = None
        if problems:
            log.add(
                fleet.owner, CRITICAL, f"Cannot found a colony on {isl.name}: {'; '.join(problems)}"
            )
            continue
        player = world.players[fleet.owner]
        player.bank_gold -= colonize_cost(world, balance, fleet.owner)
        for res, q in cc["kit"].items():
            fleet.cargo[str(res)] -= fp(q)
            add_goods(isl.storage, str(res), fp(q))
        fleet.colonists -= int(cc["colonists"])
        barque = next(sid for sid, s in sorted(fleet.ships.items()) if s.cls == "settlers_barque")
        del fleet.ships[barque]
        if not fleet.ships:
            del world.fleets[fleet.id]
        isl.owner = fleet.owner
        isl.flags["founding_remaining"] = int(cc["founding_tides"])
        isl.flags["founding_colonists"] = int(cc["colonists"])
        log.add(
            fleet.owner,
            CRITICAL,
            f"Founding a colony on {isl.name}: {cc['founding_tides']} "
            "Tides, with no defences until it's done",
        )
        chronicle(
            world,
            tide,
            "colony_founding",
            f"{player.name} began settling {isl.name}",
            island=isl.id,
            a=fleet.owner,
        )

    # Founding colonies: vulnerable, then complete.
    for _, isl in sorted(world.islands.items()):
        left = isl.flags.get("founding_remaining", 0)
        if left <= 0 or isl.owner is None:
            continue
        attackers = [
            f
            for f in world.fleets.values()
            if f.hex == isl.hex
            and f.owner != isl.owner
            and hostile(world, f.owner, isl.owner)
            and f.marines >= int(cc["cancel_marines"])
        ]
        if attackers:
            raider = min(attackers, key=lambda f: f.id)
            room = cargo_capacity(raider, balance) - raider.cargo_used()
            # Raiders grab the most valuable goods first.
            for res, q in sorted(
                isl.storage.items(), key=lambda kv: (-balance.base_value.get(kv[0], 0), kv[0])
            ):
                take = min(q, room)
                if take > 0:
                    add_goods(raider.cargo, res, take)
                    room -= take
            owner = isl.owner
            isl.storage = {}
            isl.owner = None
            isl.flags.pop("founding_remaining", None)
            isl.flags.pop("founding_colonists", None)
            log.add(
                owner,
                CRITICAL,
                f"The colony on {isl.name} was destroyed by {world.players[raider.owner].name}",
            )
            log.add(
                raider.owner, CRITICAL, f"Destroyed the colony on {isl.name} and took its supplies"
            )
            continue
        left -= 1
        isl.flags["founding_remaining"] = left
        if left > 0:
            continue
        isl.flags.pop("founding_remaining", None)
        isl.pop = isl.flags.pop("founding_colonists", int(cc["colonists"]))
        isl.settled = True
        isl.hall_level = 1
        isl.happiness = int(balance.population["happiness"]["default"])
        bid = world.new_id()
        isl.buildings[bid] = Building(bid, "harbor", 1)
        log.add(isl.owner, CRITICAL, f"The colony on {isl.name} is founded!")
        chronicle(
            world,
            tide,
            "colony",
            f"{world.players[isl.owner].name} founded {isl.name}",
            island=isl.id,
            a=isl.owner,
        )


# --- elimination and respawn ----------------------------------------------------------


def check_eliminations(world: World, balance: Balance, tide: int, log: EventLog) -> list[int]:
    out: list[int] = []
    for pid, player in sorted(world.players.items()):
        if player.state not in ("active", "idle"):
            continue
        owns = [i for i in world.islands.values() if i.owner == pid]
        if owns:
            continue
        taker = None
        for c in reversed(world.chronicle):
            if c.get("kind") == "island_taken" and c.get("b") == pid:
                taker = int(c["a"])
                break
        player.eliminated_by = taker
        out.append(pid)
        taker_name = world.players[taker].name if taker in world.players else "the sea"
        if player.kind == "npc":
            from tidewatch.rules.diplomacy import enemies_of

            for enemy in enemies_of(world, pid):
                log.add(
                    enemy,
                    CRITICAL,
                    f"{player.name} has been driven from the sea; your war with them is over",
                )
            player.state = "departed"
            for fid in [f.id for f in world.fleets_of(pid)]:
                del world.fleets[fid]
            end_wars_of(world, pid)
            chronicle(
                world,
                tide,
                "departed",
                f"{player.name} was driven from the sea by {taker_name}",
                a=pid,
                b=taker or 0,
            )
        else:
            player.state = "eliminated"
            log.add(
                pid,
                CRITICAL,
                "You have lost your last island. Submit a 'respawn' order to "
                "start again elsewhere, or keep sailing with what you have.",
            )
            chronicle(
                world,
                tide,
                "eliminated",
                f"{player.name} was driven from the sea by {taker_name}",
                a=pid,
                b=taker or 0,
            )
    return out


def respawn(world: World, balance: Balance, pid: int, tide: int, log: EventLog) -> Island | None:
    from tidewatch.rules.spawn import settle_home

    pc = balance.combat["protection"]
    player = world.players[pid]
    enemy = player.eliminated_by
    enemy_isles = [i for i in world.islands.values() if enemy is not None and i.owner == enemy]
    min_d = int(pc["respawn_min_distance"])
    friends = []  # M4: faction-mates
    candidates = [
        i
        for _, i in sorted(world.islands.items())
        if i.spawn and i.owner is None and all(distance(i.hex, e.hex) >= min_d for e in enemy_isles)
    ]
    if not candidates:
        log.add(pid, CRITICAL, "No spawn island is free right now; try again next Tide")
        return None
    del friends
    isl = candidates[0]
    farming = player.last_respawn_tide is not None and tide - player.last_respawn_tide < int(
        pc["respawn_farming_window"]
    )
    keep_fleets = bool(world.fleets_of(pid))
    settle_home(world, player, isl, balance, ships=not keep_fleets, reset_bank=False)
    player.bank_gold = max(player.bank_gold, 0)
    if farming:
        isl.storage = {}
        isl.treasury = 0
        player.protected_until = tide
    else:
        player.protected_until = tide + int(pc["respawn_tides"])
    player.state = "active"
    player.last_respawn_tide = tide
    for f in world.fleets_of(pid):
        f.home_island = isl.id
    log.add(
        pid,
        CRITICAL,
        f"You have a new home: {isl.name}"
        + ("" if farming else f" (protected until Tide {player.protected_until})"),
    )
    return isl
