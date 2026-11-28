"""Wars, sea battles, evasion, surrender and repair (docs/07 7.1-7.4)."""

from __future__ import annotations

import statistics

from tidewatch.balance import Balance
from tidewatch.engine.tide import run_tide
from tidewatch.fixed import fp
from tidewatch.hexgrid import Hex, disk
from tidewatch.model import Fleet, Ship, World
from tidewatch.rules import combat, diplomacy
from tidewatch.rules import orders as ords
from tidewatch.rules.events import EventLog
from tidewatch.rules.movement import is_open_sea
from tidewatch.worldgen import generate_world


def _world(balance: Balance, seed: int = 11) -> tuple[World, int, int]:
    w = generate_world(seed, balance, players=2, npcs=0)
    a, b = sorted(w.players)
    for p in w.players.values():
        p.protected_until = 0
    return w, a, b


def _sea(w: World, near: Hex = (0, 0)) -> Hex:
    return next(h for h in disk(6, near) if is_open_sea(w, h))


def _fleet(
    w: World, balance: Balance, owner: int, at: Hex, ships: dict[str, int], stance: str = "balanced"
) -> Fleet:
    home = w.players[owner].home_island
    f = Fleet(
        id=w.new_id(),
        owner=owner,
        name=f"F{owner}",
        q=at[0],
        r=at[1],
        home_island=home or 0,
        stance=stance,
    )
    for cls, n in ships.items():
        sdef = balance.ships[cls]
        for _ in range(n):
            s = Ship(w.new_id(), cls, f"{cls}-{w.next_id}", sdef.hull, sdef.crew)
            f.ships[s.id] = s
    w.fleets[f.id] = f
    return f


def _at_war(w: World, a: int, b: int) -> None:
    w.wars[diplomacy.war_key(a, b)] = {"since": 0, "declared_by": a}


def _submit(w: World, balance: Balance, pid: int, order: dict) -> None:
    errs = ords.validate(w, balance, pid, order)
    assert errs == [], errs
    w.pending_orders.setdefault(pid, []).append(ords.normalize(w, balance, order))


def test_war_takes_a_full_tide_to_start(balance: Balance) -> None:
    w, a, b = _world(balance)
    _submit(w, balance, a, {"type": "declare_war", "target": b})
    run_tide(w, balance)  # announced
    assert not diplomacy.at_war(w, a, b)
    assert w.war_announcements
    run_tide(w, balance)  # active
    assert diplomacy.at_war(w, a, b)
    assert any(c["kind"] == "war_declared" for c in w.chronicle)


def test_cannot_declare_on_protected_player(balance: Balance) -> None:
    w, a, b = _world(balance)
    w.players[b].protected_until = 20
    errs = ords.validate(w, balance, a, {"type": "declare_war", "target": b})
    assert any("Harbor Charter" in e for e in errs)


def test_declaring_war_ends_your_own_protection(balance: Balance) -> None:
    w, a, b = _world(balance)
    w.players[a].protected_until = 20
    _submit(w, balance, a, {"type": "declare_war", "target": b})
    run_tide(w, balance)
    assert not diplomacy.is_protected(w, a)


def test_peace_needs_both_sides(balance: Balance) -> None:
    w, a, b = _world(balance)
    _at_war(w, a, b)
    _submit(w, balance, a, {"type": "offer_peace", "target": b})
    run_tide(w, balance)
    assert diplomacy.at_war(w, a, b)
    _submit(w, balance, b, {"type": "offer_peace", "target": a})
    run_tide(w, balance)
    assert not diplomacy.at_war(w, a, b)


def _fight(
    balance: Balance, seed: int, ships_a: dict[str, int], ships_b: dict[str, int], tides: int = 3
) -> tuple[World, Fleet, Fleet, list[combat.BattleOutcome]]:
    w, a, b = _world(balance)
    w.seed = seed
    h = _sea(w)
    fa = _fleet(w, balance, a, h, ships_a)
    fb = _fleet(w, balance, b, h, ships_b)
    _at_war(w, a, b)
    battle = combat.start_battle(w, a, b, h, [fa], [fb], 1)
    outs = []
    for t in range(tides):
        if battle["id"] not in w.battles:
            break
        outs.append(combat.resolve_battle(w, balance, battle, 1 + t))
    return w, fa, fb, outs


def test_worked_example_frigates_beat_brigantines(balance: Balance) -> None:
    """docs/07 7.2: 3 Frigates vs 5 Brigantines; Frigates usually win, losing ~20% hull."""
    frig_wins = 0
    frig_loss: list[float] = []
    for seed in range(60):
        w, fa, _fb, outs = _fight(balance, seed, {"frigate": 3}, {"brigantine": 5})
        res = outs[-1].result
        if res in ("b_withdrew", "b_destroyed"):
            frig_wins += 1
        hull = sum(s.hull for s in fa.ships.values()) if fa.id in w.fleets else 0
        frig_loss.append(1 - hull / 480)
    assert frig_wins >= 45, frig_wins  # Frigates win at least 75% of the time
    assert 0.08 <= statistics.median(frig_loss) <= 0.40, statistics.median(frig_loss)


