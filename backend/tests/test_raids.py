"""Troops, island defence, raids and blockades (docs/07 7.5, 7.6, 7.8)."""

from __future__ import annotations

from test_combat import _at_war, _fleet, _submit, _world

from tidewatch.balance import Balance
from tidewatch.engine.tide import run_tide
from tidewatch.fixed import Q, fp
from tidewatch.model import Building, Island, World
from tidewatch.rules import orders as ords
from tidewatch.rules import raids
from tidewatch.rules.economy import run_economy
from tidewatch.rules.events import EventLog


def _home(w: World, pid: int) -> Island:
    return w.islands[w.players[pid].home_island]  # type: ignore[index]


def _add(isl: Island, w: World, btype: str, level: int = 1) -> None:
    bid = w.new_id()
    isl.buildings[bid] = Building(bid, btype, level)


def test_training_needs_barracks_arms_and_two_tides(balance: Balance) -> None:
    w, a, _ = _world(balance)
    home = _home(w, a)
    order = {"type": "train", "island": home.id, "unit": "marine", "count": 10}
    assert any("Barracks" in e for e in ords.validate(w, balance, a, order))
    _add(home, w, "barracks")
    assert any("Arms" in e for e in ords.validate(w, balance, a, order))
    home.storage["arms"] = fp(10)
    pop = home.pop
    _submit(w, balance, a, order)
    run_tide(w, balance)
    assert home.marines == 0 and home.training
    assert home.pop <= pop - 10 + 3  # 10 people went to train (pop may also grow a little)
    run_tide(w, balance)
    assert home.marines == 10 and not home.training


def test_embark_respects_marine_capacity(balance: Balance) -> None:
    w, a, _ = _world(balance)
    home = _home(w, a)
    home.marines = 100
    f = _fleet(w, balance, a, home.hex, {"brigantine": 1})  # carries 30
    f.docked_island = home.id
    assert ords.validate(w, balance, a, {"type": "embark", "fleet": f.id, "count": 31})
    _submit(w, balance, a, {"type": "embark", "fleet": f.id, "count": 30})
    run_tide(w, balance)
    assert f.marines == 30 and home.marines == 70


def test_defence_strength(balance: Balance) -> None:
    w, a, _ = _world(balance)
    home = _home(w, a)
    home.pop, home.soldiers, home.terrain = 50, 20, "flat"
    # militia 10 x 0.5 + 20 soldiers = 25
    assert raids.defence_strength(home, balance) == fp(25)
    _add(home, w, "fort")
    assert raids.defence_strength(home, balance) == fp(30)
    home.terrain = "cliffs"
    assert raids.defence_strength(home, balance) == fp(39)


def _raid_setup(balance: Balance, marines: int, ships: dict[str, int], seed: int = 11):
    w, a, b = _world(balance, seed)
    _at_war(w, a, b)
    target = _home(w, b)
    f = _fleet(w, balance, a, target.hex, ships, stance="aggressive")
    f.marines = marines
    f.mission = {"type": "raid", "island": target.id}
    return w, a, b, target, f


def test_successful_raid_loots_and_ravages(balance: Balance) -> None:
    w, a, b, target, f = _raid_setup(balance, 80, {"galleon": 1})
    target.soldiers = 0
    timber, gold, pop = target.storage["timber"], target.treasury, target.pop
    bank = w.players[a].bank_gold
    run_tide(w, balance)
    assert f.cargo.get("timber", 0) > 0
    assert target.storage["timber"] < timber
    assert target.treasury < gold
    assert w.players[a].bank_gold > bank
    assert target.pop < pop
    assert target.flags["ravaged_until"] > w.tide
    assert f.mission is None  # one raid per order


def test_strong_garrison_repulses_raid(balance: Balance) -> None:
    w, a, b, target, f = _raid_setup(balance, 10, {"brigantine": 1})
    target.soldiers = 80
    timber = target.storage["timber"]
    run_tide(w, balance)
    assert f.cargo.get("timber", 0) == 0
    assert target.storage["timber"] >= timber
    assert f.marines < 10


def test_fort_guns_can_drive_off_weak_raiders(balance: Balance) -> None:
    driven = 0
    for seed in range(20):
        w, a, b, target, f = _raid_setup(balance, 10, {"sloop": 1}, seed)
        _add(target, w, "fort", level=3)  # 50 guns
        run_tide(w, balance)
        if f.id not in w.fleets or not f.cargo.get("timber"):
            driven += 1
    assert driven >= 15


def test_stripped_island_yields_little(balance: Balance) -> None:
    w, a, b, target, f = _raid_setup(balance, 80, {"galleon": 1})
    target.flags["stripped_until"] = 99
    timber = target.storage["timber"]
    run_tide(w, balance)
    taken = f.cargo.get("timber", 0)
    assert 0 < taken <= timber // 10 + Q


def test_blockade_stops_trade_and_hurts_happiness(balance: Balance) -> None:
    w, a, b = _world(balance)
    _at_war(w, a, b)
    target = _home(w, b)
    _add(target, w, "market")
    f = _fleet(w, balance, a, target.hex, {"frigate": 1}, stance="aggressive")
    f.mission = {"type": "blockade", "island": target.id}
    hap = target.happiness
    for _ in range(4):
        run_tide(w, balance)
    assert target.flags["blockade_tides"] == 4
    assert target.happiness < hap
    f.mission = None
    run_tide(w, balance)
    assert "blockade_tides" not in target.flags


def test_soldiers_cost_upkeep(balance: Balance) -> None:
    w, a, _ = _world(balance)
    home = _home(w, a)
    base = run_economy(w, balance, 1)[home.id].building_upkeep
    home.soldiers = 10
    assert run_economy(w, balance, 2)[home.id].building_upkeep == base + fp(5)


def test_raid_requires_war_and_marines(balance: Balance) -> None:
    w, a, b = _world(balance)
    target = _home(w, b)
    f = _fleet(w, balance, a, (target.q, target.r + 0), {"brigantine": 1})
    errs = ords.validate(w, balance, a, {"type": "raid", "fleet": f.id, "island": target.id})
    assert any("not at war" in e for e in errs)
    _at_war(w, a, b)
    errs = ords.validate(w, balance, a, {"type": "raid", "fleet": f.id, "island": target.id})
    assert any("no marines" in e for e in errs)
    f.marines = 5
    assert ords.validate(w, balance, a, {"type": "raid", "fleet": f.id, "island": target.id}) == []
    raids.advance_training(target, EventLog())  # no-op on an empty queue
