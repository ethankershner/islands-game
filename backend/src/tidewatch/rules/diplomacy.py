"""War, peace and treaties between parties (Tide phase 1; docs/08 8.4, 8.5).

A **party** is a faction, or a player who is in no faction (a "faction of one"). Player
ids and faction ids never collide (both come from ``World.new_id``), so a party is just
an id.

- War declarations are announced at the Tide they resolve and become active at the next
  Tide. Allies with a mutual-defence alliance are pulled in when their ally is declared
  upon.
- Peace needs both sides to offer it (or a treaty with a peace clause).
- Treaties: non-aggression (N Tides), alliance (optionally mutual defence), tribute
  (gold per Tide for N Tides) and peace. Breaking one costs Infamy.
- Players under a Harbor Charter cannot be fought, and parties made up only of protected
  players cannot be declared on.
"""

from __future__ import annotations

from typing import Any

from tidewatch.fixed import Q, fp, mul
from tidewatch.model import World
from tidewatch.rules.events import CRITICAL, RESULTS, EventLog

# --- parties ---------------------------------------------------------------------------


def party_of(world: World, x: int) -> int:
    p = world.players.get(x)
    if p is None:
        return x
    if p.faction is not None:
        fac = world.factions.get(p.faction)
        if fac is not None and fac.state != "dissolved":
            return fac.id
    return x


def is_faction(world: World, party: int) -> bool:
    return party in world.factions


def party_members(world: World, party: int) -> list[int]:
    fac = world.factions.get(party)
    if fac is not None:
        return [m for m in fac.members if m in world.players]
    return [party] if party in world.players else []


def party_name(world: World, party: int) -> str:
    fac = world.factions.get(party)
    if fac is not None:
        return fac.name
    p = world.players.get(party)
    return p.name if p is not None else f"#{party}"


def log_party(world: World, log: EventLog, party: int, category: str, text: str) -> None:
    for pid in party_members(world, party):
        log.add(pid, category, text)


def war_key(a: int, b: int) -> str:
    lo, hi = (a, b) if a < b else (b, a)
    return f"{lo}:{hi}"


def parties_at_war(world: World, pa: int, pb: int) -> bool:
    return pa != pb and war_key(pa, pb) in world.wars


def at_war(world: World, a: int, b: int) -> bool:
    """Are a and b (players or parties) on opposite sides of a war?"""
    return parties_at_war(world, party_of(world, a), party_of(world, b))


def is_protected(world: World, pid: int, tide: int | None = None) -> bool:
    p = world.players.get(pid)
    if p is None:
        return False
    t = world.tide if tide is None else tide
    return p.protected_until > t


def party_protected(world: World, party: int) -> bool:
    members = party_members(world, party)
    return bool(members) and all(is_protected(world, m) for m in members)


def hostile(world: World, a: int, b: int) -> bool:
    """Can fleets/islands of players a and b fight right now?"""
    if a == b or a == 0 or b == 0:
        return False
    if is_protected(world, a) or is_protected(world, b):
        return False
    return at_war(world, a, b)


def enemy_parties(world: World, party: int) -> list[int]:
    out = []
    for key in sorted(world.wars):
        lo, hi = (int(x) for x in key.split(":"))
        if party in (lo, hi):
            out.append(hi if party == lo else lo)
    return out


def enemies_of(world: World, pid: int) -> list[int]:
    """Enemy *players* of a player (members of enemy parties), in id order."""
    out: set[int] = set()
    for ep in enemy_parties(world, party_of(world, pid)):
        for m in party_members(world, ep):
            if world.players[m].state in ("active", "idle", "eliminated"):
                out.add(m)
    return sorted(out)


def announced(world: World, a: int, b: int) -> bool:
    pa, pb = party_of(world, a), party_of(world, b)
    return any(war_key(x["a"], x["b"]) == war_key(pa, pb) for x in world.war_announcements)


def chronicle(world: World, tide: int, kind: str, text: str, **data: int) -> None:
    world.chronicle.append({"tide": tide, "kind": kind, "text": text, **data})


# --- treaties --------------------------------------------------------------------------


def _active(t: dict[str, Any], tide: int) -> bool:
    return t["state"] == "active" and (t.get("until") is None or int(t["until"]) > tide)