def test_bigger_fleets_win_more(balance: Balance) -> None:
    wins = 0
    for seed in range(40):
        _, _, _, outs = _fight(balance, seed, {"frigate": 4}, {"frigate": 2})
        if outs[-1].result in ("b_withdrew", "b_destroyed"):
            wins += 1
    assert wins >= 36


def test_even_battles_can_last_several_tides(balance: Balance) -> None:
    lasted = 0
    for seed in range(30):
        _, _, _, outs = _fight(balance, seed, {"frigate": 3}, {"frigate": 3}, tides=4)
        if outs and outs[0].result == "continues":
            lasted += 1
    assert lasted >= 5


def test_contact_during_movement_starts_a_battle(balance: Balance) -> None:
    w, a, b = _world(balance)
    _at_war(w, a, b)
    h = _sea(w)
    fa = _fleet(w, balance, a, h, {"frigate": 2}, stance="aggressive")
    # B sails a merchant fleet straight through A's hex.
    path_start = next(x for x in disk(3, h) if is_open_sea(w, x) and x != h)
    fb = _fleet(w, balance, b, path_start, {"merchantman": 1})
    _submit(w, balance, b, {"type": "move", "fleet": fb.id, "to": [list(h)]})
    run_tide(w, balance)
    hit = fb.id not in w.fleets or any(s.hull < 60 for s in fb.ships.values())
    assert hit or fb.battle is not None or fa.battle is not None


def test_peaceful_fleets_never_fight(balance: Balance) -> None:
    w, a, b = _world(balance)
    h = _sea(w)
    fa = _fleet(w, balance, a, h, {"frigate": 2}, stance="aggressive")
    fb = _fleet(w, balance, b, h, {"merchantman": 1})
    w.fleets[fb.id].path = []
    run_tide(w, balance)
    assert all(s.hull == 160 for s in fa.ships.values())
    assert fb.id in w.fleets and fb.battle is None


def test_surrender_gives_up_half_the_cargo(balance: Balance) -> None:
    w, a, b = _world(balance)
    _at_war(w, a, b)
    h = _sea(w)
    start = next(x for x in disk(3, h) if is_open_sea(w, x) and x != h)
    fa = _fleet(w, balance, a, start, {"brigantine": 1}, stance="aggressive")
    fb = _fleet(w, balance, b, h, {"merchantman": 1}, stance="evasive")
    fb.cargo = {"spice": fp(100)}
    fb.surrender_cargo = True
    _submit(w, balance, a, {"type": "move", "fleet": fa.id, "to": [list(h)]})
    run_tide(w, balance)
    assert fb.cargo["spice"] == fp(50)
    assert fa.cargo["spice"] == fp(50)
    assert all(s.hull == 60 for s in fb.ships.values())


def test_peace_ends_an_ongoing_battle(balance: Balance) -> None:
    w, a, b = _world(balance)
    h = _sea(w)
    fa = _fleet(w, balance, a, h, {"frigate": 1})
    fb = _fleet(w, balance, b, h, {"frigate": 1})
    _at_war(w, a, b)
    combat.start_battle(w, a, b, h, [fa], [fb], 1)
    diplomacy.make_peace(w, a, b, 1, EventLog())
    assert not w.battles and fa.battle is None and fb.battle is None


def test_ships_in_battle_cannot_move(balance: Balance) -> None:
    w, a, b = _world(balance)
    h = _sea(w)
    fa = _fleet(w, balance, a, h, {"frigate": 1})
    fb = _fleet(w, balance, b, h, {"frigate": 1})
    _at_war(w, a, b)
    combat.start_battle(w, a, b, h, [fa], [fb], 1)
    errs = ords.validate(w, balance, a, {"type": "move", "fleet": fa.id, "to": [[0, 1]]})
    assert any("locked in battle" in e for e in errs)


def test_repair_at_home_shipyard_costs_materials(balance: Balance) -> None:
    from tidewatch.model import Building

    w, a, _ = _world(balance)
    home = w.islands[w.players[a].home_island]  # type: ignore[index]
    yard = w.new_id()
    home.buildings[yard] = Building(yard, "shipyard")
    f = _fleet(w, balance, a, home.hex, {"frigate": 1})
    f.docked_island = home.id
    ship = next(iter(f.ships.values()))
    ship.hull = 100
    ship.dismasted = True
    home.storage["planks"] = fp(50)
    home.storage["resin"] = fp(50)
    combat.burn_and_repair(w, balance, EventLog())
    assert ship.hull == 116  # 10% of 160
    assert not ship.dismasted
    assert home.storage["planks"] < fp(50)


def test_fire_burns_at_sea(balance: Balance) -> None:
    w, a, _ = _world(balance)
    f = _fleet(w, balance, a, _sea(w), {"sloop": 1})
    ship = next(iter(f.ships.values()))
    ship.fire = 2
    combat.burn_and_repair(w, balance, EventLog())
    assert ship.hull == 36 and ship.fire == 1
