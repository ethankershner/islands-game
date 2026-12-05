"""Occupation, colonization, elimination, respawn and protection (docs/07 7.7, 7.9; 11.4a)."""

from __future__ import annotations

from test_combat import _at_war, _fleet, _submit, _world
from test_raids import _home

from tidewatch.balance import Balance
from tidewatch.engine.tide import run_tide
from tidewatch.fixed import fp
from tidewatch.hexgrid import distance
from tidewatch.model import World
from tidewatch.rules import diplomacy
from tidewatch.rules import orders as ords
from tidewatch.worldgen import generate_world


def _occupy_setup(balance: Balance, pop: int = 20, marines: int = 40):
    w, a, b = _world(balance)
    _at_war(w, a, b)
    target = _home(w, b)
    target.pop = pop
    target.soldiers = 0
    f = _fleet(w, balance, a, target.hex, {"frigate": 1}, stance="aggressive")
    f.marines = marines
    return w, a, b, target, f


def test_occupation_needs_marines_and_low_pop(balance: Balance) -> None:
    w, a, b, target, f = _occupy_setup(balance, pop=80, marines=5)
    errs = ords.validate(w, balance, a, {"type": "occupy", "fleet": f.id, "island": target.id})
    assert any("at least 10 marines" in e for e in errs)
    f.marines = 40
    _submit(w, balance, a, {"type": "occupy", "fleet": f.id, "island": target.id})
    run_tide(w, balance)
    assert target.id not in w.occupations  # too many people: raid first
    assert target.owner == b


def test_occupation_takes_three_tides_then_transfers(balance: Balance) -> None:
    w, a, b, target, f = _occupy_setup(balance)
    f.mission = {"type": "occupy", "island": target.id}
    run_tide(w, balance)
    assert w.occupations[target.id]["occupier"] == a
    for _ in range(3):
        run_tide(w, balance)
    assert target.owner == a
    assert not target.is_home
    assert target.flags["unrest_until"] > w.tide
    assert any(c["kind"] == "island_taken" for c in w.chronicle)


def test_occupation_fails_if_the_fleet_leaves(balance: Balance) -> None:
    w, a, b, target, f = _occupy_setup(balance)
    f.mission = {"type": "occupy", "island": target.id}
    run_tide(w, balance)
    assert target.id in w.occupations
    f.q, f.r = f.q + 6, f.r  # far away (teleport for the test)
    run_tide(w, balance)
    assert target.id not in w.occupations
    assert target.owner == b


def test_losing_your_last_island_eliminates_and_respawn_works(balance: Balance) -> None:
    w, a, b, target, f = _occupy_setup(balance)
    bank_b = w.players[b].bank_gold
    f.mission = {"type": "occupy", "island": target.id}
    for _ in range(4):
        run_tide(w, balance)
    pb = w.players[b]
    assert pb.state == "eliminated" and pb.eliminated_by == a
    _submit(w, balance, b, {"type": "respawn"})
    run_tide(w, balance)
    assert pb.state == "active"
    new_home = w.islands[pb.home_island]  # type: ignore[index]
    assert new_home.owner == b and new_home.id != target.id
    assert all(distance(new_home.hex, i.hex) >= 10 for i in w.islands_of(a))
    assert pb.protected_until == w.tide + 7 - 1 or pb.protected_until >= w.tide
    assert pb.bank_gold >= bank_b - fp(50)  # the Bank balance is kept


def test_respawn_farming_gives_an_empty_package(balance: Balance) -> None:
    w, a, b, target, f = _occupy_setup(balance)
    pb = w.players[b]
    pb.last_respawn_tide = 0
    f.mission = {"type": "occupy", "island": target.id}
    for _ in range(4):
        run_tide(w, balance)
    _submit(w, balance, b, {"type": "respawn"})
    run_tide(w, balance)
    home = w.islands[pb.home_island]  # type: ignore[index]
    assert home.treasury < fp(100) and not diplomacy.is_protected(w, b)


def test_npc_losing_everything_departs(balance: Balance) -> None:
    w = generate_world(4, balance, players=1, npcs=2)
    a = next(p for p in w.players.values() if p.kind == "test").id
    npc = next(p for p in w.players.values() if p.kind == "npc").id
    w.players[a].protected_until = 0
    _at_war(w, a, npc)
    target = _home(w, npc)
    target.pop, target.soldiers = 20, 0
    f = _fleet(w, balance, a, target.hex, {"frigate": 1}, stance="aggressive")
    f.marines = 40
    f.mission = {"type": "occupy", "island": target.id}
    for _ in range(4):
        run_tide(w, balance)
    assert w.players[npc].state == "departed"
    assert not w.fleets_of(npc)
    assert not diplomacy.at_war(w, a, npc)


def _colony_fleet(w: World, balance: Balance, pid: int):
    home = _home(w, pid)
    f = _fleet(w, balance, pid, home.hex, {"settlers_barque": 1})
    f.docked_island = home.id
    f.colonists = 40
    f.cargo = {"planks": fp(100), "tools": fp(20), "food": fp(150)}
    target = min(
        (
            i
            for i in w.islands.values()
            if not i.settled
            and i.owner is None
            and not i.spawn
            and i.npc_type is None
            and all(
                distance(i.hex, o.hex) > 2 for o in w.islands.values() if o.owner not in (None, pid)
            )
        ),
        key=lambda i: (distance(i.hex, home.hex), i.id),
    )
    return f, target


def test_colonization_founds_a_colony_after_five_tides(balance: Balance) -> None:
    w, a, _ = _world(balance)
    f, target = _colony_fleet(w, balance, a)
    bank = w.players[a].bank_gold
    _submit(w, balance, a, {"type": "colonize", "fleet": f.id, "island": target.id})
    for _ in range(30):
        run_tide(w, balance)
        if target.settled:
            break
    assert target.settled and target.owner == a
    # 40 colonists land; the same Tide's population phase may move that by a little.
    assert 37 <= target.pop <= 41 and target.hall_level == 1
    assert any(b.type == "harbor" for b in target.buildings.values())
    assert w.players[a].bank_gold < bank  # charter fee paid


def test_colony_destroyed_while_founding(balance: Balance) -> None:
    w, a, b = _world(balance)
    f, target = _colony_fleet(w, balance, a)
    f.q, f.r = target.hex
    f.docked_island = None
    f.mission = {"type": "colonize", "island": target.id}
    run_tide(w, balance)
    assert target.flags.get("founding_remaining", 0) > 0
    _at_war(w, a, b)
    raider = _fleet(w, balance, b, target.hex, {"brigantine": 1}, stance="aggressive")
    raider.marines = 10
    run_tide(w, balance)
    assert target.owner is None
    assert raider.cargo.get("planks", 0) > 0


def test_new_players_are_protected(balance: Balance) -> None:
    w = generate_world(4, balance, players=2, npcs=0)
    a, b = sorted(w.players)
    assert w.players[a].protected_until == 14
    errs = ords.validate(w, balance, a, {"type": "declare_war", "target": b})
    assert any("Harbor Charter" in e for e in errs)
