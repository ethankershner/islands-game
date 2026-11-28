"""What an NPC Captain believes about other sides' strength, from intel only (M5).

NPCs no longer read the true world state for enemy fleets. Each Tide they fold the
reports in their Intel Ledger (own, allied and received ones from captains they trust)
into a memory of fleets seen per party, and estimate a party's power as:

    fleets seen recently (by their reported make-up) + island defences (public)
    + a prior for members whose fleets they haven't seen.

Unseen captains are assumed to be moderately armed, so a fog-bound NPC is cautious
rather than reckless. A forged report of a big fleet can scare one off (or bait it in).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from tidewatch.fixed import Q, fp
from tidewatch.rules import intel
from tidewatch.rules.diplomacy import party_members
from tidewatch.rules.raids import defence_strength

if TYPE_CHECKING:
    from tidewatch.npc.planner import Npc


def _cfg(n: Npc) -> dict[str, Any]:
    return n.balance.npc["estimates"]


def _class_power(n: Npc, cls: str, hull_pct: int) -> int:
    sdef = n.balance.ships[cls]
    return fp(sdef.guns) * hull_pct // 100 + fp(sdef.hull) * hull_pct // 500


def report_power(n: Npc, r: dict[str, Any]) -> int:
    """A fighting strength read off a report (what the reader can see, not the truth)."""
    c = _cfg(n)
    if r.get("ships"):
        return sum(_class_power(n, s["class"], int(s["hull_pct"])) for s in r["ships"])
    mix = r.get("mix") or {}
    if mix:
        return int(mix.get("warships", 0)) * fp(c["warship"]) + int(mix.get("merchants", 0)) * fp(
            c["merchant"]
        )
    count = int(r.get("count", 0))
    return count * fp(c["warship"]) // 2


def trusted(n: Npc, r: dict[str, Any]) -> bool:
    if r["provenance"] in ("own", "allied"):
        return True
    if r["provenance"] != "received":
        return False
    src = n.world.players.get(int(r["source"]))
    if src is None or src.intel_checked < 3:
        return True  # no record yet: give the benefit of the doubt
    return src.intel_consistent * 100 >= src.intel_checked * int(_cfg(n)["trust_min_pct"])


def remember(n: Npc) -> None:
    """Fold this Tide's trusted reports into the NPC's memory of fleets seen."""
    w = n.world
    keep = int(_cfg(n)["memory_tides"])
    seen: dict[str, dict[str, list[int]]] = n.memory.setdefault("seen", {})
    for r in intel.known_reports(w, n.pid, w.tide - 1):
        party = r.get("party_id")
        if party is None or not trusted(n, r):
            continue
        key = f"f{r['fleet']}" if r.get("fleet") is not None else f"r{r['id']}"
        ships = int(r.get("count", 0))
        warships = int((r.get("mix") or {}).get("warships", ships))
        merchants = int((r.get("mix") or {}).get("merchants", 0))
        prev = seen.setdefault(str(party), {}).get(key)
        if prev is None or int(r["tide"]) >= prev[1]:
            seen[str(party)][key] = [
                report_power(n, r),
                int(r["tide"]),
                warships,
                merchants,
                int(r["q"]),
                int(r["r"]),
            ]
    for party in list(seen):
        seen[party] = {k: v for k, v in seen[party].items() if w.tide - v[1] < keep}
        if not seen[party]:
            del seen[party]


def seen_fleets(n: Npc, party: int) -> list[list[int]]:
    return [v for _, v in sorted(n.memory.get("seen", {}).get(str(party), {}).items())]


def party_power(n: Npc, party: int) -> int:
    """Estimated fighting strength of a party (fleets seen + defences + unseen prior)."""
    w, b = n.world, n.balance
    fleets = seen_fleets(n, party)
    total = sum(v[0] for v in fleets)
    members = party_members(w, party)
    for m in members:
        home_id = w.players[m].home_island
        home = w.islands.get(home_id) if home_id else None
        if home is not None and home.owner == m:
            total += defence_strength(home, b, w)
    # Members whose fleets we haven't seen: assume a moderate force for each.
    unseen = max(0, len(members) - len(fleets))
    total += unseen * fp(_cfg(n)["unseen_member"])
    return total


def target_power(n: Npc, pid: int) -> int:
    """How strong one captain looks as a war target.

    Local strength (fleets seen near their home, their defences, and a guess if nobody
    has scouted them) plus a quarter of the rest of their side: friends may or may not
    come to help.
    """
    from tidewatch.hexgrid import distance
    from tidewatch.rules.diplomacy import party_of

    w, b = n.world, n.balance
    c = _cfg(n)
    party = party_of(w, pid)
    home_id = w.players[pid].home_island
    home = w.islands.get(home_id) if home_id else None
    if home is None:
        return party_power(n, party)
    near = sum(
        v[0]
        for v in seen_fleets(n, party)
        if len(v) >= 6 and distance((v[4], v[5]), home.hex) <= int(c["near_home"])
    )
    scouted = n.memory.get("scouted", {}).get(str(pid))
    fresh = scouted is not None and w.tide - int(scouted) < int(c["memory_tides"])
    local = near + (defence_strength(home, b, w) if home.owner == pid else 0)
    if not fresh and near == 0:
        local += fp(c["unseen_member"])
    rest = max(0, party_power(n, party) - local)
    return local + rest * int(c["rest_of_party_pct"]) // 100


def merchants_seen(n: Npc, party: int) -> int:
    return sum(v[3] for v in seen_fleets(n, party))


def known_power_q(n: Npc, party: int) -> int:
    """Integer view, for logs and tests."""
    return party_power(n, party) // Q
