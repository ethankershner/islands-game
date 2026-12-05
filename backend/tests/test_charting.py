"""Charted waters: the client chart shows only what a captain has explored."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from tidewatch.balance import load_balance
from tidewatch.engine import store
from tidewatch.engine.tide import run_tide
from tidewatch.hexgrid import distance
from tidewatch.rules import charting
from tidewatch.server.app import create_app
from tidewatch.worldgen import generate_world


def _world():
    b = load_balance()
    w = generate_world(5, b, players=2, npcs=6)
    a = min(p.id for p in w.players.values() if p.kind != "npc")
    return w, b, a


def test_home_waters_and_free_ports_are_charted_from_the_start() -> None:
    w, b, a = _world()
    home = w.islands[w.players[a].home_island]
    known = charting.charted(w, b, a)
    assert home.hex in known
    assert all(h in known for h in known if distance(h, home.hex) <= 5)
    ports = [i for i in w.islands.values() if i.npc_type == "free_port"]
    assert ports and all(p.hex in known for p in ports)
    # ...but not the whole world.
    assert len(known) < sum(1 for _ in range(3 * w.radius * (w.radius + 1) + 1))


def test_sailing_charts_new_waters_and_they_are_remembered() -> None:
    w, b, a = _world()
    before = charting.charted(w, b, a)
    fleet = next(f for f in w.fleets.values() if f.owner == a)
    far = max((h for h in before), key=lambda h: distance(h, fleet.hex))
    # Teleport the fleet past the charted edge, as if it had sailed there.
    fleet.q, fleet.r = far[0] + (1 if far[0] >= 0 else -1), far[1]
    fleet.docked_island = None
    charting.update(w, b)
    after = {tuple(h) for h in w.players[a].explored}
    assert after > before
    fleet.q, fleet.r = w.islands[w.players[a].home_island].hex
    charting.update(w, b)
    assert {tuple(h) for h in w.players[a].explored} >= after  # remembered


def test_npcs_keep_no_chart_and_a_tide_runs() -> None:
    w, b, _ = _world()
    run_tide(w, b)
    assert all(not p.explored for p in w.players.values() if p.kind == "npc")
    assert all(p.explored for p in w.players.values() if p.kind != "npc")


def test_map_endpoint_filters_by_player(tmp_path: Path) -> None:
    w, _, a = _world()
    store.save_world(tmp_path, w)
    cl = TestClient(create_app(tmp_path))
    full = cl.get("/api/map").json()
    mine = cl.get(f"/api/map?player={a}").json()
    assert full["charted"] is None and mine["charted"]
    assert 0 < len(mine["islands"]) < len(full["islands"])
    charted = {tuple(h) for h in mine["charted"]}
    assert all(tuple(i["hex"]) in charted for i in mine["islands"])
    npc = next(p.id for p in w.players.values() if p.kind == "npc")
    assert cl.get(f"/api/map?player={npc}").status_code == 404
