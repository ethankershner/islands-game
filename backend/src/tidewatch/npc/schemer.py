"""Schemer NPC Captains: the intel trade (M5; docs/10 10.0, docs/09 9.3).

Schemers build Watchtowers and keep friends informed: each Tide they may pass a fresh
sighting of a rival fleet to a friendly captain who isn't allied (allies already share
vision). That builds an honest intel reputation.

Dishonest Schemers (low honesty) also bluff in wartime: they forge a report of a big
fleet in their own colours a few hexes off an enemy's home and send it to the enemy, so
the enemy believes it is losing and sues for peace. If the enemy was watching that
water closely enough, the lie is caught and the Schemer's reputation suffers.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from tidewatch.fixed import fp
from tidewatch.hexgrid import distance
from tidewatch.rng import Rng
from tidewatch.rules import diplomacy as dip
from tidewatch.rules import intel
from tidewatch.rules.movement import is_open_sea

if TYPE_CHECKING:
    from tidewatch.npc.planner import Npc

SHARE_CHANCE = fp(0.5)
FORGE_CHANCE = fp(0.25)
DISHONEST_BELOW = fp(0.35)
BLUFF_DISTANCE = 3


def plan_intel(n: Npc) -> None:
    if n.archetype != "schemer":
        return
    w = n.world
    rng = Rng(w.seed, w.tide, "npc-intel", n.pid)
    _share_genuine(n, rng)
    if n.traits.get("honesty", 500) < DISHONEST_BELOW:
        _bluff(n, rng)


def _share_genuine(n: Npc, rng: Rng) -> None:
    from tidewatch.npc.politics import opinion_of

    w = n.world
    mine = dip.party_of(w, n.pid)
    fresh = [
        r
        for r in w.intel.get(n.pid, [])
        if r["provenance"] == "own" and int(r["tide"]) == w.tide and r["fidelity"] != "glimpse"
    ]
    if not fresh or not rng.chance(SHARE_CHANCE):
        return
    friends = []
    for pid, p in sorted(w.players.items()):
        if pid == n.pid or p.state != "active" or p.home_island is None:
            continue
        party = dip.party_of(w, pid)
        if party == mine or dip.allied(w, party, mine, w.tide) or dip.hostile(w, n.pid, pid):
            continue
        if opinion_of(n, party) < 0:
            continue
        home = w.islands.get(p.home_island)
        if home is not None:
            friends.append((pid, party, home.hex))
    sent = 0
    for pid, party, hx in friends:
        # The most useful report: a fleet that isn't theirs, nearest their home.
        useful = [r for r in fresh if r.get("party_id") != party]
        if not useful:
            continue
        r = min(useful, key=lambda r: (distance((int(r["q"]), int(r["r"])), hx), int(r["id"])))
        if distance((int(r["q"]), int(r["r"])), hx) > 8:
            continue
        intel.share(w, n.pid, int(r["id"]), pid)
        n.reasons.append(f"share intel #{r['id']} with {w.players[pid].name}")
        sent += 1
        if sent >= 2:
            return


def _bluff(n: Npc, rng: Rng) -> None:
    from tidewatch.npc.military import warships

    w = n.world
    mine = dip.party_of(w, n.pid)
    enemies = dip.enemy_parties(w, mine)
    if not enemies or not rng.chance(FORGE_CHANCE):
        return
    ep = rng.choice(enemies)
    targets = [m for m in dip.party_members(w, ep) if w.players[m].state == "active"][:2]
    for m in targets:
        home_id = w.players[m].home_island
        home = w.islands.get(home_id) if home_id else None
        if home is None:
            continue
        spots = [h for h in _ring(home.hex, BLUFF_DISTANCE) if is_open_sea(w, h)]
        if not spots:
            continue
        spot = rng.choice(spots)
        count = 2 * len(warships(n)) + 4
        rep = intel.forge(
            w,
            n.pid,
            {
                "q": spot[0],
                "r": spot[1],
                "fidelity": "sighting",
                "size": "large" if count > 8 else "medium",
                "count": count,
                "mix": {"warships": count, "merchants": 0},
                "party": dip.party_name(w, mine),
                "party_id": mine,
                "heading": [_sign(home.hex[0] - spot[0]), _sign(home.hex[1] - spot[1])],
            },
        )
        intel.share(w, n.pid, int(rep["id"]), m)
        n.reasons.append(f"bluff: forged a war fleet near {w.players[m].name}")


def _sign(x: int) -> int:
    return (x > 0) - (x < 0)


def _ring(center: tuple[int, int], radius: int) -> list[tuple[int, int]]:
    from tidewatch.hexgrid import disk

    return [h for h in disk(radius, center) if distance(h, center) == radius]
