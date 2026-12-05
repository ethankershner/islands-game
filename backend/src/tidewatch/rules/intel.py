"""Fog of war and intelligence (Tide phase 4; docs/09).

Every Tide, each observer (fleet, Watchtower, settled island) rolls to detect every
non-friendly fleet within its range:

    P = clamp(S x Q / (S x Q + d^2), 5%, 98%)

S is the target fleet's signature (sum of its ships', x0.6 if Running Silent); Q is the
observer's quality; d is the distance in hexes (at least 1). The same roll decides how
much is learned: Full (owner, exact ships, heading, mission, cargo), Sighting (party,
ship count +-1, warships vs merchants, heading) or Glimpse ("a fleet", its size, where).

Reports live in each player's Intel Ledger:

- ``own``: their own observers. These are true, and the server knows it.
- ``allied``: own reports of faction-mates and allies (shared vision). Computed, not stored.
- ``received``: shared by another captain. These may be forged; the receiver can't tell.
- ``forged``: a report a player made up (only the forger sees it as forged).

When a received report can later be compared with the receiver's own observations, the
sender's public **intel reputation** records whether it held up.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from tidewatch.balance import Balance
from tidewatch.fixed import Q, fp, mul, ratio
from tidewatch.hexgrid import Hex, distance
from tidewatch.model import Fleet, World
from tidewatch.rng import Rng
from tidewatch.rules import diplomacy as dip

WARSHIP_CLASSES = ("sloop", "brigantine", "corsair", "frigate", "galleon", "ship_of_the_line")
FIDELITY_RANK = {"glimpse": 1, "sighting": 2, "full": 3}


@dataclass
class Observer:
    owner: int
    hex: Hex
    range: int
    quality: int  # fixed-point
    key: str  # stable id for RNG keys, e.g. "f123" or "i45"


def cfg(balance: Balance) -> dict[str, Any]:
    return balance.intel


def friendly(world: World, a: int, b: int, tide: int) -> bool:
    pa, pb = dip.party_of(world, a), dip.party_of(world, b)
    return pa == pb or dip.allied(world, pa, pb, tide)


def fleet_signature(fleet: Fleet, balance: Balance) -> int:
    sig = sum(balance.ships[s.cls].signature for s in fleet.ships.values())
    if fleet.stance == "run_silent":
        sig = mul(sig, fp(cfg(balance)["detection"]["run_silent"]))
    return sig


def observers(world: World, balance: Balance) -> list[Observer]:
    d = cfg(balance)["detection"]
    out: list[Observer] = []
    for fid, f in sorted(world.fleets.items()):
        if not f.ships:
            continue
        best = max(f.ships.values(), key=lambda s: (balance.ships[s.cls].sight_quality, s.id))
        sdef = balance.ships[best.cls]
        extra_sloops = sum(1 for s in f.ships.values() if s.cls == "sloop") - (
            1 if best.cls == "sloop" else 0
        )
        bonus = min(fp(d["extra_sloop_max"]), extra_sloops * fp(d["extra_sloop_quality"]))
        out.append(
            Observer(
                f.owner, f.hex, sdef.sight_range, mul(fp(sdef.sight_quality), Q + bonus), f"f{fid}"
            )
        )
    for iid, isl in sorted(world.islands.items()):
        if not isl.settled or isl.owner is None:
            continue
        towers = [b.level for b in isl.buildings.values() if b.type == "watchtower"]
        if towers:
            rng_, q = d["watchtower"][max(towers)]
        else:
            rng_, q = d["island"]
        out.append(Observer(isl.owner, isl.hex, int(rng_), fp(q), f"i{iid}"))
    return out


def chance(sig: int, quality: int, dist: int, balance: Balance) -> int:
    d = cfg(balance)["detection"]
    sq = mul(sig, quality)
    dd = max(1, dist) ** 2 * Q
    p = ratio(sq, sq + dd) if sq + dd else 0
    return max(fp(d["min_chance"]), min(fp(d["max_chance"]), p))


def flagship(classes: list[str], balance: Balance) -> str | None:
    """The biggest ship of a fleet (by hull): the silhouette a lookout makes out first, and
    the one the chart draws for the fleet."""
    known = [c for c in classes if c in balance.ships]
    return max(known, key=lambda c: (balance.ships[c].hull, c)) if known else None


def _size(n: int, balance: Balance) -> str:
    s = cfg(balance)["detection"]["size"]
    return "small" if n <= int(s["small"]) else "medium" if n <= int(s["medium"]) else "large"


def _heading(fleet: Fleet) -> list[int] | None:
    if not fleet.path:
        return None
    nxt = fleet.path[0]
    return [nxt[0] - fleet.q, nxt[1] - fleet.r]


def make_report(
    world: World, balance: Balance, fleet: Fleet, fidelity: str, tide: int, observer: int, rng: Rng
) -> dict[str, Any]:
    n = len(fleet.ships)
    rep: dict[str, Any] = {
        "id": world.new_id(),
        "tide": tide,
        "q": fleet.q,
        "r": fleet.r,
        "fidelity": fidelity,
        "size": _size(n, balance),
        "provenance": "own",
        "source": observer,
        "fleet": fleet.id,  # server-only for glimpses and sightings
        "forged": False,
    }
    if fidelity in ("sighting", "full"):
        party = dip.party_of(world, fleet.owner)
        rep["party"] = dip.party_name(world, party)
        rep["party_id"] = party
        rep["count"] = max(1, n + rng.randint(-1, 1)) if fidelity == "sighting" else n
        warships = sum(1 for s in fleet.ships.values() if s.cls in WARSHIP_CLASSES)
        rep["mix"] = {"warships": warships, "merchants": n - warships}
        rep["heading"] = _heading(fleet)
        rep["flagship"] = flagship([s.cls for s in fleet.ships.values()], balance)
    if fidelity == "full":
        rep["owner"] = fleet.owner
        rep["owner_name"] = world.players[fleet.owner].name
        rep["ships"] = [
            {"class": s.cls, "hull_pct": s.hull * 100 // max(1, balance.ships[s.cls].hull)}
            for _, s in sorted(fleet.ships.items())
        ]
        rep["mission"] = fleet.mission.get("type") if fleet.mission else None
        rep["cargo_units"] = fleet.cargo_used() // Q
        # Alongside, you can read the hold: what it carries, not just how much.
        rep["cargo"] = {r: q // Q for r, q in sorted(fleet.cargo.items()) if q >= Q}
        rep["marines"] = fleet.marines
    return rep


def detect(world: World, balance: Balance, tide: int) -> dict[int, list[dict[str, Any]]]:
    """Run detection for this Tide; store and return the new own-reports per player."""
    d = cfg(balance)["detection"]
    full_share, sight_share = fp(d["full_share"]), fp(d["sighting_share"])
    obs = observers(world, balance)
    by_owner: dict[int, list[Observer]] = {}
    for o in obs:
        by_owner.setdefault(o.owner, []).append(o)
    new: dict[int, list[dict[str, Any]]] = {}
    targets = [f for _, f in sorted(world.fleets.items()) if f.ships]
    for owner, olist in sorted(by_owner.items()):
        if world.players.get(owner) is None or world.players[owner].state == "departed":
            continue
        best: dict[int, tuple[int, str]] = {}  # target fleet -> (rank, fidelity)
        for t in targets:
            if t.owner == owner or friendly(world, owner, t.owner, tide):
                continue
            sig = fleet_signature(t, balance)
            for o in olist:
                dist = distance(o.hex, t.hex)
                if dist > o.range:
                    continue
                if t.docked_island is not None and dist > int(d["docked_max_distance"]):
                    continue
                if dist == 0:
                    fid = "full"
                else:
                    p = chance(sig, o.quality, dist, balance)
                    u = Rng(world.seed, tide, "detect", o.key, t.id).randint(0, Q - 1)
                    if u >= p:
                        continue
                    fid = (
                        "full"
                        if u < mul(p, full_share)
                        else "sighting"
                        if u < mul(p, sight_share)
                        else "glimpse"
                    )
                rank = FIDELITY_RANK[fid]
                if rank > best.get(t.id, (0, ""))[0]:
                    best[t.id] = (rank, fid)
                if rank == 3:
                    break
        reps = []
        for tid_, (_, fid) in sorted(best.items()):
            rng = Rng(world.seed, tide, "report", owner, tid_)
            reps.append(make_report(world, balance, world.fleets[tid_], fid, tide, owner, rng))
        if reps:
            new[owner] = reps
            world.intel.setdefault(owner, []).extend(reps)
    expire(world, balance, tide)
    return new


def expire(world: World, balance: Balance, tide: int) -> None:
    keep = int(cfg(balance)["reports"]["expire_tides"])
    for pid in list(world.intel):
        world.intel[pid] = [r for r in world.intel[pid] if tide - int(r["tide"]) < keep]
        if not world.intel[pid]:
            del world.intel[pid]


# --- the ledger ------------------------------------------------------------------------


def known_reports(world: World, pid: int, since: int | None = None) -> list[dict[str, Any]]:
    """Everything a player knows: own, allied (computed) and received reports."""
    tide = world.tide
    out: list[dict[str, Any]] = []
    for r in world.intel.get(pid, []):
        if since is None or int(r["tide"]) >= since:
            out.append(r)
    for other in sorted(world.intel):
        if other == pid or not friendly(world, pid, other, tide):
            continue
        for r in world.intel[other]:
            if r["provenance"] != "own" or (since is not None and int(r["tide"]) < since):
                continue
            c = dict(r)
            c["provenance"] = "allied"
            out.append(c)
    return out


def detected_fleets(world: World, pid: int, since: int) -> set[int]:
    """Real fleet ids this player (or its friends) detected since a Tide: for the engine."""
    return {
        int(r["fleet"])
        for r in known_reports(world, pid, since)
        if r["provenance"] in ("own", "allied") and r.get("fleet") is not None
    }


def client_view(r: dict[str, Any]) -> dict[str, Any]:
    """What a client may see of a report (no server-only fields)."""
    hidden = {"forged"} if r["provenance"] != "forged" else set()
    if r["fidelity"] != "full" or r["provenance"] in ("received",):
        hidden.add("fleet")
    return {k: v for k, v in r.items() if k not in hidden}


def share(world: World, pid: int, report_id: int, to: int) -> dict[str, Any]:
    src = next(r for r in known_reports(world, pid) if int(r["id"]) == report_id)
    c = dict(src)
    c["id"] = world.new_id()
    c["provenance"] = "received"
    c["source"] = pid
    c["shared_tide"] = world.tide
    c.pop("checked", None)
    world.intel.setdefault(to, []).append(c)
    return c


def forge(world: World, pid: int, fields: dict[str, Any]) -> dict[str, Any]:
    """Make up a report (the forger sees it as forged; recipients as received)."""
    rep = {
        "id": world.new_id(),
        "tide": int(fields.get("tide", world.tide)),
        "q": int(fields["q"]),
        "r": int(fields["r"]),
        "fidelity": str(fields.get("fidelity", "sighting")),
        "size": str(fields.get("size", "medium")),
        "provenance": "forged",
        "source": pid,
        "fleet": None,
        "forged": True,
    }
    keys = ("party", "party_id", "count", "mix", "heading", "owner_name", "ships", "mission")
    for k in (*keys, "flagship", "cargo"):
        if k in fields:
            rep[k] = fields[k]
    world.intel.setdefault(pid, []).append(rep)
    return rep


# --- reputation -------------------------------------------------------------------------


def check_received(
    world: World, balance: Balance, tide: int, new: dict[int, list[dict[str, Any]]]
) -> None:
    """Check received reports against what the receiver saw at the same Tide.

    Reports are usually shared between Tides (about Tide N, while N is the latest), so
    this Tide's detection checks reports about this Tide and the one before.
    """
    rc = cfg(balance)["reports"]
    radius = int(rc["check_radius"])
    obs = observers(world, balance)
    for pid, reps in sorted(world.intel.items()):
        pending = [
            r
            for r in reps
            if r["provenance"] == "received"
            and "checked" not in r
            and int(r["tide"]) in (tide - 1, tide)
        ]
        if not pending:
            continue
        mine = [
            r for r in known_reports(world, pid, tide - 1) if r["provenance"] in ("own", "allied")
        ]
        for r in pending:
            pos = (int(r["q"]), int(r["r"]))
            match = any(
                int(m["tide"]) == int(r["tide"])
                and distance(pos, (int(m["q"]), int(m["r"]))) <= radius
                and (r.get("party_id") is None or m.get("party_id") in (None, r["party_id"]))
                for m in mine
            )
            watched = any(
                o.owner == pid
                and distance(o.hex, pos) <= o.range
                and chance(fp(3), o.quality, max(1, distance(o.hex, pos)), balance)
                >= fp(rc["check_min_chance"])
                for o in obs
            )
            if not match and not watched:
                continue
            r["checked"] = "consistent" if match else "inconsistent"
            src = world.players.get(int(r["source"]))
            if src is not None:
                src.intel_checked += 1
                if match:
                    src.intel_consistent += 1


def reputation(world: World, pid: int) -> str:
    p = world.players[pid]
    if p.intel_checked == 0:
        return "unchecked"
    return f"{p.intel_consistent * 100 // p.intel_checked}% consistent ({p.intel_checked} checked)"
