"""World storage on disk: current state, per-Tide snapshots and Dispatches.

Layout of a world directory::

    world.json                      current state (including pending orders)
    snapshots/tide-0000.json        state at the start of each Tide (before resolution)
    dispatches/tide-0001/<id>.json  each player's Dispatch, structured
    dispatches/tide-0001/<id>.txt   the same, rendered as text
"""

from __future__ import annotations

import json
from pathlib import Path

from tidewatch.balance import Balance
from tidewatch.engine.dispatch import Dispatch
from tidewatch.engine.runner import step
from tidewatch.model import World

WORLD_FILE = "world.json"


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    tmp.replace(path)


def save_world(world_dir: Path, world: World) -> None:
    _write(world_dir / WORLD_FILE, world.to_json())


def load_world(world_dir: Path) -> World:
    path = world_dir / WORLD_FILE
    if not path.exists():
        raise FileNotFoundError(f"no world at {world_dir} (run 'tidewatch new-world' first)")
    return World.from_json(path.read_text(encoding="utf-8"))


def snapshot_path(world_dir: Path, tide: int) -> Path:
    return world_dir / "snapshots" / f"tide-{tide:04d}.json"


def dispatch_dir(world_dir: Path, tide: int) -> Path:
    return world_dir / "dispatches" / f"tide-{tide:04d}"


def advance(
    world_dir: Path, world: World, balance: Balance, bots: bool = False, archive: bool = True
) -> dict[int, Dispatch]:
    """Snapshot, let NPCs (and bots) plan, resolve one Tide, then save state and Dispatches.

    The snapshot is taken before computer players plan, so snapshot + human orders
    replays exactly (NPC planning is deterministic). ``archive=False`` (a watched
    simulation) keeps only the world itself: no snapshot and no Dispatch files.
    """
    if archive:
        _write(snapshot_path(world_dir, world.tide), world.to_json())
    dispatches = step(world, balance, bots=bots)
    if not archive:
        save_world(world_dir, world)
        return dispatches
    ddir = dispatch_dir(world_dir, world.tide)
    for pid, d in sorted(dispatches.items()):
        _write(ddir / f"{pid}.json", json.dumps(d.to_dict(), sort_keys=True, indent=1) + "\n")
        _write(ddir / f"{pid}.txt", d.render())
    save_world(world_dir, world)
    return dispatches


def read_dispatch(world_dir: Path, tide: int, player: int) -> str:
    path = dispatch_dir(world_dir, tide) / f"{player}.txt"
    if not path.exists():
        raise FileNotFoundError(f"no Dispatch for player {player} at Tide {tide}")
    return path.read_text(encoding="utf-8")
