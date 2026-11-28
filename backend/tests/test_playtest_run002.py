"""Regression tests for playtest run-002 (the Warmonger) findings."""

from __future__ import annotations

from pathlib import Path

import pytest
from test_combat import _at_war, _fleet, _sea, _submit, _world
from test_raids import _home

from tidewatch.balance import Balance
from tidewatch.cli import main
from tidewatch.engine.runner import step
from tidewatch.engine.tide import run_tide
from tidewatch.fixed import fp
from tidewatch.hexgrid import disk
from tidewatch.npc.planner import plan
from tidewatch.rules.movement import is_open_sea
from tidewatch.worldgen import generate_world


def test_w4_surrendering_merchant_does_not_freeze_the_pursuer(balance: Balance) -> None:
    w, a, b = _world(balance)
    _at_war(w, a, b)
    h = _sea(w)
    far = next(x for x in disk(5, h) if is_open_sea(w, x) and x != h and abs(x[0] - h[0]) >= 4)
    merchant = _fleet(w, balance, b, h, {"merchantman": 1}, stance="evasive")
    merchant.surrender_cargo = True
    raider = _fleet(w, balance, a, h, {"sloop": 1}, stance="aggressive")
    _submit(w, balance, a, {"type": "move", "fleet": raider.id, "to": [list(far)]})
    moved = False
    for _ in range(3):
        run_tide(w, balance)
        if raider.hex != h:
            moved = True
            break
    assert moved, "the raider stayed stuck on the surrendering merchant"


def test_w4_fleets_that_both_avoid_combat_do_not_stop(balance: Balance) -> None:
    w, a, b = _world(balance)
    _at_war(w, a, b)
    h = _sea(w)
    start = next(x for x in disk(4, h) if is_open_sea(w, x) and x != h)
    _fleet(w, balance, b, h, {"merchantman": 1}, stance="evasive")
    mover = _fleet(w, balance, a, start, {"merchantman": 1}, stance="evasive")
    beyond = next(x for x in disk(8, h) if is_open_sea(w, x) and x not in (h, start))
    _submit(w, balance, a, {"type": "move", "fleet": mover.id, "to": [list(h), list(beyond)]})
    run_tide(w, balance)
    run_tide(w, balance)
    assert mover.hex != h


def test_w9_militia_does_not_break_an_occupation(balance: Balance) -> None:
    w, a, b = _world(balance)
    _at_war(w, a, b)
    target = _home(w, b)
    target.pop, target.soldiers = 35, 0  # militia only
    f = _fleet(w, balance, a, target.hex, {"sloop": 1}, stance="aggressive")
    f.marines = 10
    f.mission = {"type": "occupy", "island": target.id}
    for _ in range(4):
        run_tide(w, balance)
    assert target.owner == a


def test_w9_relief_troops_can_break_an_occupation(balance: Balance) -> None:
    w, a, b = _world(balance)
    _at_war(w, a, b)
    target = _home(w, b)
    target.pop, target.soldiers = 30, 0
    f = _fleet(w, balance, a, target.hex, {"sloop": 1}, stance="aggressive")
    f.marines = 10
    f.mission = {"type": "occupy", "island": target.id}
    run_tide(w, balance)
    assert target.id in w.occupations
    target.soldiers = 60  # a relief force arrives
    run_tide(w, balance)
    assert target.id not in w.occupations and target.owner == b


def test_w5_small_holds_take_the_most_valuable_goods(balance: Balance) -> None:
    w, a, b = _world(balance)
    _at_war(w, a, b)
    target = _home(w, b)
    target.storage["spice"] = fp(40)
    target.soldiers = 0
    target.pop = 5  # almost no militia, so the landing is sure to succeed
    f = _fleet(w, balance, a, target.hex, {"sloop": 1}, stance="aggressive")  # 20 cargo
    f.marines = 10
    f.mission = {"type": "raid", "island": target.id}
    run_tide(w, balance)
    assert f.cargo.get("spice", 0) > 0
    assert f.cargo.get("stone", 0) == 0


def test_w3_npc_at_war_makes_room_for_barracks(balance: Balance) -> None:
    from tidewatch.model import Building, Project
    from tidewatch.rules.buildings import slots_total, slots_used

    w = generate_world(9, balance, players=0, npcs=2)
    a, b = sorted(w.players)
    _at_war(w, a, b)
    home = w.islands[w.players[b].home_island]  # type: ignore[index]
    for btype in ("market", "weavery", "quarry", "warehouse"):
        if slots_used(home) >= slots_total(home, balance):
            break
        bid = w.new_id()
        home.buildings[bid] = Building(bid, btype)
    assert slots_used(home) >= slots_total(home, balance)
    n = plan(w, balance, b)
    assert n is not None
    assert any(o["type"] == "demolish" for o in n.orders)
    del Project


def test_w1_captains_command(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    wdir = str(tmp_path / "w")
    assert main(["--world", wdir, "new-world", "--seed", "5", "--players", "1", "--npcs", "4"]) == 0
    out = capsys.readouterr().out
    pid = out.split("player ")[1].split(":")[0]
    assert main(["--world", wdir, "captains", "--player", pid]) == 0
    text = capsys.readouterr().out
    assert "NPC" in text and "human" in text
    assert "gold" not in text.lower()  # public info only


def test_npc_world_still_runs(balance: Balance) -> None:
    w = generate_world(42, balance, players=0, npcs=12)
    for _ in range(40):
        step(w, balance)
    assert w.tide == 40
