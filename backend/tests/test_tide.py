"""Engine-level tests: invariants, the 100-Tide run and determinism."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from tidewatch.balance import Balance
from tidewatch.bots.scripted import submit_bot_orders
from tidewatch.engine.tide import check_invariants, run_tide
from tidewatch.model import World
from tidewatch.rules import orders as ords
from tidewatch.worldgen import generate_world


def _run(world: World, balance: Balance, tides: int) -> None:
    for _ in range(tides):
        submit_bot_orders(world, balance)
        run_tide(world, balance)


def test_hundred_tides_with_scripted_players(balance: Balance) -> None:
    world = generate_world(42, balance, players=4)
    start_pop = {pid: sum(i.pop for i in world.islands_of(pid)) for pid in world.players}
    start_buildings = {
        pid: sum(len(i.buildings) for i in world.islands_of(pid)) for pid in world.players
    }
    _run(world, balance, 100)
    assert world.tide == 100
    for pid in world.players:
        isls = world.islands_of(pid)
        assert sum(i.pop for i in isls) > start_pop[pid], "population should grow"
        assert sum(len(i.buildings) for i in isls) > start_buildings[pid], "bots should build"
        assert all(i.happiness >= 40 for i in isls)
        assert all(f.docked_island is not None or f.path for f in world.fleets_of(pid))


def test_runs_are_deterministic_in_process(balance: Balance) -> None:
    a = generate_world(5, balance, players=3)
    b = generate_world(5, balance, players=3)
    _run(a, balance, 30)
    _run(b, balance, 30)
    assert a.to_json() == b.to_json()


def test_json_roundtrip_mid_game_is_lossless(balance: Balance) -> None:
    a = generate_world(9, balance, players=2)
    _run(a, balance, 10)
    b = World.from_json(a.to_json())
    _run(a, balance, 10)
    _run(b, balance, 10)
    assert a.to_json() == b.to_json()


def _cli_run(world_dir: Path, hash_seed: str) -> bytes:
    env = dict(os.environ, PYTHONHASHSEED=hash_seed)
    base = [sys.executable, "-m", "tidewatch.cli", "--world", str(world_dir)]
    subprocess.run(
        [*base, "new-world", "--seed", "11", "--players", "3", "--force"],
        check=True,
        env=env,
        capture_output=True,
    )
    subprocess.run(
        [*base, "advance", "25", "--bots", "--quiet"], check=True, env=env, capture_output=True
    )
    return (world_dir / "world.json").read_bytes()


def test_runs_are_byte_identical_across_processes(tmp_path: Path) -> None:
    """Same seed + orders in two processes with different hash seeds -> identical state."""
    a = _cli_run(tmp_path / "a", "1")
    b = _cli_run(tmp_path / "b", "12345")
    assert a == b
    snaps_a = sorted((tmp_path / "a" / "snapshots").iterdir())
    snaps_b = sorted((tmp_path / "b" / "snapshots").iterdir())
    assert [p.read_bytes() for p in snaps_a] == [p.read_bytes() for p in snaps_b]


# --- property test: random (often invalid) orders never break invariants -------------

BUILDINGS = [
    "housing",
    "farm",
    "fishery",
    "lumber_camp",
    "quarry",
    "sawmill",
    "warehouse",
    "shipyard",
    "mine",
    "nonsense",
]

order_strategy = st.one_of(
    st.fixed_dictionaries({"type": st.just("build"), "building": st.sampled_from(BUILDINGS)}),
    st.fixed_dictionaries({"type": st.just("demolish"), "pick": st.integers(0, 10)}),
    st.fixed_dictionaries({"type": st.just("upgrade"), "pick": st.integers(0, 10)}),
    st.fixed_dictionaries({"type": st.just("upgrade_hall")}),
    st.fixed_dictionaries(
        {
            "type": st.just("load"),
            "res": st.sampled_from(["timber", "stone", "food"]),
            "amt": st.integers(1, 400),
        }
    ),
    st.fixed_dictionaries(
        {
            "type": st.just("unload"),
            "res": st.sampled_from(["timber", "stone", "food"]),
            "amt": st.integers(1, 400),
        }
    ),
    st.fixed_dictionaries(
        {"type": st.just("move"), "dq": st.integers(-6, 6), "dr": st.integers(-6, 6)}
    ),
    st.fixed_dictionaries(
        {
            "type": st.just("set_priorities"),
            "order": st.permutations(["food", "raw", "refined", "infrastructure", "military"]),
        }
    ),
)


def _concrete(world: World, pid: int, spec: dict) -> dict:
    home = world.islands[world.players[pid].home_island]  # type: ignore[index]
    fleet = world.fleets_of(pid)[0]
    bids = sorted(home.buildings)
    t = spec["type"]
    if t == "build":
        return {"type": "build", "island": home.id, "building": spec["building"]}
    if t in ("demolish", "upgrade"):
        bid = bids[spec["pick"] % len(bids)] if bids else 0
        return {"type": t, "island": home.id, "building_id": bid}
    if t == "upgrade_hall":
        return {"type": t, "island": home.id}
    if t in ("load", "unload"):
        return {"type": t, "fleet": fleet.id, "goods": {spec["res"]: spec["amt"]}}
    if t == "move":
        return {
            "type": "move",
            "fleet": fleet.id,
            "to": [[home.q + spec["dq"], home.r + spec["dr"]], {"island": home.id}],
        }
    return {"type": t, "island": home.id, "order": spec["order"]}


@settings(
    max_examples=40, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture]
)
@given(st.lists(st.lists(order_strategy, max_size=4), min_size=5, max_size=15))
def test_random_orders_never_break_invariants(
    balance: Balance, tide_orders: list[list[dict]]
) -> None:
    world = generate_world(3, balance, players=1)
    pid = min(world.players)
    for specs in tide_orders:
        for spec in specs:
            order = _concrete(world, pid, spec)
            if not ords.validate(world, balance, pid, order):
                world.pending_orders.setdefault(pid, []).append(order)
        run_tide(world, balance)
        check_invariants(world)
    assert world.tide == len(tide_orders)
