"""The political record: how factions decide, for the Politics views.

Kept in ``World.politics``, newest last and capped at ``KEEP`` entries. Each entry has a
``tide``, a ``type`` and the parties involved:

- ``vote``: a decided Commonwealth proposal, with every member's ballot (yes, no, abstained
  or silent) and any remark they made, the share needed and whether it passed.
- ``decree``: a faction action taken directly, by a Monarch for a Kingdom or by an
  independent captain for themselves (declaring war, offering peace, treaties, taxes,
  expulsions, treasury grants).
- ``urge``: a vassal urging the Monarch to war, and ``answer``: the Monarch declining.
- ``member``: founding, joining, leaving and invitations.

Who may see what: a faction's votes, urges and answers are its own business; decrees and
membership changes are public (the world sees a declaration of war, a tax, an expulsion).
"""

from __future__ import annotations

from typing import Any

from tidewatch.fixed import Q
from tidewatch.model import World
from tidewatch.rules import diplomacy as dip

KEEP = 600
PRIVATE = ("vote", "urge", "answer")


def record(world: World, entry: dict[str, Any]) -> None:
    world.politics.append(entry)
    if len(world.politics) > KEEP:
        del world.politics[: len(world.politics) - KEEP]


def _name(world: World, pid: int) -> str:
    p = world.players.get(pid)
    return p.name if p else f"captain {pid}"


def describe(world: World, order: dict[str, Any], party: int | None = None) -> str:
    """A faction action in words ("declare war on the Kingdom of Kelmere")."""
    kind = order.get("type", "")
    if kind in ("declare_war", "offer_peace"):
        target = dip.party_name(world, dip.party_of(world, int(order["target"])))
        return f"declare war on {target}" if kind == "declare_war" else f"offer peace to {target}"
    if kind == "propose_treaty":
        to = dip.party_name(world, dip.party_of(world, int(order["to"])))
        c = order.get("clauses", {})
        terms = [k.replace("_", " ") for k in sorted(c) if c[k]]
        return f"offer {to} a treaty ({', '.join(terms) or 'no terms'})"
    if kind == "accept_treaty":
        t = world.treaties.get(int(order["treaty"]))
        other = [p for p in (t or {}).get("parties", []) if int(p) != party]
        names = " and ".join(dip.party_name(world, int(p)) for p in other)
        return f"accept the treaty with {names}" if names else "accept a treaty"
    if kind == "break_treaty":
        return f"break treaty #{order['treaty']}"
    if kind == "set_tax":
        return f"set the tax at {round(float(order['rate']) * 100)}%"
    if kind == "kick":
        return f"expel {_name(world, int(order['player']))}"
    if kind == "faction_transfer":
        return f"pay {order['amount']} gold from the treasury to {_name(world, int(order['to']))}"
    return kind.replace("_", " ")


def visible(world: World, entry: dict[str, Any], pid: int | None) -> bool:
    """Observers (pid None) see everything; a captain sees public entries and their own
    faction's (or their own) private ones."""
    if pid is None or entry["type"] not in PRIVATE:
        return True
    mine = dip.party_of(world, pid)
    return entry.get("party") == mine or entry.get("by") == pid


def roster(world: World) -> list[dict[str, Any]]:
    """Every faction and its members, NPC temperament included (observer view)."""
    out = []
    for _, fac in sorted(world.factions.items()):
        if fac.state == "dissolved":
            continue
        members = []
        for m in fac.members:
            p = world.players[m]
            npc = p.npc or {}
            traits = npc.get("traits", {})
            members.append(
                {
                    "id": m,
                    "name": p.name,
                    "npc": p.npc is not None,
                    "archetype": npc.get("archetype"),
                    "aggression": int(traits.get("aggression", 0)) * 100 // Q if p.npc else None,
                    "leader": fac.leader == m,
                    "islands": len(world.islands_of(m)),
                    "thinking": list(npc.get("memory", {}).get("last_reasons", [])),
                }
            )
        out.append(
            {
                "id": fac.id,
                "name": fac.name,
                "type": fac.type,
                "state": fac.state,
                "leader": fac.leader,
                "tax": fac.tax_rate * 100 // Q,
                "treasury": fac.treasury // Q,
                "founded": fac.founded_tide,
                "members": members,
                "enemies": [
                    {"party": e, "name": dip.party_name(world, e)}
                    for e in dip.enemy_parties(world, fac.id)
                ],
            }
        )
    return out


def open_votes(world: World, pid: int | None) -> list[dict[str, Any]]:
    """Proposals still being voted on, with the ballots so far."""
    out = []
    for prid, pr in sorted(world.proposals.items()):
        fac = world.factions.get(int(pr["faction"]))
        if fac is None:
            continue
        if pid is not None and dip.party_of(world, pid) != fac.id:
            continue
        out.append(ballot_entry(world, fac, prid, pr, None, None))
    return out


def ballot_entry(
    world: World,
    fac: Any,
    prid: int,
    pr: dict[str, Any],
    passed: bool | None,
    need: int | None,
) -> dict[str, Any]:
    votes = {int(k): int(v) for k, v in pr["votes"].items()}
    abstain = {int(k) for k in pr.get("abstain", {})}
    says = {int(k): str(v) for k, v in pr.get("says", {}).items()}
    ballots = []
    for m in fac.members:
        if m in votes:
            how = "yes" if votes[m] else "no"
        elif m in abstain:
            how = "abstain"
        else:
            how = "silent"
        ballots.append({"id": m, "name": _name(world, m), "vote": how, "say": says.get(m)})
    return {
        "tide": world.tide,
        "type": "vote",
        "proposal": prid,
        "party": fac.id,
        "faction": fac.name,
        "by": int(pr["by"]),
        "by_name": _name(world, int(pr["by"])),
        "kind": pr["kind"],
        "text": describe(world, pr["payload"], fac.id),
        "opened": int(pr["opens"]),
        "closes": int(pr["closes"]),
        "ballots": ballots,
        "yes": sum(1 for b in ballots if b["vote"] == "yes"),
        "no": sum(1 for b in ballots if b["vote"] == "no"),
        "need": need,
        "passed": passed,
    }