def treaties_between(world: World, pa: int, pb: int, tide: int) -> list[dict[str, Any]]:
    return [
        t
        for _, t in sorted(world.treaties.items())
        if _active(t, tide) and set(t["parties"]) == {pa, pb}
    ]


def has_nap(world: World, pa: int, pb: int, tide: int) -> bool:
    return any(t["clauses"].get("nap") for t in treaties_between(world, pa, pb, tide))


def allied(world: World, pa: int, pb: int, tide: int) -> bool:
    if pa == pb:
        return True
    return any(t["clauses"].get("alliance") for t in treaties_between(world, pa, pb, tide))


def allies_of(world: World, party: int, tide: int, mutual_only: bool = False) -> list[int]:
    out = set()
    for _, t in sorted(world.treaties.items()):
        if not _active(t, tide) or party not in t["parties"]:
            continue
        c = t["clauses"]
        if c.get("alliance") and (not mutual_only or c.get("mutual_defense")):
            out.update(p for p in t["parties"] if p != party)
    return sorted(out)


def propose_treaty(
    world: World, frm: int, to: int, clauses: dict[str, Any], tide: int, log: EventLog
) -> int:
    tid = world.new_id()
    world.treaties[tid] = {
        "id": tid,
        "parties": [frm, to],
        "proposed_by": frm,
        "clauses": clauses,
        "tide": tide,
        "state": "proposed",
        "until": None,
        "signed_tide": None,
    }
    log_party(
        world,
        log,
        frm,
        RESULTS,
        f"Proposed treaty #{tid} to {party_name(world, to)}: {describe_clauses(world, clauses)}",
    )
    log_party(
        world,
        log,
        to,
        CRITICAL,
        f"{party_name(world, frm)} proposes treaty #{tid}: "
        f"{describe_clauses(world, clauses)}. Accept it with 'accept_treaty'.",
    )
    return tid


def describe_clauses(world: World, c: dict[str, Any]) -> str:
    parts = []
    if c.get("peace"):
        parts.append("peace")
    if c.get("nap"):
        parts.append(f"non-aggression for {c['nap']} Tides")
    if c.get("alliance"):
        parts.append("alliance" + (" with mutual defence" if c.get("mutual_defense") else ""))
    if c.get("tribute"):
        tr = c["tribute"]
        parts.append(
            f"tribute of {int(tr['amount']) / Q:.0f} gold/Tide from "
            f"{party_name(world, int(tr['payer']))} for {tr['tides']} Tides"
        )
    if c.get("protection"):
        parts.append(f"{party_name(world, int(c['protection']['protector']))} protects the other")
    if c.get("duration"):
        parts.append(f"lasting {c['duration']} Tides")
    return ", ".join(parts) or "(no clauses)"


def accept_treaty(world: World, tid: int, tide: int, log: EventLog) -> None:
    t = world.treaties[tid]
    c = t["clauses"]
    t["state"] = "active"
    t["signed_tide"] = tide
    lengths = [int(c[k]) for k in ("nap", "duration") if c.get(k)]
    if c.get("tribute"):
        lengths.append(int(c["tribute"]["tides"]))
    t["until"] = tide + max(lengths) if lengths else None
    a, b = t["parties"]
    if c.get("peace"):
        make_peace(world, a, b, tide, log)
    text = f"Treaty #{tid} with {{other}} is signed: {describe_clauses(world, c)}"
    log_party(world, log, a, CRITICAL, text.format(other=party_name(world, b)))
    log_party(world, log, b, CRITICAL, text.format(other=party_name(world, a)))
    chronicle(
        world,
        tide,
        "treaty",
        f"{party_name(world, a)} and {party_name(world, b)} signed "
        f"a treaty ({describe_clauses(world, c)})",
        a=a,
        b=b,
    )


def break_treaty(
    world: World, tid: int, breaker: int, tide: int, log: EventLog, balance: Any
) -> None:
    t = world.treaties[tid]
    t["state"] = "broken"
    t["broken_by"] = breaker
    infamy_table = balance.factions["treaties"]["break_infamy"]
    c = t["clauses"]
    amount = max(
        [int(infamy_table[k]) for k in ("nap", "alliance", "tribute", "peace") if c.get(k)] or [20]
    )
    add_infamy(world, breaker, fp(amount))
    other = next(p for p in t["parties"] if p != breaker)
    log_party(
        world,
        log,
        breaker,
        CRITICAL,
        f"You broke treaty #{tid} with {party_name(world, other)} (+{amount} Infamy)",
    )
    log_party(world, log, other, CRITICAL, f"{party_name(world, breaker)} BROKE treaty #{tid}")
    chronicle(
        world,
        tide,
        "treaty_broken",
        f"{party_name(world, breaker)} broke its treaty with {party_name(world, other)}",
        a=breaker,
        b=other,
    )


