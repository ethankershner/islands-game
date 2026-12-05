"""Captain profiles: what anyone may know about a captain, and their achievements.

Everything here is public: island holdings (anyone can see whose flag flies where), Hall
levels (a town's size is plain from the sea), faction membership, wars, intel reputation,
the public Chronicle, and the captain's own bio. Fleets, treasuries and stores are never
included. Achievements are derived from that public record, so they need no storage of
their own and can't drift out of step with the world.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from tidewatch.model import World
from tidewatch.rules import intel
from tidewatch.rules.diplomacy import enemies_of, party_name, party_of
from tidewatch.rules.movement import is_trading_port

BIO_MAX = 400


@dataclass(frozen=True)
class Achievement:
    id: str
    title: str
    text: str


ACHIEVEMENTS: list[Achievement] = [
    Achievement("settler", "Settler", "Founded a colony on a new island."),
    Achievement("archipelago", "Archipelago", "Holds three islands or more."),
    Achievement("thalassocrat", "Thalassocrat", "Holds six islands or more."),
    Achievement("giant", "Lord of a Giant", "Holds a huge island."),
    Achievement("builder", "Master Builder", "Raised a Governor's Hall to level 3."),
    Achievement("exchange", "Harbourmaster", "Runs an Exchange open to every captain."),
    Achievement("conqueror", "Conqueror", "Took an island by force."),
    Achievement("blooded", "Blooded", "Fought in a major sea battle."),
    Achievement("founder", "Founder", "Founded a faction."),
    Achievement("peacemaker", "Peacemaker", "Made peace after a war."),
    Achievement("honest", "Honest Lookout", "Shared intel that proved true, five times or more."),
]


def _involved(c: dict[str, Any], pid: int) -> bool:
    return pid in (c.get("a"), c.get("b"))


def earned(world: World, pid: int) -> set[str]:
    p = world.players[pid]
    held = world.islands_of(pid)
    out: set[str] = set()
    for c in world.chronicle:
        kind = c.get("kind")
        if kind == "colony" and c.get("a") == pid:
            out.add("settler")
        elif kind == "island_taken" and c.get("a") == pid and c.get("b"):
            out.add("conqueror")
        elif kind == "battle" and _involved(c, pid):
            out.add("blooded")
        elif kind == "faction_founded" and c.get("a") == pid:
            out.add("founder")
        elif kind == "peace" and _involved(c, pid):
            out.add("peacemaker")
    if len(held) >= 3:
        out.add("archipelago")
    if len(held) >= 6:
        out.add("thalassocrat")
    if any(i.size == "huge" for i in held):
        out.add("giant")
    if any(i.hall_level >= 3 for i in held):
        out.add("builder")
    if any(is_trading_port(i) for i in held):
        out.add("exchange")
    if p.intel_consistent >= 5:
        out.add("honest")
    return out


def summary(world: World, pid: int) -> dict[str, Any]:
    """The short public line about a captain, for lists and the political chart."""
    p = world.players[pid]
    party = party_of(world, pid)
    fac = world.factions.get(p.faction) if p.faction is not None else None
    return {
        "id": pid,
        "name": p.name,
        "npc": p.kind == "npc",
        "state": p.state,
        "party": party,
        "party_name": party_name(world, party),
        "faction": None
        if fac is None or fac.state == "dissolved"
        else {"id": fac.id, "name": fac.name, "type": fac.type},
        "islands": len(world.islands_of(pid)),
    }


def profile(
    world: World, pid: int, viewer: int | None = None, charted: set[tuple[int, int]] | None = None
) -> dict[str, Any]:
    """A captain's public profile. Island positions are given only where the viewer has
    charted them, so a profile never reveals a place the chart doesn't show."""
    p = world.players[pid]
    got = earned(world, pid)
    islands = []
    for i in world.islands_of(pid):
        row: dict[str, Any] = {
            "id": i.id,
            "name": i.name,
            "size": i.size,
            "terrain": i.terrain,
            "hall_level": i.hall_level,
            "home": i.id == p.home_island,
        }
        if charted is None or i.hex in charted:
            row["hex"] = [i.q, i.r]
        islands.append(row)
    fac = world.factions.get(p.faction) if p.faction is not None else None
    faction = None
    if fac is not None and fac.state != "dissolved":
        faction = {
            "id": fac.id,
            "name": fac.name,
            "type": fac.type,
            "leader": world.players[fac.leader].name if fac.leader in world.players else None,
            "members": [
                {"id": m, "name": world.players[m].name}
                for m in sorted(fac.members)
                if m in world.players
            ],
            "founded_tide": fac.founded_tide,
        }
    events = [
        {"tide": int(c["tide"]), "kind": str(c["kind"]), "text": str(c["text"])}
        for c in world.chronicle
        if _involved(c, pid)
    ][-12:]
    return {
        **summary(world, pid),
        "bio": p.bio,
        "you": viewer == pid,
        "protected_until": p.protected_until,
        "infamy": p.infamy // 1000,
        "intel_reputation": intel.reputation(world, pid),
        "at_war_with": [{"id": e, "name": world.players[e].name} for e in enemies_of(world, pid)],
        "holdings": {
            "islands": len(islands),
            "towns": sum(1 for i in world.islands_of(pid) if i.settled),
            "largest_hall": max((i.hall_level for i in world.islands_of(pid)), default=0),
            "by_size": {
                s: n
                for s in ("islet", "small", "medium", "large", "huge")
                if (n := sum(1 for i in islands if i["size"] == s))
            },
        },
        "island_list": islands,
        "faction_detail": faction,
        "achievements": [
            {"id": a.id, "title": a.title, "text": a.text, "earned": a.id in got}
            for a in ACHIEVEMENTS
        ],
        "chronicle": events,
    }


def set_bio(world: World, pid: int, text: str) -> str:
    """Store a captain's bio: plain text, trimmed, at most BIO_MAX characters."""
    clean = "".join(ch for ch in text if ch == "\n" or ch.isprintable()).strip()
    world.players[pid].bio = clean[:BIO_MAX]
    return world.players[pid].bio
