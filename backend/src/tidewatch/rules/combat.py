"""Sea battles (Tide phase 5; docs/07 7.1-7.4, docs/06 6.4-6.5).

A battle is fought between two players' fleets in one hex, for up to 3 rounds per Tide.
If neither side is destroyed or withdraws, it continues at the next Tide and the fleets
involved cannot move. Every random draw comes from an Rng keyed by the battle and round.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from tidewatch.balance import Balance
from tidewatch.fixed import Q, fp, mul, ratio, scale_int
from tidewatch.hexgrid import Hex, distance, neighbors
from tidewatch.model import Fleet, Ship, World
from tidewatch.rng import Rng
from tidewatch.rules.buildings import has_building
from tidewatch.rules.events import CRITICAL, RESULTS, EventLog

CRIT_TYPES = ("dismasted", "fire", "gun_damage")


# --- strength ----------------------------------------------------------------------


def ship_power(ship: Ship, balance: Balance) -> int:
    """A rough fixed-point fighting strength: guns scaled by condition, plus hull / 5."""
    sdef = balance.ships[ship.cls]
    hull_frac = ratio(ship.hull, sdef.hull) if sdef.hull else 0
    return mul(fp(sdef.guns), hull_frac) + fp(ship.hull) // 5


def fleet_power(fleet: Fleet, balance: Balance) -> int:
    return sum(ship_power(s, balance) for s in fleet.ships.values())


def side_power(fleets: list[Fleet], balance: Balance) -> int:
    return sum(fleet_power(f, balance) for f in fleets)


def _stance(balance: Balance, stance: str, key: str) -> int:
    return fp(balance.combat["stances"].get(stance, balance.combat["stances"]["balanced"])[key])


def lead_stance(fleets: list[Fleet]) -> str:
    return min(fleets, key=lambda f: f.id).stance if fleets else "balanced"


def side_speed(fleets: list[Fleet], balance: Balance, fastest: bool) -> int:
    from tidewatch.rules.movement import fleet_speed

    speeds = [fleet_speed(f, balance) for f in fleets if f.ships]
    if not speeds:
        return 0
    return max(speeds) if fastest else min(speeds)


# --- engagement --------------------------------------------------------------------

AGGRESSIVE_MISSIONS = ("patrol", "plunder", "blockade", "intercept")


def wants_to_fight(own: list[Fleet], enemy: list[Fleet], balance: Balance) -> bool:
    for f in own:
        if f.stance == "aggressive" or (f.mission and f.mission.get("type") in AGGRESSIVE_MISSIONS):
            return True
    stance = lead_stance(own)
    if stance in ("evasive", "run_silent"):
        return False
    ratio_needed = balance.c("battle", "engage_power_ratio")
    return side_power(own, balance) >= mul(side_power(enemy, balance), ratio_needed)


def evade_chance(evader: list[Fleet], pursuer: list[Fleet], balance: Balance) -> int:
    e = balance.combat["evade"]
    diff = side_speed(evader, balance, fastest=False) - side_speed(pursuer, balance, fastest=True)
    chance = (
        fp(e["base"])
        + mul(fp(e["per_speed"]), diff)
        + _stance(balance, lead_stance(evader), "evade")
        + min(0, _stance(balance, lead_stance(pursuer), "evade"))  # aggressive pursuers hinder
    )
    return max(fp(e["min"]), min(fp(e["max"]), chance))


# --- battle state ------------------------------------------------------------------


@dataclass
class RoundStats:
    damage_by_a: int = 0
    damage_by_b: int = 0
    sunk: list[str] = field(default_factory=list)
    captured: list[str] = field(default_factory=list)
    crits: list[str] = field(default_factory=list)


@dataclass
class BattleOutcome:
    battle_id: int
    hex: Hex
    a: int
    b: int
    result: str  # continues | a_withdrew | b_withdrew | both_withdrew | a_destroyed | b_destroyed
    rounds: list[RoundStats] = field(default_factory=list)
    ships_lost_a: int = 0
    ships_lost_b: int = 0
    captured_by_a: int = 0
    captured_by_b: int = 0
    ships_total: int = 0
    hull_total: int = 0
    owners_a: list[int] = field(default_factory=list)
    owners_b: list[int] = field(default_factory=list)


def side_hull(world: World, fleet_ids: list[int]) -> int:
    return sum(
        s.hull for fid in fleet_ids if fid in world.fleets for s in world.fleets[fid].ships.values()
    )


def start_battle(
    world: World, a: int, b: int, hex_: Hex, fleets_a: list[Fleet], fleets_b: list[Fleet], tide: int
) -> dict[str, Any]:
    bid = world.new_id()
    battle = {
        "id": bid,
        "hex": [hex_[0], hex_[1]],
        "a": a,
        "b": b,
        "fleets_a": sorted(f.id for f in fleets_a),
        "fleets_b": sorted(f.id for f in fleets_b),
        "start_hull_a": side_hull(world, [f.id for f in fleets_a]),
        "start_hull_b": side_hull(world, [f.id for f in fleets_b]),
        "started": tide,
        "rounds": 0,
    }
    world.battles[bid] = battle
    for f in fleets_a + fleets_b:
        f.battle = bid
        f.path = []
        f.progress = 0
    return battle


def _alive(world: World, fleet_ids: list[int]) -> list[Fleet]:
    return [
        world.fleets[fid] for fid in fleet_ids if fid in world.fleets and world.fleets[fid].ships
    ]


def _fire(ship: Ship, fleet: Fleet, balance: Balance, rng: Rng, faction_mod: int = Q) -> int:
    sdef = balance.ships[ship.cls]
    bc = balance.combat["battle"]
    floor = fp(bc["damaged_fire_floor"])
    hull_frac = ratio(ship.hull, sdef.hull) if sdef.hull else 0
    fire = mul(fp(sdef.guns), floor + mul(Q - floor, hull_frac))
    crew_frac = ratio(ship.crew, sdef.crew) if sdef.crew else Q
    fire = mul(fire, max(balance.min_crew_speed_factor, min(Q, crew_frac)))
    fire = mul(fire, _stance(balance, fleet.stance, "damage"))
    fire = mul(fire, Q + ship.veterancy * fp(bc["veterancy_bonus"]))
    if ship.gun_damage:
        fire = mul(fire, fp(balance.combat["crits"]["gun_damage"]))
    fire = mul(fire, faction_mod)
    return mul(fire, rng.fp_between(fp(bc["random_min"]), fp(bc["random_max"])))


def faction_fire_mod(world: World, balance: Balance, owner: int) -> int:
    from tidewatch.rules.factions import bonus

    return Q + bonus(world, balance, owner, "fleet_damage")


def _apply_damage(
    world: World,
    balance: Balance,
    fire_total: int,
    targets: list[Fleet],
    rng: Rng,
    stats: RoundStats,
) -> int:
    """Spread fire over enemy ships by signature; return hull damage dealt."""
    bc = balance.combat["battle"]
    ships: list[tuple[Fleet, Ship, int]] = []
    for f in targets:
        for _, s in sorted(f.ships.items()):
            sdef = balance.ships[s.cls]
            w = sdef.signature
            if s.hull * 2 < sdef.hull:
                w = mul(w, fp(bc["finishing_weight"]))
            ships.append((f, s, w))
    total_w = sum(w for _, _, w in ships)
    if total_w <= 0:
        return 0
    dealt = 0
    for _f, s, w in ships:
        dmg = (fire_total * w // total_w) // Q
        if dmg <= 0:
            continue
        sdef = balance.ships[s.cls]
        dmg = min(dmg, s.hull)
        s.hull -= dmg
        dealt += dmg
        # Critical hits: possible when one round's damage exceeds the threshold share of max hull.
        if dmg * Q > fp(bc["crit_threshold"]) * sdef.hull and rng.chance(fp(bc["crit_chance"])):
            crit = rng.choice(CRIT_TYPES)
            if crit == "dismasted":
                s.dismasted = True
            elif crit == "fire":
                s.fire = int(balance.combat["crits"]["fire_tides"])
            else:
                s.gun_damage = True
            stats.crits.append(f"{s.name}: {crit.replace('_', ' ')}")
    return dealt


def _sink_and_capture(
    world: World,
    balance: Balance,
    losers: list[Fleet],
    captors: list[Fleet],
    rng: Rng,
    stats: RoundStats,
) -> tuple[int, int]:
    """Remove sunk ships, capture struck ones. Returns (sunk, captured)."""
    bc = balance.combat["battle"]
    sunk = captured = 0
    boarders = [f for f in captors if f.stance == "boarding" and f.marines > 0]
    for f in losers:
        for sid, s in sorted(f.ships.items()):
            sdef = balance.ships[s.cls]
            if s.hull <= 0:
                del f.ships[sid]
                sunk += 1
                stats.sunk.append(s.name)
                home = world.islands.get(f.home_island)
                if home is not None and home.owner == f.owner:
                    home.pop += scale_int(s.crew, fp(bc["sink_crew_survival"]))
                continue
            if boarders and s.hull * Q <= mul(fp(bc["capture_hull"]), fp(sdef.hull)):
                marines = sum(b.marines for b in boarders)
                chance = ratio(marines, marines + s.crew // 2 + 1)
                if rng.chance(chance):
                    captor = boarders[0]
                    prize = max(1, scale_int(sdef.crew, fp(bc["prize_crew"])))
                    prize = min(prize, captor.marines)
                    captor.marines -= prize
                    del f.ships[sid]
                    s.crew = prize
                    s.veterancy = 0
                    captor.ships[s.id] = s
                    captured += 1
                    stats.captured.append(s.name)
                    if captor.marines <= 0:
                        boarders = [b for b in boarders if b.marines > 0]
    return sunk, captured


def _withdraw_hex(world: World, fleet: Fleet, enemy_hex: Hex) -> Hex | None:
    for n in neighbors(enemy_hex):
        if world.in_bounds(n) and world.island_at(n) is None and distance(n, enemy_hex) == 1:
            return n
    return None


def _try_withdraw(
    world: World,
    balance: Balance,
    own: list[Fleet],
    enemy: list[Fleet],
    start_hull: int,
    rng: Rng,
    hex_: Hex,
) -> bool:
    if not own or start_hull <= 0:
        return False
    cur = sum(s.hull for f in own for s in f.ships.values())
    loss = ratio(start_hull - cur, start_hull)
    stance = lead_stance(own)
    if loss < _stance(balance, stance, "withdraw_at"):
        return False
    w = balance.combat["withdraw"]
    vet_ships = [s.veterancy for f in own for s in f.ships.values()]
    vet = (sum(vet_ships) * Q // len(vet_ships)) if vet_ships else 0
    diff = side_speed(own, balance, fastest=False) - side_speed(enemy, balance, fastest=True)
    chance = (
        fp(w["base"])
        + mul(fp(w["per_speed"]), diff)
        + _stance(balance, stance, "withdraw_bonus")
        + mul(vet, fp(balance.combat["battle"]["veterancy_bonus"]))
    )
    chance = max(fp(w["min"]), min(fp(w["max"]), chance))
    if not rng.chance(chance):
        return False
    for f in own:
        dest = _withdraw_hex(world, f, hex_)
        if dest is not None:
            f.q, f.r = dest
        f.path = []
        f.progress = 0
        f.docked_island = None
    return True


def _cleanup_fleets(world: World, fleet_ids: list[int]) -> None:
    for fid in fleet_ids:
        f = world.fleets.get(fid)
        if f is not None and not f.ships:
            del world.fleets[fid]


def resolve_battle(
    world: World, balance: Balance, battle: dict[str, Any], tide: int, plunder_hook: Any = None
) -> BattleOutcome:
    """Fight up to ``rounds_per_tide`` rounds of an ongoing battle."""
    bc = balance.combat["battle"]
    a, b = int(battle["a"]), int(battle["b"])
    hex_ = (int(battle["hex"][0]), int(battle["hex"][1]))
    out = BattleOutcome(int(battle["id"]), hex_, a, b, "continues")
    out.owners_a = sorted({world.fleets[f].owner for f in battle["fleets_a"] if f in world.fleets})
    out.owners_b = sorted({world.fleets[f].owner for f in battle["fleets_b"] if f in world.fleets})
    ships_before = sum(len(f.ships) for f in _alive(world, battle["fleets_a"] + battle["fleets_b"]))
    out.ships_total = ships_before
    out.hull_total = side_hull(world, battle["fleets_a"] + battle["fleets_b"])
    for rnd in range(int(bc["rounds_per_tide"])):
        fa, fb = _alive(world, battle["fleets_a"]), _alive(world, battle["fleets_b"])
        if not fa or not fb:
            break
        rng = Rng(world.seed, tide, "battle", battle["id"], battle["rounds"] + rnd)
        stats = RoundStats()
        fire_a = sum(
            _fire(s, f, balance, rng, faction_fire_mod(world, balance, f.owner))
            for f in fa
            for _, s in sorted(f.ships.items())
        )
        fire_b = sum(
            _fire(s, f, balance, rng, faction_fire_mod(world, balance, f.owner))
            for f in fb
            for _, s in sorted(f.ships.items())
        )
        stats.damage_by_a = _apply_damage(world, balance, fire_a, fb, rng, stats)
        stats.damage_by_b = _apply_damage(world, balance, fire_b, fa, rng, stats)
        sunk_b, cap_a = _sink_and_capture(world, balance, fb, fa, rng, stats)
        sunk_a, cap_b = _sink_and_capture(world, balance, fa, fb, rng, stats)
        out.ships_lost_a += sunk_a + cap_b
        out.ships_lost_b += sunk_b + cap_a
        out.captured_by_a += cap_a
        out.captured_by_b += cap_b
        out.rounds.append(stats)
        fa, fb = _alive(world, battle["fleets_a"]), _alive(world, battle["fleets_b"])
        if not fa or not fb:
            break
        wa = _try_withdraw(world, balance, fa, fb, int(battle["start_hull_a"]), rng, hex_)
        wb = _try_withdraw(world, balance, fb, fa, int(battle["start_hull_b"]), rng, hex_)
        if wa or wb:
            out.result = "both_withdrew" if wa and wb else ("a_withdrew" if wa else "b_withdrew")
            break
    battle["rounds"] = int(battle["rounds"]) + len(out.rounds)
    fa, fb = _alive(world, battle["fleets_a"]), _alive(world, battle["fleets_b"])
    if out.result == "continues":
        if not fa and not fb:
            out.result = "both_destroyed"
        elif not fa:
            out.result = "a_destroyed"
        elif not fb:
            out.result = "b_destroyed"
    if out.result != "continues":
        vmax = int(bc["veterancy_max"])
        for f in fa + fb:
            f.battle = None
            for s in f.ships.values():
                s.veterancy = min(vmax, s.veterancy + 1)
        if plunder_hook is not None:
            plunder_hook(out, fa, fb)
        _cleanup_fleets(world, battle["fleets_a"] + battle["fleets_b"])
        world.battles.pop(int(battle["id"]), None)
    else:
        _cleanup_fleets(world, battle["fleets_a"] + battle["fleets_b"])
        battle["fleets_a"] = [f.id for f in fa]
        battle["fleets_b"] = [f.id for f in fb]
    return out


def report(world: World, out: BattleOutcome, log: EventLog) -> None:
    """Write the battle result into both sides' Dispatches."""
    names = {out.a: world.players[out.a].name, out.b: world.players[out.b].name}
    dealt_a = sum(r.damage_by_a for r in out.rounds)
    dealt_b = sum(r.damage_by_b for r in out.rounds)
    sunk = [n for r in out.rounds for n in r.sunk]
    caps = [n for r in out.rounds for n in r.captured]
    crits = [n for r in out.rounds for n in r.crits]
    result_text = {
        "continues": "the battle continues next Tide",
        "a_withdrew": f"{names[out.a]} withdrew",
        "b_withdrew": f"{names[out.b]} withdrew",
        "both_withdrew": "both sides withdrew",
        "a_destroyed": f"{names[out.a]}'s fleet was destroyed",
        "b_destroyed": f"{names[out.b]}'s fleet was destroyed",
        "both_destroyed": "both fleets were destroyed",
    }[out.result]
    for side_owners, them, dealt, taken, lost in (
        (out.owners_a or [out.a], out.b, dealt_a, dealt_b, out.ships_lost_a),
        (out.owners_b or [out.b], out.a, dealt_b, dealt_a, out.ships_lost_b),
    ):
        for me in side_owners:
            text = (
                f"BATTLE at {list(out.hex)} vs {names[them]}'s side ({len(out.rounds)} rounds): "
                f"you dealt {dealt} hull damage and took {taken}; you lost {lost} ship(s). "
                f"{result_text[0].upper()}{result_text[1:]}."
            )
            if sunk:
                text += f" Sunk: {', '.join(sunk)}."
            if caps:
                text += f" Captured: {', '.join(caps)}."
            if crits:
                text += f" Critical hits: {'; '.join(crits[:6])}."
            log.add(
                me,
                CRITICAL if lost or out.result != "continues" else RESULTS,
                text,
                battle=out.battle_id,
            )


