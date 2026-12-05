"""Charting: which waters a human captain has explored.

The client draws only charted waters; the rest of the world stays blank parchment until a
fleet sails there. This is presentation, not detection: it never hides a fleet the rules
let you see (sightings are listed wherever they are), and NPCs don't use it.

Charted waters are the union, kept forever, of:
- home waters around the home island, and smaller waters around any other island held;
- each fleet's sight range (+ a margin) around where it ends each Tide;
- every Free Port, with a little water around it (they are on every chart).
"""

from __future__ import annotations

from tidewatch.balance import Balance
from tidewatch.hexgrid import Hex, disk, distance
from tidewatch.model import World


def _cfg(balance: Balance) -> dict[str, int]:
    return {k: int(v) for k, v in balance.intel["charting"].items()}


def visible_now(world: World, balance: Balance, pid: int) -> set[Hex]:
    """Hexes charted by what the captain holds and where their fleets are right now."""
    c = _cfg(balance)
    p = world.players[pid]
    out: set[Hex] = set()

    def add(center: Hex, radius: int) -> None:
        for h in disk(radius, center):
            if distance(h, (0, 0)) <= world.radius:
                out.add(h)

    for _, isl in sorted(world.islands.items()):
        if isl.owner == pid:
            add(isl.hex, c["home_waters"] if isl.id == p.home_island else c["island"])
        elif isl.npc_type == "free_port":
            add(isl.hex, c["free_port"])
    for _, f in sorted(world.fleets.items()):
        if f.owner == pid and f.ships:
            sight = max(balance.ships[s.cls].sight_range for s in f.ships.values())
            add(f.hex, sight + c["fleet"])
    return out


def charted(world: World, balance: Balance, pid: int) -> set[Hex]:
    """Everything the captain has ever charted, including what they see now."""
    stored = {(q, r) for q, r in world.players[pid].explored}
    return stored | visible_now(world, balance, pid)


def update(world: World, balance: Balance) -> None:
    """Remember newly charted waters for every human captain (once per Tide)."""
    for pid, p in sorted(world.players.items()):
        if p.kind == "npc":
            continue
        p.explored = [list(h) for h in sorted(charted(world, balance, pid))]
