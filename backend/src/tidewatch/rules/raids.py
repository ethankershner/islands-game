"""Troops, island defence, raids and blockades (docs/07 7.5, 7.6, 7.8).

- Soldiers (garrison) and marines (raiders) are trained at a Barracks: 1 pop + 1 Arms
  each, 2 Tides. Marines wait on the island until a fleet embarks them.
- Island defence = militia (20% of pop at 0.5) + soldiers, x terrain, x Fort.
- A raid has three steps: the island's guns and docked ships fight the raiders for one
  round; then marines land and fight the garrison; then, if they win, they loot.
- A blockade (a hostile fleet on a blockade mission at the island) stops the island's
  Exchange orders from filling, and after 3 Tides costs happiness every Tide.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from tidewatch.balance import Balance
from tidewatch.fixed import Q, fp, mul, ratio, scale_int
from tidewatch.model import Fleet, Island, Ship, World
from tidewatch.rng import Rng
from tidewatch.rules import combat
from tidewatch.rules.buildings import add_goods, storage_cap
from tidewatch.rules.diplomacy import at_war
from tidewatch.rules.events import CRITICAL, RESULTS, EventLog
from tidewatch.rules.orders import cargo_capacity

# --- troops --------------------------------------------------------------------------


def marine_capacity(fleet: Fleet, balance: Balance) -> int:
    return sum(balance.ships[s.cls].marines for s in fleet.ships.values())


def fort_level(island: Island) -> int:
    levels = [b.level for b in island.buildings.values() if b.type == "fort"]
    return max(levels) if levels else 0


def defence_strength(island: Island, balance: Balance, world: World | None = None) -> int:
    """Total garrison strength, fixed-point (Kingdoms get a garrison bonus)."""
    c = balance.combat["island"]
    militia = scale_int(island.pop, fp(c["militia_share"]))
    strength = (
        militia * fp(c["militia_strength"])
        + island.soldiers * fp(c["soldier_strength"])
        + island.marines * fp(c["marine_strength"])
    )
    strength = mul(strength, Q + balance.terrain_defense.get(island.terrain, 0))
    if fort_level(island):
        strength = mul(strength, fp(c["fort_garrison_mult"]))
    if world is not None:
        from tidewatch.rules.factions import bonus

        strength = mul(strength, Q + bonus(world, balance, island.owner, "garrison"))
    return strength


def start_training(
    island: Island, unit: str, count: int, balance: Balance, time_mult: int = Q
) -> int:
    """Pay 1 pop + Arms per unit and queue them. Returns how many were started."""
    cost = {k: fp(v) for k, v in balance.combat["island"]["train_cost"].items()}
    afford = min(count, max(0, island.pop - 5))
    for res, per in cost.items():
        afford = min(afford, island.storage.get(res, 0) // per if per else afford)
    if afford <= 0:
        return 0
    island.pop -= afford
    for res, per in cost.items():
        island.storage[res] -= per * afford
    base = int(balance.combat["island"]["train_time"])
    island.training.append(
        {"unit": unit, "count": afford, "remaining": max(1, mul(fp(base), time_mult) // Q)}
    )
    return afford


def advance_training(island: Island, log: EventLog) -> None:
    done = []
    for t in island.training:
        t["remaining"] = int(t["remaining"]) - 1
        if int(t["remaining"]) <= 0:
            done.append(t)
    for t in done:
        island.training.remove(t)
        n = int(t["count"])
        if t["unit"] == "soldier":
            island.soldiers += n
        else:
            island.marines += n
        log.add(island.owner, RESULTS, f"{island.name}: {n} {t['unit']}s ready")


# --- raids ---------------------------------------------------------------------------


@dataclass
class RaidResult:
    island: int
    raider: int
    approach_damage_to_raider: int = 0
    approach_damage_to_defence: int = 0
    attacker_strength: int = 0
    defence_strength: int = 0
    landed: bool = False
    won: bool = False
    marines_lost: int = 0
    defenders_lost: int = 0
    loot: dict[str, int] = field(default_factory=dict)
    gold: int = 0
    pop_lost: int = 0
    buildings_hit: list[str] = field(default_factory=list)


def _fort_fleet(island: Island, balance: Balance, world: World) -> Fleet | None:
    """The island's coastal battery as a pseudo-fleet (never sinks)."""
    lvl = fort_level(island)
    if not lvl:
        return None
    guns = int(balance.combat["island"]["fort_guns"][lvl])
    f = Fleet(
        id=-island.id,
        owner=island.owner or 0,
        name=f"Fort of {island.name}",
        q=island.q,
        r=island.r,
        home_island=island.id,
    )
    # A battery is a "ship" with the fort's guns and effectively infinite hull.
    f.ships[-1] = Ship(-1, "fort", "battery", 999, 1)
    f.mission = {"guns": guns}
    return f


