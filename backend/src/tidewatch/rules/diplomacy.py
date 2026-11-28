"""War and peace between players (Tide phase 1; docs/08 8.4, minimal M3 version).

M3 has player-to-player wars only. M4 replaces "player" with "faction" (a player who is
not in a faction counts as a faction of one) and adds treaties.

- A war declaration is announced at the Tide it resolves and becomes active at the next
  Tide, so the target always gets a full day's warning.
- Peace needs both sides: each submits ``offer_peace``. When both offers exist, the war
  ends at that Tide.
- Players under a Harbor Charter cannot be declared on. Declaring war yourself ends
  your own Charter.
"""

from __future__ import annotations

from tidewatch.model import World
from tidewatch.rules.events import CRITICAL, RESULTS, EventLog


def war_key(a: int, b: int) -> str:
    lo, hi = (a, b) if a < b else (b, a)
    return f"{lo}:{hi}"


def at_war(world: World, a: int, b: int) -> bool:
    return a != b and war_key(a, b) in world.wars


def is_protected(world: World, pid: int, tide: int | None = None) -> bool:
    p = world.players.get(pid)
    if p is None:
        return False
    t = world.tide if tide is None else tide
    return p.protected_until > t


def hostile(world: World, a: int, b: int) -> bool:
    """Can fleets/islands of a and b fight right now?"""
    if a == b or a == 0 or b == 0:
        return False
    if is_protected(world, a) or is_protected(world, b):
        return False
    return at_war(world, a, b)


def enemies_of(world: World, pid: int) -> list[int]:
    out = []
    for key in sorted(world.wars):
        lo, hi = (int(x) for x in key.split(":"))
        if pid in (lo, hi):
            out.append(hi if pid == lo else lo)
    return out


def announced(world: World, a: int, b: int) -> bool:
    return any(war_key(x["a"], x["b"]) == war_key(a, b) for x in world.war_announcements)


def chronicle(world: World, tide: int, kind: str, text: str, **data: int) -> None:
    world.chronicle.append({"tide": tide, "kind": kind, "text": text, **data})


def declare_war(world: World, a: int, b: int, tide: int, log: EventLog) -> None:
    world.war_announcements.append({"a": a, "b": b, "tide": tide})
    pa, pb = world.players[a], world.players[b]
    pa.protected_until = min(pa.protected_until, tide)
    log.add(a, RESULTS, f"You declared war on {pb.name}. It takes effect at the next Tide.")
    log.add(b, CRITICAL, f"{pa.name} has declared war on you! It takes effect at the next Tide.")
    chronicle(world, tide, "war_declared", f"{pa.name} declared war on {pb.name}", a=a, b=b)


def activate_wars(world: World, tide: int, log: EventLog) -> None:
    """Wars announced at an earlier Tide become active now."""
    keep = []
    for x in world.war_announcements:
        if x["tide"] >= tide:
            keep.append(x)
            continue
        a, b = x["a"], x["b"]
        if a in world.players and b in world.players and not at_war(world, a, b):
            world.wars[war_key(a, b)] = {"since": tide, "declared_by": a}
            name_a, name_b = world.players[a].name, world.players[b].name
            log.add(a, CRITICAL, f"You are now at war with {name_b}.")
            log.add(b, CRITICAL, f"You are now at war with {name_a}.")
    world.war_announcements = keep


def offer_peace(world: World, a: int, b: int, tide: int, log: EventLog) -> bool:
    """Record a peace offer; returns True if this makes peace."""
    world.peace_offers[f"{a}:{b}"] = tide
    if f"{b}:{a}" in world.peace_offers:
        make_peace(world, a, b, tide, log)
        return True
    log.add(a, RESULTS, f"You offered peace to {world.players[b].name}.")
    log.add(b, RESULTS, f"{world.players[a].name} offers peace. Offer peace back to accept.")
    return False


def make_peace(world: World, a: int, b: int, tide: int, log: EventLog) -> None:
    world.wars.pop(war_key(a, b), None)
    world.peace_offers.pop(f"{a}:{b}", None)
    world.peace_offers.pop(f"{b}:{a}", None)
    # End any ongoing battles between them.
    for bid, battle in sorted(world.battles.items()):
        if {battle["a"], battle["b"]} == {a, b}:
            for fid in battle["fleets_a"] + battle["fleets_b"]:
                f = world.fleets.get(fid)
                if f is not None:
                    f.battle = None
            del world.battles[bid]
    name_a, name_b = world.players[a].name, world.players[b].name
    log.add(a, CRITICAL, f"Peace with {name_b}.")
    log.add(b, CRITICAL, f"Peace with {name_a}.")
    chronicle(world, tide, "peace", f"{name_a} and {name_b} made peace", a=a, b=b)


def end_wars_of(world: World, pid: int) -> None:
    """Used when a player leaves the world for good."""
    for key in [k for k in world.wars if pid in (int(x) for x in k.split(":"))]:
        del world.wars[key]
    world.war_announcements = [x for x in world.war_announcements if pid not in (x["a"], x["b"])]
    world.peace_offers = {
        k: v for k, v in world.peace_offers.items() if pid not in (int(x) for x in k.split(":"))
    }