def is_major(out: BattleOutcome, balance: Balance) -> bool:
    bc = balance.combat["battle"]
    return out.ships_total >= int(bc["major_battle_ships"]) or out.hull_total >= int(
        bc["major_battle_hull"]
    )


# --- fire and repair (Tide phase 9) ------------------------------------------------


def burn_and_repair(world: World, balance: Balance, log: EventLog) -> None:
    rep = balance.combat["repair"]
    fire_dmg = fp(balance.combat["crits"]["fire_damage"])
    cost10 = {k: fp(v) for k, v in rep["cost_per_10_hull"].items()}
    for fid, fleet in sorted(world.fleets.items()):
        port = world.islands.get(fleet.docked_island) if fleet.docked_island else None
        own_port = port is not None and port.owner == fleet.owner
        yard = own_port and port is not None and has_building(port, "shipyard")
        harbor = own_port and port is not None and has_building(port, "harbor")
        for sid, s in sorted(fleet.ships.items()):
            sdef = balance.ships[s.cls]
            if s.fire > 0:
                if yard or harbor:
                    s.fire = 0
                else:
                    s.hull -= max(1, scale_int(sdef.hull, fire_dmg))
                    s.fire -= 1
                    if s.hull <= 0:
                        del fleet.ships[sid]
                        log.add(fleet.owner, CRITICAL, f"{s.name} burned and sank")
                        continue
            if not (yard or harbor) or port is None:
                continue
            if yard:
                s.dismasted = False
            s.gun_damage = False
            missing = sdef.hull - s.hull
            if missing <= 0:
                continue
            rate = fp(rep["shipyard_rate"] if yard else rep["harbor_rate"])
            heal = min(missing, max(1, scale_int(sdef.hull, rate)))
            # Pay per 10 hull, limited by the island's stock.
            for res, per in cost10.items():
                need = per * heal // 10
                have = port.storage.get(res, 0)
                if have < need:
                    heal = min(heal, (have * 10) // per) if per else heal
            if heal <= 0:
                continue
            for res, per in cost10.items():
                port.storage[res] = port.storage.get(res, 0) - per * heal // 10
            s.hull += heal
        if not fleet.ships:
            del world.fleets[fid]
