"""NPC Captains at war (M3): valid orders, defence, peace and raids."""

from __future__ import annotations

from test_combat import _at_war, _fleet

from tidewatch.analysis.sim import run_sim
from tidewatch.balance import Balance
from tidewatch.engine.runner import step
from tidewatch.fixed import fp
from tidewatch.model import Building, World
from tidewatch.npc.planner import plan
from tidewatch.rules import diplomacy
from tidewatch.rules import orders as ords
from tidewatch.worldgen import generate_world


def _npc_world(balance: Balance) -> tuple[World, int, int]:
    w = generate_world(9, balance, players=0, npcs=2)
    a, b = sorted(w.players)
    w.players[a].npc["archetype"] = "warlord"  # type: ignore[index]
    w.players[a].npc["traits"]["aggression"] = 1000  # type: ignore[index]
    w.players[b].npc["archetype"] = "builder"  # type: ignore[index]
    return w, a, b


def test_npc_war_orders_are_valid(balance: Balance) -> None:
    w, a, b = _npc_world(balance)
    _at_war(w, a, b)
    home = w.islands[w.players[a].home_island]  # type: ignore[index]
    bid = w.new_id()
    home.buildings[bid] = Building(bid, "barracks")
    home.storage["arms"] = fp(40)
    for _ in range(20):
        for pid in sorted(w.players):
            n = plan(w, balance, pid)
            assert n is not None
            for order in n.orders:
                assert ords.validate(w, balance, pid, order) == [], order
        w.pending_orders.clear()
        step(w, balance)


def test_threatened_npc_defends_and_seeks_peace(balance: Balance) -> None:
    w, a, b = _npc_world(balance)
    _at_war(w, a, b)
    victim = w.players[b]
    home = w.islands[victim.home_island]  # type: ignore[index]
    bid = w.new_id()
    home.buildings[bid] = Building(bid, "barracks")
    home.storage["arms"] = fp(50)
    for _ in range(3):
        step(w, balance)
    assert home.soldiers > 0 or any(t["unit"] == "soldier" for t in home.training)
    merchants = [f for f in w.fleets_of(b) if any(s.cls == "merchantman" for s in f.ships.values())]
    assert merchants and all(f.surrender_cargo for f in merchants)
    for _ in range(40):
        step(w, balance)
        if not diplomacy.at_war(w, a, b):
            break
    assert not diplomacy.at_war(w, a, b) or f"{b}:{a}" in w.peace_offers


def test_warlord_raids_its_enemy(balance: Balance) -> None:
    w, a, b = _npc_world(balance)
    _at_war(w, a, b)
    home = w.islands[w.players[a].home_island]  # type: ignore[index]
    f = _fleet(w, balance, a, home.hex, {"brigantine": 2}, stance="aggressive")
    f.docked_island = home.id
    f.marines = 60
    raided = False
    for _ in range(40):
        stats: dict = {}
        step(w, balance, stats=stats)
        if stats.get("raids"):
            raided = True
            break
    assert raided


def test_npc_world_with_warlords_stays_healthy(balance: Balance) -> None:
    res = run_sim(42, balance, tides=120, npcs=24)
    assert res.rows[-1]["pop"] > res.rows[0]["pop"] * 1.5
    assert sum(r["starving_islands"] for r in res.rows) <= 10