def expire_treaties(world: World, tide: int, log: EventLog) -> None:
    for tid, t in sorted(world.treaties.items()):
        if t["state"] == "active" and t.get("until") is not None and int(t["until"]) <= tide:
            t["state"] = "expired"
            a, b = t["parties"]
            log_party(world, log, a, RESULTS, f"Treaty #{tid} with {party_name(world, b)} expired")
            log_party(world, log, b, RESULTS, f"Treaty #{tid} with {party_name(world, a)} expired")
        elif t["state"] == "proposed" and tide - int(t["tide"]) > 10:
            t["state"] = "lapsed"
    # Forget old finished treaties.
    for tid in [
        k
        for k, t in world.treaties.items()
        if t["state"] in ("expired", "lapsed", "broken") and tide - int(t["tide"]) > 60
    ]:
        del world.treaties[tid]


def party_bank(world: World, party: int) -> tuple[Any, str]:
    fac = world.factions.get(party)
    if fac is not None:
        return fac, "treasury"
    return world.players[party], "bank_gold"


def pay_tributes(world: World, tide: int, log: EventLog) -> None:
    for tid, t in sorted(world.treaties.items()):
        if not _active(t, tide) or not t["clauses"].get("tribute"):
            continue
        tr = t["clauses"]["tribute"]
        payer = int(tr["payer"])
        payee = next(p for p in t["parties"] if p != payer)
        if int(t["signed_tide"]) + int(tr["tides"]) <= tide:
            continue
        src, sattr = party_bank(world, payer)
        dst, dattr = party_bank(world, payee)
        amount = min(int(tr["amount"]), getattr(src, sattr))
        setattr(src, sattr, getattr(src, sattr) - amount)
        setattr(dst, dattr, getattr(dst, dattr) + amount)
        if amount < int(tr["amount"]):
            log_party(
                world,
                log,
                payee,
                CRITICAL,
                f"{party_name(world, payer)} could not pay its full tribute (treaty #{tid})",
            )


# --- Infamy ----------------------------------------------------------------------------


def add_infamy(world: World, party: int, amount: int) -> None:
    for pid in party_members(world, party):
        world.players[pid].infamy += amount
    fac = world.factions.get(party)
    if fac is not None:
        fac.infamy += amount


def decay_infamy(world: World, balance: Any) -> None:
    rate = fp(balance.factions["infamy"]["decay"])
    for p in world.players.values():
        p.infamy = max(0, p.infamy - mul(p.infamy, rate))
    for f in world.factions.values():
        f.infamy = max(0, f.infamy - mul(f.infamy, rate))


def infamy_of(world: World, pid: int) -> int:
    p = world.players.get(pid)
    return p.infamy if p is not None else 0


# --- war and peace ---------------------------------------------------------------------


