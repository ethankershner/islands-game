"""Blockades: starvation, the fort duel, siege progress, surrender (docs/07 7.8)."""

from __future__ import annotations

from test_combat import _at_war, _fleet, _world
from test_raids import _add, _home

from tidewatch.balance import Balance
from tidewatch.engine.tide import run_tide
from tidewatch.fixed import Q, fp
from tidewatch.model import World
from tidewatch.rules import blockade
from tidewatch.rules.production import run_production


def _setup(balance: Balance, ships: dict[str, int], **kw: object) -> tuple[World, int, int]:
    w, a, b = _world(balance)
    _at_war(w, a, b)
    target = _home(w, b)
    f = _fleet(w, balance, a, target.hex, ships, stance=str(kw.get("stance", "aggressive")))
    f.mission = {"type": "blockade", "island": target.id}
    f.marines = int(kw.get("marines", 0))  # type: ignore[call-overload]
    return w, a, b


def test_blockade_is_recorded_tide_by_tide(balance: Balance) -> None:
    w, a, b = _setup(balance, {"frigate": 2})
    target = _home(w, b)
    for _ in range(3):
        run_tide(w, balance)
    bl = blockade.active_for(w, target.id)
    assert bl is not None and bl["attacker"] == a and bl["defender"] == b
    assert len(bl["history"]) == 3
    snap = bl["history"][-1]
    assert "a" in {s["side"] for s in snap["ships"]}  # (and the home ships docked there)
    assert all(s["max"] == balance.ships["frigate"].hull for s in snap["ships"] if s["side"] == "a")
    assert 0 < snap["progress"] == bl["progress"]
    assert bl["leading"] == "attacker"
    # Ended blockades stay on the record with an outcome.
    for f in w.fleets_of(a):
        f.mission = None
    run_tide(w, balance)
    assert bl["end"] is not None and bl["outcome"] == "lifted"
    assert "blockade_tides" not in target.flags


def test_blockade_cuts_food_gradually_and_stops_fishing(balance: Balance) -> None:
    w, _, b = _world(balance)
    isl = _home(w, b)
    starve = int(balance.combat["blockade"]["starve_after"])
    assert blockade.food_modifier(isl, balance) == Q
    isl.flags["blockade_tides"] = starve - 1
    assert blockade.food_modifier(isl, balance) == Q
    assert not blockade.fishing_stopped(isl, balance)
    isl.flags["blockade_tides"] = starve
    first = blockade.food_modifier(isl, balance)
    assert first == Q - fp(balance.combat["blockade"]["food_cut_per_tide"])
    assert blockade.fishing_stopped(isl, balance)
    isl.flags["blockade_tides"] = starve + 50
    assert blockade.food_modifier(isl, balance) == Q - fp(
        balance.combat["blockade"]["food_cut_max"]
    )
    # And production as a whole falls while blockaded.
    isl.flags.pop("blockade_tides")
    isl.storage = {}
    free = run_production(isl, balance).gathered.get("food", 0)
    isl.flags["blockade_tides"] = starve + 3
    isl.storage = {}
    cut = run_production(isl, balance).gathered.get("food", 0)
    assert cut < free


def test_the_fort_duels_the_blockade_and_mortars_batter_it(balance: Balance) -> None:
    w, a, b = _setup(balance, {"brigantine": 2, "bomb_ketch": 1})
    target = _home(w, b)
    _add(target, w, "fort", 2)
    run_tide(w, balance)
    bl = blockade.active_for(w, target.id)
    assert bl is not None
    snap = bl["history"][-1]
    assert snap["fort"] is not None and snap["fort"] < 100
    hurt = [s for s in snap["ships"] if s["side"] == "a" and s["hull"] < s["max"]]
    assert hurt, "the fort should have hit the blockaders"
    assert any("fort" in e.lower() for e in snap["events"])


def test_a_battered_blockade_breaks_off(balance: Balance) -> None:
    w, a, b = _setup(balance, {"sloop": 1}, stance="evasive")
    target = _home(w, b)
    _add(target, w, "fort", 3)
    for _ in range(6):
        run_tide(w, balance)
        if blockade.active_for(w, target.id) is None:
            break
    ended = [x for x in w.blockades.values() if x["island"] == target.id]
    assert ended and ended[0]["outcome"] == "broken"


def test_starved_island_surrenders_to_marines(balance: Balance) -> None:
    w, a, b = _setup(balance, {"ship_of_the_line": 2}, marines=120)
    target = _home(w, b)
    target.storage["food"] = 0
    taken = False
    for _ in range(60):
        target.storage["food"] = 0
        run_tide(w, balance)
        if target.owner == a:
            taken = True
            break
    assert taken
    bl = next(x for x in w.blockades.values() if x["island"] == target.id)
    assert bl["outcome"] == "taken" and bl["winner"] == a
    assert bl["history"][-1]["progress"] == 100


def test_no_marines_means_tribute_not_surrender(balance: Balance) -> None:
    w, a, b = _setup(balance, {"frigate": 2})
    target = _home(w, b)
    bl_cfg = balance.combat["blockade"]
    gold_before = w.players[a].bank_gold
    for _ in range(80):
        target.storage["food"] = 0
        run_tide(w, balance)
        bl = blockade.active_for(w, target.id)
        if bl is not None and bl.get("tribute") is not None:
            break
    assert target.owner == b
    bl = blockade.active_for(w, target.id)
    assert bl is not None and bl["progress"] == int(bl_cfg["surrender_at"])
    assert w.players[a].bank_gold >= gold_before
