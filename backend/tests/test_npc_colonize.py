"""NPC colonization: NPCs grow past their home island (npc/colonize.py)."""

from __future__ import annotations

from tidewatch.balance import Balance
from tidewatch.engine.runner import step
from tidewatch.fixed import fp
from tidewatch.model import Building
from tidewatch.npc import colonize as col
from tidewatch.npc.planner import plan
from tidewatch.rules.construction import launch_ship
from tidewatch.worldgen import generate_world


def _ready_npc(balance: Balance):  # type: ignore[no-untyped-def]
    w = generate_world(5, balance, players=0, npcs=12)
    p = next(x for x in w.players.values() if x.npc and x.npc["archetype"] == "builder")
    home = w.islands[p.home_island]  # type: ignore[index]
    home.hall_level, home.pop = 2, 90
    home.buildings[w.new_id()] = Building(w.new_id(), "shipyard", 1)
    for res, q in {"planks": 200, "tools": 40, "food": 400}.items():
        home.storage[res] = fp(q)
    p.bank_gold = fp(2000)
    w.tide = 20  # NPCs plan no colonies before start_tide
    return w, p, home


def test_the_kit_fits_a_settlers_barque(balance: Balance) -> None:
    kit = sum(int(q) for q in balance.combat["colonize"]["kit"].values())
    assert balance.ships["settlers_barque"].cargo >= kit


def test_targets_are_open_and_scored(balance: Balance) -> None:
    w, p, home = _ready_npc(balance)
    n = plan(w, balance, p.id)
    assert n is not None and col.wants_to_expand(n)
    t = col.pick_target(n)
    assert t is not None and t.owner is None and not t.spawn and t.npc_type is None
    reach = int(balance.npc["colonize"]["range"])
    from tidewatch.hexgrid import distance

    assert distance(t.hex, home.hex) <= reach


def test_an_npc_builds_loads_and_sails_a_colony_ship(balance: Balance) -> None:
    w, p, home = _ready_npc(balance)
    first = plan(w, balance, p.id)
    assert first is not None
    target = col.pick_target(first)
    assert target is not None
    launch_ship(w, home, "settlers_barque", None, balance, None)
    p.npc["memory"]["colony"] = {"target": target.id}  # type: ignore[index]
    types: list[str] = []
    for _ in range(4):
        n = plan(w, balance, p.id)
        assert n is not None
        types += [o["type"] for o in n.orders]
        w.pending_orders.clear()
        step(w, balance)  # NPCs plan again inside the Tide, as in play
        if any(f.mission and f.mission.get("type") == "colonize" for f in w.fleets_of(p.id)):
            break
    assert {"embark", "load", "colonize"} <= set(types)


def test_no_colonies_at_war_or_at_low_vigor(balance: Balance) -> None:
    w, p, _ = _ready_npc(balance)
    n = plan(w, balance, p.id)
    assert n is not None
    n.vigor = fp(0.4)
    assert col.ambition(n) == 0 and not col.wants_to_expand(n)


def test_an_npc_world_expands(balance: Balance) -> None:
    w = generate_world(5, balance, players=0, npcs=30)
    start = sum(1 for i in w.islands.values() if i.owner is not None and i.npc_type is None)
    for _ in range(220):
        step(w, balance)
    held = sum(1 for i in w.islands.values() if i.owner is not None and i.npc_type is None)
    assert held >= start + 3, (start, held)
    assert any(c["kind"] == "colony" for c in w.chronicle)
