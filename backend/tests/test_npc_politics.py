"""NPC factions and politics (M4): formation, recruitment, treaties by vote, deference."""

from __future__ import annotations

from test_combat import _submit

from tidewatch.balance import Balance
from tidewatch.engine.runner import step
from tidewatch.fixed import fp
from tidewatch.rules import diplomacy
from tidewatch.rules.events import EventLog
from tidewatch.worldgen import generate_world


def _world(balance: Balance):
    w = generate_world(2027, balance, players=1, npcs=40)
    human = next(p.id for p in w.players.values() if p.kind == "test")
    return w, human


def test_npc_factions_form_at_world_creation(balance: Balance) -> None:
    w, _ = _world(balance)
    facs = [f for f in w.factions.values() if f.state == "active"]
    assert len(facs) >= 4
    assert {f.type for f in facs} == {"kingdom", "commonwealth"}
    for f in facs:
        if f.type == "kingdom":
            assert f.leader in f.members
        else:
            assert len(f.members) >= 3
        assert all(w.players[m].faction == f.id for m in f.members)
    independents = [p for p in w.players.values() if p.kind == "npc" and p.faction is None]
    assert independents  # some NPCs stay independent


def test_humans_get_recruited_and_treaties_are_answered(balance: Balance) -> None:
    w, human = _world(balance)
    for _ in range(10):
        step(w, balance)
    assert any(human in f.invites for f in w.factions.values())
    assert any(m["to"] == human for m in w.messages)
    kingdom = next(f for f in w.factions.values() if f.type == "kingdom")
    commonwealth = next(f for f in w.factions.values() if f.type == "commonwealth")
    _submit(w, balance, human, {"type": "propose_treaty", "to": kingdom.id, "clauses": {"nap": 20}})
    _submit(
        w,
        balance,
        human,
        {"type": "propose_treaty", "to": commonwealth.id, "clauses": {"alliance": True}},
    )
    for _ in range(5):
        step(w, balance)
    assert diplomacy.has_nap(w, human, kingdom.id, w.tide)
    assert diplomacy.allied(w, human, commonwealth.id, w.tide)


def test_joining_ends_personal_treaties_and_npc_monarch_defers_to_qualified_human(
    balance: Balance,
) -> None:
    w, human = _world(balance)
    kingdom = next(f for f in w.factions.values() if f.type == "kingdom")
    other = next(f for f in w.factions.values() if f.id != kingdom.id)
    tid = diplomacy.propose_treaty(w, human, other.id, {"nap": 20}, 0, EventLog())
    w.treaties[tid]["state"] = "active"
    kingdom.invites[human] = 0
    _submit(w, balance, human, {"type": "join", "faction": kingdom.id})
    step(w, balance)
    assert w.players[human].faction == kingdom.id
    assert w.treaties[tid]["state"] == "expired"
    assert kingdom.leader != human
    w.players[human].fp = fp(60)
    step(w, balance)
    assert kingdom.leader == human


def test_npc_world_with_factions_stays_healthy(balance: Balance) -> None:
    from tidewatch.analysis.sim import run_sim

    res = run_sim(42, balance, tides=100, npcs=40)
    assert res.rows[-1]["pop"] > res.rows[0]["pop"] * 1.5
    # Wars start in the first month now, and a raided island can go hungry for a while
    # (seed 42: one island, Tides 61-81). What must not happen is famine spreading.
    assert max(r["starving_islands"] for r in res.rows) <= 2