def declare_war(
    world: World,
    a: int,
    b: int,
    tide: int,
    log: EventLog,
    balance: Any = None,
    by_player: int | None = None,
) -> None:
    """Party a declares war on party b (and on b's mutual-defence allies' behalf, b's allies
    declare on a)."""
    if balance is not None:
        for t in treaties_between(world, a, b, tide):
            break_treaty(world, int(t["id"]), a, tide, log, balance)
    world.war_announcements.append({"a": a, "b": b, "tide": tide})
    for pid in party_members(world, a):
        p = world.players[pid]
        p.protected_until = min(p.protected_until, tide)
    name_a, name_b = party_name(world, a), party_name(world, b)
    log_party(
        world, log, a, RESULTS, f"You declared war on {name_b}. It takes effect at the next Tide."
    )
    log_party(
        world,
        log,
        b,
        CRITICAL,
        f"{name_a} has declared war on you! It takes effect at the next Tide.",
    )
    chronicle(world, tide, "war_declared", f"{name_a} declared war on {name_b}", a=a, b=b)
    # Protection contracts: attacking a protected captain drags in the protector.
    for t in [t for _, t in sorted(world.treaties.items()) if _active(t, tide)]:
        c = t["clauses"]
        if not c.get("protection") or b not in t["parties"]:
            continue
        protector = int(c["protection"]["protector"])
        if protector in (b, a):
            continue
        add_infamy(world, a, fp(30))
        if not parties_at_war(world, protector, a) and not _announced_parties(world, protector, a):
            world.war_announcements.append({"a": protector, "b": a, "tide": tide})
            log_party(
                world,
                log,
                protector,
                CRITICAL,
                f"{party_name(world, a)} attacked "
                f"{party_name(world, b)}, whom you protect: you are going to war.",
            )
            log_party(
                world,
                log,
                a,
                CRITICAL,
                f"{party_name(world, protector)} protects "
                f"{party_name(world, b)} and joins the war! (+30 Infamy)",
            )
    # Mutual defence.
    for ally in allies_of(world, b, tide, mutual_only=True):
        if ally == a or parties_at_war(world, ally, a) or _announced_parties(world, ally, a):
            continue
        world.war_announcements.append({"a": ally, "b": a, "tide": tide})
        log_party(
            world,
            log,
            ally,
            CRITICAL,
            f"Honouring your alliance with {name_b}, you are going to war with {name_a}.",
        )
        log_party(
            world, log, a, CRITICAL, f"{party_name(world, ally)} joins the war on {name_b}'s side!"
        )


def _announced_parties(world: World, pa: int, pb: int) -> bool:
    return any(war_key(x["a"], x["b"]) == war_key(pa, pb) for x in world.war_announcements)


def activate_wars(world: World, tide: int, log: EventLog) -> None:
    keep = []
    for x in world.war_announcements:
        if x["tide"] >= tide:
            keep.append(x)
            continue
        a, b = x["a"], x["b"]
        if not party_members(world, a) or not party_members(world, b):
            continue
        if not parties_at_war(world, a, b):
            world.wars[war_key(a, b)] = {"since": tide, "declared_by": a}
            log_party(world, log, a, CRITICAL, f"You are now at war with {party_name(world, b)}.")
            log_party(world, log, b, CRITICAL, f"You are now at war with {party_name(world, a)}.")
    world.war_announcements = keep


def offer_peace(world: World, a: int, b: int, tide: int, log: EventLog) -> bool:
    world.peace_offers[f"{a}:{b}"] = tide
    if f"{b}:{a}" in world.peace_offers:
        make_peace(world, a, b, tide, log)
        return True
    log_party(world, log, a, RESULTS, f"You offered peace to {party_name(world, b)}.")
    log_party(
        world, log, b, RESULTS, f"{party_name(world, a)} offers peace. Offer peace back to accept."
    )
    return False


def make_peace(world: World, a: int, b: int, tide: int, log: EventLog) -> None:
    world.wars.pop(war_key(a, b), None)
    world.peace_offers.pop(f"{a}:{b}", None)
    world.peace_offers.pop(f"{b}:{a}", None)
    for bid, battle in sorted(world.battles.items()):
        pa, pb = party_of(world, int(battle["a"])), party_of(world, int(battle["b"]))
        if {pa, pb} == {a, b}:
            for fid in battle["fleets_a"] + battle["fleets_b"]:
                f = world.fleets.get(fid)
                if f is not None:
                    f.battle = None
            del world.battles[bid]
    name_a, name_b = party_name(world, a), party_name(world, b)
    log_party(world, log, a, CRITICAL, f"Peace with {name_b}.")
    log_party(world, log, b, CRITICAL, f"Peace with {name_a}.")
    chronicle(world, tide, "peace", f"{name_a} and {name_b} made peace", a=a, b=b)


def end_wars_of(world: World, party: int) -> None:
    """Used when a party leaves the world (or a player leaves a faction)."""
    for key in [k for k in world.wars if party in (int(x) for x in k.split(":"))]:
        del world.wars[key]
    world.war_announcements = [x for x in world.war_announcements if party not in (x["a"], x["b"])]
    world.peace_offers = {
        k: v for k, v in world.peace_offers.items() if party not in (int(x) for x in k.split(":"))
    }
