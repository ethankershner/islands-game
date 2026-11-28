"""NPC Captains: seating, Vigor, rules-only planning, and an NPC-only economy."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from tidewatch.analysis.sim import run_sim, write_report
from tidewatch.balance import Balance
from tidewatch.engine.runner import step
from tidewatch.fixed import Q
from tidewatch.npc.planner import plan
from tidewatch.npc.seating import vigor
from tidewatch.rules import orders as ords
from tidewatch.worldgen import generate_world


def test_npcs_are_seated_with_profiles(balance: Balance) -> None:
    w = generate_world(5, balance, players=2, npcs=12)
    npcs = [p for p in w.players.values() if p.kind == "npc"]
    assert len(npcs) == 12 == w.seats
    assert len({p.name for p in npcs}) == 12
    for p in npcs:
        assert p.npc is not None
        assert p.npc["archetype"] in balance.npc["archetype_weights"]
        assert set(p.npc["traits"]) == set(balance.npc["traits"])
        assert all(0 <= v <= Q for v in p.npc["traits"].values())
        home = w.islands[p.home_island]  # type: ignore[index]
        assert home.owner == p.id and home.is_home
    # Humans still have open spawn islands left.
    assert sum(1 for i in w.islands.values() if i.spawn) >= 10


def test_vigor_falls_as_humans_join(balance: Balance) -> None:
    w = generate_world(5, balance, players=0, npcs=20)
    assert vigor(w, balance) == Q
    w2 = generate_world(5, balance, players=10, npcs=20)
    assert vigor(w2, balance) == Q // 2
    w3 = generate_world(5, balance, players=30, npcs=20)
    assert vigor(w3, balance) == 150  # floor


def test_npc_orders_are_valid_player_orders(balance: Balance) -> None:
    w = generate_world(8, balance, players=0, npcs=10)
    for _ in range(15):
        for pid, p in sorted(w.players.items()):
            n = plan(w, balance, pid)
            assert n is not None
            for order in n.orders:
                # Exactly the validation a human's order would get.
                assert order["type"] in ords.ORDER_TYPES
                assert ords.validate(w, balance, pid, order) == [], (p.name, order)
        w.pending_orders.clear()
        step(w, balance)


def test_npc_only_world_develops_and_trades(balance: Balance) -> None:
    res = run_sim(21, balance, tides=80, npcs=16)
    w = res.world
    assert w is not None
    first, last = res.rows[0], res.rows[-1]
    assert last["pop"] > first["pop"] * 1.4
    assert last["buildings"] > first["buildings"] * 1.4
    assert sum(r["fills_company"] + r["fills_p2p"] for r in res.rows) > 50
    assert sum(r["starving_islands"] for r in res.rows) <= 10
    stages = Counter(
        p.npc["memory"].get("trip", {}).get("stage") for p in w.players.values() if p.npc
    )
    assert sum(stages.values()) == 16


def test_npc_runs_are_deterministic(balance: Balance) -> None:
    a = generate_world(3, balance, players=0, npcs=8)
    b = generate_world(3, balance, players=0, npcs=8)
    for _ in range(30):
        step(a, balance)
        step(b, balance)
    assert a.to_json() == b.to_json()


def test_sim_report_is_written(balance: Balance, tmp_path: Path) -> None:
    res = run_sim(2, balance, tides=12, npcs=6)
    report = write_report(res, balance, tmp_path, 2, 6, 0)
    text = report.read_text(encoding="utf-8")
    assert "Simulation report" in text and "Gold flows" in text
    assert (tmp_path / "metrics.csv").read_text(encoding="utf-8").count("\n") == 13