def _battery_fire(fort: Fleet, rng: Rng, balance: Balance) -> int:
    assert fort.mission is not None
    bc = balance.combat["battle"]
    return mul(
        fp(int(fort.mission["guns"])), rng.fp_between(fp(bc["random_min"]), fp(bc["random_max"]))
    )


def resolve_raid(
    world: World, balance: Balance, fleet: Fleet, island: Island, tide: int, log: EventLog
) -> RaidResult:
    rc = balance.combat["raid"]
    res = RaidResult(island.id, fleet.owner)
    rng = Rng(world.seed, tide, "raid", fleet.id, island.id)
    defender = island.owner
    docked = [
        f
        for _, f in sorted(world.fleets.items())
        if f.docked_island == island.id and f.owner == defender and f.ships
    ]
    fort = _fort_fleet(island, balance, world)

    # A) Approach: one round between the raiders and the island's guns + docked ships.
    start_hull = sum(s.hull for s in fleet.ships.values())
    stats = combat.RoundStats()
    fire_def = sum(combat._fire(s, f, balance, rng) for f in docked for s in f.ships.values())
    if fort is not None:
        fire_def += _battery_fire(fort, rng, balance)
    fire_raid = sum(combat._fire(s, fleet, balance, rng) for s in fleet.ships.values())
    res.approach_damage_to_raider = combat._apply_damage(
        world, balance, fire_def, [fleet], rng, stats
    )
    if docked:
        res.approach_damage_to_defence = combat._apply_damage(
            world, balance, fire_raid, docked, rng, stats
        )
    combat._sink_and_capture(world, balance, [fleet], docked, rng, stats)
    combat._sink_and_capture(world, balance, docked, [fleet], rng, stats)
    for f in docked:
        if not f.ships:
            world.fleets.pop(f.id, None)
    if not fleet.ships:
        world.fleets.pop(fleet.id, None)
        log.add(fleet.owner, CRITICAL, f"Raid on {island.name} failed: the raiders were sunk")
        log.add(defender, RESULTS, f"{island.name} sank a raiding fleet")
        return res
    if combat._try_withdraw(world, balance, [fleet], docked, start_hull, rng, island.hex):
        fleet.mission = None
        log.add(fleet.owner, CRITICAL, f"Raid on {island.name}: driven off by the island's guns")
        log.add(defender, RESULTS, f"{island.name}'s guns drove off a raid")
        return res

    # B) Landing.
    res.landed = True
    c = balance.combat["island"]
    attack = fleet.marines * fp(c["marine_strength"])
    defence = defence_strength(island, balance, world)
    res.attacker_strength, res.defence_strength = attack, defence
    a2, d2 = (attack // Q) ** 2, (defence // Q) ** 2
    p_win = ratio(a2, a2 + d2) if a2 + d2 else Q
    res.won = rng.chance(p_win)
    total = attack + defence
    att_loss_frac = mul(ratio(defence, total) if total else 0, rng.fp_between(fp(0.6), Q))
    def_loss_frac = mul(ratio(attack, total) if total else 0, rng.fp_between(fp(0.6), Q))
    res.marines_lost = min(
        fleet.marines, max(1 if defence else 0, scale_int(fleet.marines, att_loss_frac))
    )
    fleet.marines -= res.marines_lost
    soldiers_lost = scale_int(island.soldiers, def_loss_frac)
    militia_lost = scale_int(scale_int(island.pop, fp(c["militia_share"])), def_loss_frac)
    if res.won:
        soldiers_lost = island.soldiers
    island.soldiers -= soldiers_lost
    island.pop = max(0, island.pop - militia_lost)
    res.defenders_lost = soldiers_lost + militia_lost

    fleet.mission = None
    if not res.won:
        log.add(
            fleet.owner,
            CRITICAL,
            f"Raid on {island.name} repulsed: lost {res.marines_lost} "
            f"marines (killed {res.defenders_lost} defenders)",
        )
        log.add(
            defender,
            CRITICAL,
            f"{island.name} repulsed a raid by "
            f"{world.players[fleet.owner].name}; lost {res.defenders_lost} defenders",
        )
        island.flags["last_raided_tide"] = tide
        return res

    # C) Loot and damage.
    stripped = island.flags.get("stripped_until", -1) > tide
    share = fp(rc["stripped_loot_share"]) if stripped else fp(rc["loot_share"])
    cap = storage_cap(island, balance)
    warehouse_cap = cap - balance.hall_storage
    protected = mul(ratio(warehouse_cap, cap) if cap else 0, fp(rc["warehouse_protection"]))
    room = cargo_capacity(fleet, balance) - fleet.cargo_used()
    hold_full = room <= 0
    # Fill the hold with the most valuable goods per unit first (playtest run-002 W5).
    for r_name, have in sorted(
        island.storage.items(),
        key=lambda kv: (-balance.base_value.get(kv[0], 0), kv[0]),
    ):
        if have <= 0 or room <= 0:
            continue
        take = mul(mul(have, share), Q - protected)
        take = min(take, room)
        if take <= 0:
            continue
        island.storage[r_name] -= take
        add_goods(fleet.cargo, r_name, take)
        res.loot[r_name] = take
        room -= take
    gold = mul(island.treasury, share)
    island.treasury -= gold
    world.players[fleet.owner].bank_gold += gold
    res.gold = gold
    lost = scale_int(island.pop, rng.fp_between(fp(rc["pop_loss_min"]), fp(rc["pop_loss_max"])))
    island.pop = max(0, island.pop - lost)
    res.pop_lost = lost + militia_lost
    for bid, b in sorted(island.buildings.items()):
        if rng.chance(fp(rc["building_damage_chance"])):
            if b.level > 1:
                b.level -= 1
                res.buildings_hit.append(f"{b.type} -> L{b.level}")
            else:
                del island.buildings[bid]
                res.buildings_hit.append(f"{b.type} destroyed")
    island.flags["ravaged_until"] = tide + int(rc["ravaged_tides"])
    island.flags["stripped_until"] = tide + int(rc["stripped_tides"])
    island.flags["last_raided_tide"] = tide
    loot_txt = ", ".join(f"{v / Q:.0f} {k}" for k, v in sorted(res.loot.items())) or (
        "no goods (the hold was already full)" if hold_full else "no goods"
    )
    hits = f" Buildings hit: {', '.join(res.buildings_hit)}." if res.buildings_hit else ""
    log.add(
        fleet.owner,
        CRITICAL,
        f"RAID on {island.name} succeeded: took {loot_txt} and "
        f"{gold / Q:.0f} gold; lost {res.marines_lost} marines.{hits}",
        island=island.id,
    )
    log.add(
        defender,
        CRITICAL,
        f"{island.name} was RAIDED by {world.players[fleet.owner].name}: "
        f"lost {loot_txt}, {gold / Q:.0f} gold and {res.pop_lost} pop.{hits}",
        island=island.id,
    )
    return res


# --- blockades -----------------------------------------------------------------------


def blockaders(world: World, island: Island) -> list[Fleet]:
    if island.owner is None:
        return []
    return [
        f
        for _, f in sorted(world.fleets.items())
        if f.mission
        and f.mission.get("type") == "blockade"
        and f.mission.get("island") == island.id
        and f.hex == island.hex
        and f.battle is None
        and f.ships
        and at_war(world, f.owner, island.owner)
    ]


def update_blockades(world: World, balance: Balance, tide: int, log: EventLog) -> set[int]:
    """Count blockade Tides and apply effects. Returns the ids of blockaded islands."""
    blocked: set[int] = set()
    for _, isl in sorted(world.islands.items()):
        if blockaders(world, isl):
            blocked.add(isl.id)
            n = isl.flags.get("blockade_tides", 0) + 1
            isl.flags["blockade_tides"] = n
            if n == 1:
                log.add(isl.owner, CRITICAL, f"{isl.name} is under BLOCKADE")
        elif isl.flags.pop("blockade_tides", 0):
            log.add(isl.owner, RESULTS, f"The blockade of {isl.name} is lifted")
    return blocked


def is_ravaged(island: Island, tide: int) -> bool:
    return island.flags.get("ravaged_until", -1) > tide


def unrest(island: Island, tide: int) -> bool:
    return island.flags.get("unrest_until", -1) > tide
