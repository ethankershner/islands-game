"""Fog of war and intel (M5; docs/09): detection, ledgers, sharing, forging, reputation."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from test_combat import _at_war, _fleet, _sea, _world

from tidewatch.balance import Balance
from tidewatch.cli import main
from tidewatch.engine.runner import step
from tidewatch.fixed import Q, fp
from tidewatch.hexgrid import disk, distance
from tidewatch.model import World
from tidewatch.npc import estimates
from tidewatch.npc.planner import plan
from tidewatch.rules import diplomacy, intel
from tidewatch.rules import orders as ords
from tidewatch.rules.movement import is_open_sea
from tidewatch.worldgen import generate_world


def _clear_fleets(w: World) -> None:
    w.fleets.clear()


def test_chance_is_clamped_and_falls_with_distance(balance: Balance) -> None:
    near = intel.chance(fp(4), fp(10), 1, balance)
    far = intel.chance(fp(4), fp(10), 6, balance)
    assert far < near <= fp(0.98)
    assert intel.chance(fp(1), fp(1), 50, balance) == fp(0.05)


def test_same_hex_is_full_and_out_of_range_is_unseen(balance: Balance) -> None:
    w, a, b = _world(balance)
    _clear_fleets(w)
    spot = _sea(w, (8, -8))
    watcher = _fleet(w, balance, a, spot, {"sloop": 1})
    close = _fleet(w, balance, b, spot, {"brigantine": 2})
    far_hex = next(h for h in disk(12, spot) if distance(h, spot) == 12 and is_open_sea(w, h))
    far = _fleet(w, balance, b, far_hex, {"brigantine": 2})
    new = intel.detect(w, balance, 1)
    mine = {r["fleet"]: r for r in new.get(a, [])}
    assert mine[close.id]["fidelity"] == "full"
    assert mine[close.id]["owner"] == b and len(mine[close.id]["ships"]) == 2
    assert mine[close.id]["flagship"] == "brigantine"  # the chart draws a fleet as its biggest
    assert mine[close.id]["cargo"] == {}  # alongside you can read the hold (empty here)
    assert far.id not in mine
    assert watcher.id in {r["fleet"] for r in new.get(b, [])}  # b's fleet sees a's too


def test_detection_is_deterministic(balance: Balance) -> None:
    def run() -> str:
        w, a, b = _world(balance)
        _clear_fleets(w)
        spot = _sea(w, (8, -8))
        _fleet(w, balance, a, spot, {"sloop": 1})
        for h in [h for h in disk(4, spot) if is_open_sea(w, h)][:12]:
            _fleet(w, balance, b, h, {"merchantman": 1})
        intel.detect(w, balance, 3)
        return json.dumps(w.intel, sort_keys=True)

    assert run() == run()


def test_allies_do_not_detect_each_other_but_share_vision(balance: Balance) -> None:
    w = generate_world(11, balance, players=3, npcs=0)
    a, b, c = sorted(w.players)
    _clear_fleets(w)
    w.treaties[w.new_id()] = {
        "parties": sorted([a, b]),
        "clauses": {"alliance": True},
        "state": "active",
        "since": 0,
        "until": None,
    }
    assert diplomacy.allied(w, a, b, 1)
    spot = _sea(w, (8, -8))
    _fleet(w, balance, a, spot, {"sloop": 1})
    _fleet(w, balance, b, spot, {"sloop": 1})
    enemy = _fleet(w, balance, c, spot, {"brigantine": 1})
    w.tide = 1
    new = intel.detect(w, balance, 1)
    assert all(r["fleet"] == enemy.id for r in new.get(a, []))
    seen_by_a = intel.known_reports(w, a, 1)
    assert {r["provenance"] for r in seen_by_a} >= {"own", "allied"}


def test_client_view_hides_server_fields(balance: Balance) -> None:
    w, a, b = _world(balance)
    rep = intel.forge(w, a, {"q": 1, "r": 1, "fidelity": "sighting", "count": 7})
    shared = intel.share(w, a, int(rep["id"]), b)
    assert "forged" in intel.client_view(rep)  # the forger knows
    view = intel.client_view(shared)
    assert "forged" not in view and "fleet" not in view
    assert view["provenance"] == "received" and view["source"] == a


def test_forged_report_is_caught_when_the_spot_is_watched(balance: Balance) -> None:
    w, a, b = _world(balance)
    _clear_fleets(w)
    home = w.islands[w.players[b].home_island]  # type: ignore[index]
    spot = next(h for h in disk(1, home.hex) if distance(h, home.hex) == 1 and is_open_sea(w, h))
    w.tide = 4
    rep = intel.forge(w, a, {"q": spot[0], "r": spot[1], "count": 9, "party_id": a})
    intel.share(w, a, int(rep["id"]), b)
    new = intel.detect(w, balance, 5)
    intel.check_received(w, balance, 5, new)
    got = next(r for r in w.intel[b] if r["provenance"] == "received")
    assert got["checked"] == "inconsistent"
    assert w.players[a].intel_checked == 1 and w.players[a].intel_consistent == 0
    assert intel.reputation(w, a).startswith("0% consistent")


def test_genuine_shared_report_is_consistent(balance: Balance) -> None:
    w, a, b = _world(balance)
    _clear_fleets(w)
    spot = _sea(w, (8, -8))
    _fleet(w, balance, a, spot, {"sloop": 1})
    _fleet(w, balance, b, spot, {"sloop": 1})
    w.tide = 1
    intel.detect(w, balance, 1)
    mine = next(r for r in w.intel[a] if r["provenance"] == "own")
    intel.share(w, a, int(mine["id"]), b)
    # Same spot, same Tide: b's own report of that fleet backs it up.
    w.intel[b].append(dict(mine, id=w.new_id(), source=b))
    intel.check_received(w, balance, 2, {})
    got = next(r for r in w.intel[b] if r["provenance"] == "received")
    assert got["checked"] == "consistent"
    assert intel.reputation(w, a) == "100% consistent (1 checked)"


def test_patrols_ignore_undetected_fleets(balance: Balance) -> None:
    w, a, b = _world(balance)
    _clear_fleets(w)
    _at_war(w, a, b)
    spot = _sea(w, (8, -8))
    patrol = _fleet(w, balance, a, spot, {"brigantine": 1})
    patrol.mission = {"type": "patrol", "q": spot[0], "r": spot[1], "radius": 6}
    hx = next(h for h in disk(6, spot) if distance(h, spot) == 6 and is_open_sea(w, h))
    quarry = _fleet(w, balance, b, hx, {"merchantman": 1}, stance="run_silent")
    assert quarry.id not in intel.detected_fleets(w, a, 0)
    step(w, balance)
    # Unseen at the start of the Tide, so nobody steered towards it.
    assert not patrol.path or patrol.path[-1] != hx


def test_npc_estimates_use_reports_and_a_prior(balance: Balance) -> None:
    w = generate_world(9, balance, players=0, npcs=2)
    a, b = sorted(w.players)
    n = plan(w, balance, a)
    assert n is not None
    pb = diplomacy.party_of(w, b)
    blind = estimates.party_power(n, pb)
    assert blind >= fp(balance.npc["estimates"]["unseen_member"])
    w.tide = 3
    w.intel[a] = [
        {
            "id": w.new_id(),
            "tide": 3,
            "q": 0,
            "r": 0,
            "fidelity": "full",
            "size": "medium",
            "provenance": "own",
            "source": a,
            "fleet": 999,
            "party_id": pb,
            "ships": [{"class": "frigate", "hull_pct": 100}] * 4,
        }
    ]
    estimates.remember(n)
    assert estimates.party_power(n, pb) > blind + 4 * fp(balance.ships["frigate"].guns) // 2
    assert estimates.known_power_q(n, pb) == estimates.party_power(n, pb) // Q


def test_dishonest_schemer_bluffs_its_enemy(balance: Balance) -> None:
    w = generate_world(9, balance, players=0, npcs=2)
    a, b = sorted(w.players)
    w.players[a].npc["archetype"] = "schemer"  # type: ignore[index]
    w.players[a].npc["traits"]["honesty"] = 100  # type: ignore[index]
    for p in w.players.values():
        p.protected_until = 0
    _at_war(w, a, b)
    for _ in range(30):
        n = plan(w, balance, a)
        assert n is not None
        for order in n.orders:
            assert ords.validate(w, balance, a, order) == [], order
        if any(r["provenance"] == "received" and r.get("forged") for r in w.intel.get(b, [])):
            break
        w.pending_orders.clear()
        step(w, balance)
    else:
        pytest.fail("the schemer never bluffed")
    got = next(r for r in w.intel[b] if r["provenance"] == "received")
    assert got["party_id"] == diplomacy.party_of(w, a) and got["count"] >= 4
    assert "forged" not in intel.client_view(got)


def test_intel_cli(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    wd = str(tmp_path / "w")
    assert main(["--world", wd, "new-world", "--seed", "5", "--players", "2", "--npcs", "4"]) == 0
    out = capsys.readouterr().out
    pids = [int(x.split(":")[0]) for x in out.split("player ")[1:]]
    a, b = pids[0], pids[1]
    assert main(["--world", wd, "forge", str(a), "--q", "1", "--r", "2", "--count", "6"]) == 0
    rid = int(capsys.readouterr().out.split("#")[1].split(" ")[0])
    assert main(["--world", wd, "share", str(a), str(rid), str(b)]) == 0
    capsys.readouterr()
    assert main(["--world", wd, "intel", str(b), "--json"]) == 0
    reps = json.loads(capsys.readouterr().out)
    assert len(reps) == 1 and reps[0]["provenance"] == "received" and "forged" not in reps[0]
    assert main(["--world", wd, "intel", str(a)]) == 0
    assert "forged" in capsys.readouterr().out
    assert main(["--world", wd, "view", str(b)]) == 0
    assert "sightings" in json.loads(capsys.readouterr().out)


def test_a_fleet_is_known_by_its_biggest_ship(balance: Balance) -> None:
    assert intel.flagship(["sloop", "frigate", "merchantman"], balance) == "frigate"
    assert intel.flagship(["galleon", "ship_of_the_line"], balance) == "ship_of_the_line"
    assert intel.flagship([], balance) is None


def test_the_observer_reads_every_hold_and_voyage(balance: Balance) -> None:
    from tidewatch.rules import observer

    w = generate_world(5, balance, players=0, npcs=30)
    for _ in range(25):
        step(w, balance)
    rows = observer.fleets(w, balance)
    laden = [r for r in rows if r["cargo"]]
    assert laden and all(0 < r["cargo_units"] <= r["capacity"] for r in laden)
    trips = [r["voyage"] for r in rows if r["voyage"] and r["voyage"]["kind"] == "trade"]
    assert any(v["text"].startswith("bound for") for v in trips)
    assert all("  " not in v["text"] and " and buy" not in v["text"][:12] for v in trips)
