"""The HTTP API serves only what a player may see (M5; docs/13 13.5)."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from tidewatch.balance import load_balance
from tidewatch.engine import store
from tidewatch.rules import intel
from tidewatch.server.app import create_app
from tidewatch.worldgen import generate_world


def _client(tmp_path: Path) -> tuple[TestClient, int, int]:
    b = load_balance()
    w = generate_world(5, b, players=2, npcs=6)
    a, c = sorted(p.id for p in w.players.values() if p.kind != "npc")
    rep = intel.forge(w, a, {"q": 1, "r": 1, "count": 6})
    intel.share(w, a, int(rep["id"]), c)
    store.save_world(tmp_path, w)
    return TestClient(create_app(tmp_path, dev=True)), a, c


def test_world_map_and_view(tmp_path: Path) -> None:
    cl, a, _ = _client(tmp_path)
    info = cl.get("/api/world").json()
    assert {p["id"] for p in info["players"]} >= {a} and info["dev"] is True
    r = cl.get("/api/rules").json()
    assert "sawmill" in r["buildings"] and "sloop" in r["ships"]
    m = cl.get("/api/map").json()
    assert m["radius"] > 0 and any(i["free_port"] for i in m["islands"])
    v = cl.get(f"/api/players/{a}/view").json()
    assert v["player"]["id"] == a and "sightings" in v and "known_islands" not in v
    assert all(f["id"] for f in v["fleets"])


def test_npcs_are_not_playable(tmp_path: Path) -> None:
    cl, _, _ = _client(tmp_path)
    npc = next(c["id"] for c in cl.get("/api/captains").json() if c["npc"])
    assert cl.get(f"/api/players/{npc}/view").status_code == 404


def test_forged_flag_never_leaves_the_server(tmp_path: Path) -> None:
    cl, _, c = _client(tmp_path)
    reps = cl.get(f"/api/players/{c}/intel").json()
    assert len(reps) == 1 and reps[0]["provenance"] == "received"
    assert "forged" not in reps[0] and "fleet" not in reps[0]


def test_orders_preview_submit_cancel_and_advance(tmp_path: Path) -> None:
    cl, a, _ = _client(tmp_path)
    v = cl.get(f"/api/players/{a}/view").json()
    home = v["islands"][0]["id"]
    bad = cl.post(f"/api/players/{a}/orders/preview", json={"order": {"type": "nope"}}).json()
    assert not bad["ok"] and bad["errors"]
    order = {"type": "deposit", "island": home, "amount": 10}
    ok = cl.post(f"/api/players/{a}/orders", json={"order": order}).json()
    assert ok["ok"] and len(ok["pending"]) == 1
    assert len(cl.delete(f"/api/players/{a}/orders/0").json()["pending"]) == 0
    cl.post(f"/api/players/{a}/orders", json={"order": order})
    assert cl.post("/api/dev/advance").json()["tide"] == 1
    d = cl.get(f"/api/players/{a}/dispatch").json()
    assert d["tide"] == 1 and "Dispatch" in d["text"]


def test_messages_and_market(tmp_path: Path) -> None:
    cl, a, c = _client(tmp_path)
    cl.post(f"/api/players/{a}/messages", json={"to": c, "text": "ahoy"})
    got = cl.get(f"/api/players/{c}/messages").json()
    assert got[-1]["text"] == "ahoy" and got[-1]["from_name"]
    port = cl.get(f"/api/players/{a}/ports").json()[0]["id"]
    mk = cl.get(f"/api/ports/{port}/market").json()
    assert mk["free_port"] and any(g["company_sells"] for g in mk["goods"])


def test_load_then_sail_in_one_tide_loads_before_leaving(tmp_path: Path) -> None:
    """Playtest run-004 F10: cargo ordered for a fleet that sails goes aboard first."""
    cl, a, _ = _client(tmp_path)
    v = cl.get(f"/api/players/{a}/view").json()
    merchant = next(f for f in v["fleets"] if f["ships"][0]["class"] == "merchantman")
    port = cl.get(f"/api/players/{a}/ports").json()[0]["id"]
    load = {"type": "load", "fleet": merchant["id"], "goods": {"timber": 50}}
    sail = {"type": "move", "fleet": merchant["id"], "to": [{"island": port}]}
    assert cl.post(f"/api/players/{a}/orders", json={"order": load}).json()["ok"]
    assert cl.post(f"/api/players/{a}/orders", json={"order": sail}).json()["ok"]
    cl.post("/api/dev/advance")
    after = cl.get(f"/api/players/{a}/view").json()
    m = next(f for f in after["fleets"] if f["id"] == merchant["id"])
    assert float(m["cargo"].get("timber", 0)) == 50


def test_invites_are_offered_once_and_shown(tmp_path: Path) -> None:
    from tidewatch.rules.events import EventLog
    from tidewatch.rules.factions import invite

    b = load_balance()
    w = generate_world(5, b, players=1, npcs=8)
    pid = next(p.id for p in w.players.values() if p.kind != "npc")
    fac = next(iter(w.factions.values()))
    log = EventLog()
    invite(w, fac, pid, 1, log)
    invite(w, fac, pid, 2, log)
    assert len(log.for_player(pid)) == 1
    store.save_world(tmp_path, w)
    v = TestClient(create_app(tmp_path)).get(f"/api/players/{pid}/view").json()
    assert v["invites"][0]["faction"] == fac.id


def test_build_projects_are_structured_for_the_island_scene(tmp_path: Path) -> None:
    cl, a, _ = _client(tmp_path)
    home = cl.get(f"/api/players/{a}/view").json()["islands"][0]
    assert home["projects"] == []
    cl.post(
        f"/api/players/{a}/orders",
        json={"order": {"type": "build", "island": home["id"], "building": "sawmill"}},
    )
    cl.post("/api/dev/advance")
    after = cl.get(f"/api/players/{a}/view").json()["islands"][0]
    built = {b["type"] for b in after["buildings"]}
    queued = [p for p in after["projects"] if p["target"] == "sawmill"]
    assert "sawmill" in built or (
        queued and queued[0]["kind"] == "build" and queued[0]["building_id"]
    )


def test_political_map_lists_powers_with_relations(tmp_path: Path) -> None:
    cl, a, _ = _client(tmp_path)
    m = cl.get(f"/api/map?player={a}").json()
    mine = [p for p in m["parties"] if p["relation"] == "you"]
    assert len(mine) == 1 and a in mine[0]["captains"]
    home = next(i for i in m["islands"] if i["owner"] == a)
    assert home["party"] == mine[0]["id"] and "hall_level" in home
    assert all(i["party"] is None for i in m["islands"] if i["free_port"])


def test_profiles_are_public_and_bios_are_editable(tmp_path: Path) -> None:
    cl, a, c = _client(tmp_path)
    r = cl.put(f"/api/players/{a}/bio", json={"text": "  Salt and sails.\x07 " + "x" * 600})
    assert r.status_code == 200 and r.json()["bio"].startswith("Salt and sails.")
    assert len(r.json()["bio"]) == 400 and "\x07" not in r.json()["bio"]
    p = cl.get(f"/api/captains/{a}?player={c}").json()
    assert p["bio"].startswith("Salt") and p["you"] is False and p["relation"] == "neutral"
    assert p["holdings"]["islands"] >= 1 and {x["id"] for x in p["achievements"]} >= {"settler"}
    # Nothing private: no fleets, gold or stores.
    assert not {"fleets", "bank_gold", "storage", "treasury"} & set(p)
    assert cl.get(f"/api/captains/{a}?player={a}").json()["you"] is True
    assert cl.get("/api/captains/999999").status_code == 404


def test_sight_and_price_survey(tmp_path: Path) -> None:
    cl, a, _ = _client(tmp_path)
    s = cl.get(f"/api/players/{a}/sight").json()
    kinds = {x["kind"] for x in s["lookouts"]}
    assert "fleet" in kinds and any(k.startswith(("island", "watchtower")) for k in kinds)
    assert all(x["range"] >= 1 for x in s["lookouts"])
    p = cl.get(f"/api/players/{a}/prices?resource=food").json()
    assert p["ports"] and all("company_buys" in r for r in p["ports"] if r["kind"] == "free_port")
    assert cl.get(f"/api/players/{a}/prices?resource=unobtainium").status_code == 404


def test_watched_simulation_and_observer_view(tmp_path: Path) -> None:
    b = load_balance()
    w = generate_world(9, b, players=0, npcs=8)
    store.save_world(tmp_path, w)
    cl = TestClient(create_app(tmp_path, dev=True))
    r = cl.post("/api/dev/advance?tides=3&archive=false&bots=true").json()
    assert r["tide"] == 3
    assert not (tmp_path / "snapshots").exists() or not any((tmp_path / "snapshots").iterdir())
    s = cl.get("/api/observer/summary").json()
    assert s["tide"] == 3 and s["powers"] and s["totals"]["islands_held"] >= 8
    assert set(s["prices"]) == set(b.resources)
    f = cl.get("/api/observer/fleets").json()
    assert f and all({"party", "hex", "ships"} <= set(x) for x in f)
    assert all(x["flagship"] in b.ships and len(x["classes"]) == x["ships"] for x in f)
    assert cl.get("/api/observer/prices?resource=food").json()["ports"]
    pol = cl.get("/api/politics").json()
    assert {"record", "open", "factions"} <= set(pol) and pol["tide"] == 3
    assert all(m["thinking"] is not None for f in pol["factions"] for m in f["members"])
    # Not offered outside dev mode: it shows everything.
    shut = TestClient(create_app(tmp_path, dev=False))
    assert shut.get("/api/observer/summary").status_code == 404
    assert shut.get("/api/politics").status_code == 400


def test_blockades_are_shown_to_their_parties_and_watchers(tmp_path: Path) -> None:
    from tidewatch.engine.tide import run_tide
    from tidewatch.model import Fleet, Ship
    from tidewatch.rules import diplomacy

    b = load_balance()
    w = generate_world(5, b, players=3, npcs=0)
    a, c, d = sorted(w.players)
    for p in w.players.values():
        p.protected_until = 0
    w.wars[diplomacy.war_key(a, c)] = {"since": 0, "declared_by": a}
    target = w.islands[w.players[c].home_island]  # type: ignore[index]
    f = Fleet(
        id=w.new_id(),
        owner=a,
        name="Siege",
        q=target.q,
        r=target.r,
        home_island=w.players[a].home_island or 0,
        stance="aggressive",
    )
    for _ in range(2):
        sid = w.new_id()
        f.ships[sid] = Ship(sid, "frigate", f"Frigate {sid}", 160, 40)
    f.mission = {"type": "blockade", "island": target.id}
    w.fleets[f.id] = f
    for _ in range(3):
        run_tide(w, b)
    store.save_world(tmp_path, w)
    cl = TestClient(create_app(tmp_path, dev=True))
    rows = cl.get(f"/api/blockades?player={a}").json()
    assert len(rows) == 1 and rows[0]["attacker"] == a and rows[0]["end"] is None
    bid = rows[0]["id"]
    det = cl.get(f"/api/blockades/{bid}?player={c}").json()
    assert len(det["history"]) == 3 and det["surrender_at"] == 100
    assert {s["side"] for s in det["history"][-1]["ships"]} >= {"a"}
    m = cl.get(f"/api/map?player={c}").json()
    assert any(i["blockade"] == bid for i in m["islands"])
    # A captain far away, not part of it, has no news of it.
    far = cl.get(f"/api/blockades?player={d}").json()
    if not far:
        assert cl.get(f"/api/blockades/{bid}?player={d}").status_code == 403
    # Ship classes carry their roles for the shipwright.
    r = cl.get("/api/rules").json()["ships"]
    assert r["bomb_ketch"]["bombard"] > 0 and r["frigate"]["role"]
