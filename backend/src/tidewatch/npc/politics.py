"""NPC Captain politics (M4): factions, votes, treaties, Opinion and messages.

- **Opinion** (-100..+100) is each NPC's memory of every party it deals with. It falls
  when they declare war on the NPC or break a treaty with it, and drifts up while at peace
  under treaties. It drifts back toward 0 by 2% per Tide (docs/10 10.0).
- **Monarchs** set taxes, invite nearby independents (humans included) and act for the
  Kingdom. **Commonwealth** NPCs propose peace and vote on proposals by personality.
- **Diplomats** (and to a lesser degree everyone) offer non-aggression pacts and alliances
  to neighbours they like, and answer treaty offers by Opinion.
- NPCs speak through short canned messages chosen by situation and personality.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from tidewatch.fixed import fp, mul
from tidewatch.hexgrid import distance
from tidewatch.model import World
from tidewatch.rng import Rng
from tidewatch.rules import diplomacy as dip
from tidewatch.rules.factions import can_act_for_party, faction_of

if TYPE_CHECKING:
    from tidewatch.npc.planner import Npc

MESSAGES = {
    "war_declared_on_me": {
        "warlord": "You've chosen the wrong captain to cross. My guns will answer.",
        "corsair": "Ha! War suits me. Watch your merchants.",
        "diplomat": "This is a grave mistake. My door stays open for peace.",
        "default": "We will defend what is ours. You'll regret this, Captain.",
    },
    "invite": {"default": "Our banner would fly well over your harbour. Join us?"},
    "treaty_offer": {
        "diplomat": "Neighbours should be friends. Shall we put it in writing?",
        "default": "A proposal, Captain. Read it and answer by your next Tide.",
    },
    "treaty_accepted": {"default": "Agreed. May the tides favour us both."},
    "treaty_rejected": {"default": "We must decline. Perhaps another time."},
    "peace_offer": {"default": "Enough blood in the water. Let us make peace."},
}


def say(world: World, frm: int, to_party: int, key: str, archetype: str) -> None:
    table = MESSAGES[key]
    text = table.get(archetype, table["default"])
    for m in dip.party_members(world, to_party)[:3]:
        world.messages.append({"tide": world.tide, "from": frm, "to": m, "text": text})


# --- Opinion ---------------------------------------------------------------------------


def opinions(n: Npc) -> dict[str, int]:
    return n.memory.setdefault("opinion", {})


def opinion_of(n: Npc, party: int) -> int:
    return int(opinions(n).get(str(party), 0))


def update_opinions(n: Npc) -> None:
    w = n.world
    mine = dip.party_of(w, n.pid)
    ops = opinions(n)
    for key in list(ops):
        v = int(ops[key])
        ops[key] = v - mul(v, fp(0.02)) if abs(v) > 2 else 0
    for c in w.chronicle:
        if int(c.get("tide", -1)) != w.tide:
            continue
        if c.get("kind") in ("war_declared", "treaty_broken") and c.get("b") == mine:
            k = str(c["a"])
            ops[k] = max(-100, int(ops.get(k, 0)) - (30 if c["kind"] == "war_declared" else 40))
            if c["kind"] == "war_declared":
                say(w, n.pid, int(c["a"]), "war_declared_on_me", n.archetype)
    for e in dip.enemy_parties(w, mine):
        ops[str(e)] = max(-100, int(ops.get(str(e), 0)) - 3)
    for _, t in sorted(w.treaties.items()):
        if t["state"] == "active" and mine in t["parties"]:
            other = next(p for p in t["parties"] if p != mine)
            gain = 3 if t["clauses"].get("alliance") else 1
            ops[str(other)] = min(100, int(ops.get(str(other), 0)) + gain)
    n.memory["opinion"] = {k: v for k, v in ops.items() if v}


# --- planning --------------------------------------------------------------------------


def plan_politics(n: Npc) -> None:
    w = n.world
    rng = Rng(w.seed, w.tide, "npc-politics", n.pid)
    update_opinions(n)
    mine = dip.party_of(w, n.pid)
    fac = faction_of(w, n.pid)
    acts, _ = can_act_for_party(w, n.pid)

    _answer_invites(n, fac)
    if fac is not None:
        _faction_duties(n, fac, acts, rng)
    if acts:
        _answer_treaties(n, mine)
        _offer_treaties(n, mine, rng)


def _answer_invites(n: Npc, fac: Any) -> None:
    if fac is not None:
        return
    w = n.world
    for _, f in sorted(w.factions.items()):
        if n.pid not in f.invites or f.state == "dissolved":
            continue
        loyal = n.traits.get("loyalty", 500)
        if (
            opinion_of(n, f.id) >= 0
            and (loyal >= fp(0.3) or n.archetype == "builder")
            and n.submit({"type": "join", "faction": f.id}, f"join {f.name}")
        ):
            return


def _faction_duties(n: Npc, fac: Any, acts: bool, rng: Rng) -> None:
    w = n.world
    grant = _grant(n, fac)
    if fac.type == "kingdom" and fac.leader == n.pid:
        if grant is not None:
            n.submit(grant, "grant treasury gold to a member in need")
        if fac.tax_rate == 0:
            rate = 0.15 + (0.10 if n.archetype == "warlord" else 0.0)
            n.submit({"type": "set_tax", "rate": rate}, "set the Kingdom's tax")
        _recruit(n, fac, rng)
    elif fac.type == "commonwealth":
        if fac.state == "active":
            _recruit(n, fac, rng)
        for prid, pr in sorted(w.proposals.items()):
            if int(pr["faction"]) != fac.id or str(n.pid) in pr["votes"]:
                continue
            if str(n.pid) in pr.get("abstain", {}):
                continue
            yes, say = _vote(n, pr)
            how = "abstain" if yes is None else ("vote yes" if yes else "vote no")
            vote: dict[str, Any] = {"type": "vote", "proposal": prid, "yes": yes}
            if say:
                vote["say"] = say
            n.submit(vote, f"{how} on #{prid}: {say}" if say else f"{how} on #{prid}")
        # Treaties offered to the Commonwealth need a vote to accept.
        mine_party = dip.party_of(w, n.pid)
        for tid, t in sorted(w.treaties.items()):
            if t["state"] != "proposed" or mine_party not in t["parties"]:
                continue
            if int(t["proposed_by"]) == mine_party:
                continue
            already = any(
                int(p["faction"]) == fac.id
                and p["kind"] == "accept_treaty"
                and int(p["payload"].get("treaty", -1)) == tid
                for p in w.proposals.values()
            )
            if not already and opinion_of(n, int(t["proposed_by"])) >= -20:
                n.submit(
                    {
                        "type": "propose",
                        "action": {"type": "accept_treaty", "treaty": tid},
                        "say": "Peace is good for trade.",
                    },
                    f"propose accepting treaty #{tid}",
                )
                break
        if fac.state == "active" and fac.tax_rate == 0:
            n.submit(
                {
                    "type": "propose",
                    "action": {"type": "set_tax", "rate": 0.1},
                    "say": "A modest tax, for a treasury that can help us.",
                },
                "propose a modest tax",
            )
        pending_grant = any(
            int(p["faction"]) == fac.id and p["kind"] == "faction_transfer"
            for p in w.proposals.values()
        )
        if grant is not None and not pending_grant and rng.chance(fp(0.3)):
            say = f"{w.players[int(grant['to'])].name} needs it more than the treasury."
            n.submit(
                {"type": "propose", "action": grant, "say": say},
                "propose a grant to a member",
            )
        # Propose peace in long wars.
        mine = dip.party_of(w, n.pid)
        for e in dip.enemy_parties(w, mine):
            war = w.wars.get(dip.war_key(mine, e), {})
            age = w.tide - int(war.get("since", w.tide))
            pending = any(
                int(p["faction"]) == fac.id and p["kind"] == "offer_peace"
                for p in w.proposals.values()
            )
            if age > 8 and not pending and rng.chance(fp(0.3)):
                n.submit(
                    {
                        "type": "propose",
                        "action": {"type": "offer_peace", "target": e},
                        "say": f"This war has run {age} Tides. Enough.",
                    },
                    "propose peace",
                )


def _grant(n: Npc, fac: Any) -> dict[str, Any] | None:
    """Treasury gold above a reserve goes to the poorest active member."""
    w = n.world
    tc = n.balance.factions["treasury"]
    surplus = fac.treasury - fp(tc["npc_grant_above"])
    if surplus <= 0:
        return None
    members = [m for m in fac.members if w.players[m].state == "active"]
    if not members:
        return None
    poorest = min(members, key=lambda m: (w.players[m].bank_gold, m))
    amount = min(surplus, fp(tc["npc_grant_max"])) // 1000
    if amount <= 0:
        return None
    return {"type": "faction_transfer", "to": poorest, "amount": amount}


def _vote(n: Npc, pr: dict[str, Any]) -> tuple[bool | None, str]:
    """Yes, no, or None to abstain, and the remark that goes on the record."""
    kind = pr["kind"]
    aggression = n.traits.get("aggression", 500)
    if kind == "declare_war":
        if n.archetype in ("warlord", "corsair"):
            return True, "War is our trade."
        if aggression > fp(0.6):
            return True, "They have it coming."
        from tidewatch.npc.estimates import party_power
        from tidewatch.npc.military import party_war_power

        cfg = n.balance.npc["war"]
        target = int(pr["payload"].get("target") or 0)
        if not target or opinion_of(n, target) > int(cfg["dove_friendly_opinion"]):
            return False, "They are our friends."
        if aggression < fp(cfg["easy_war_aggression"]):
            return False, "No war while I have a vote."
        if party_war_power(n) > mul(party_power(n, target), fp(cfg["easy_war_odds"])):
            return True, "We can't lose this one."
        return None, "Not my quarrel."
    if kind == "break_treaty":
        if aggression > fp(0.7):
            return True, "Paper never stopped a cannon."
        return False, "Our word is worth more."
    if kind == "kick":
        return False, "We don't turn on our own."
    if kind in ("propose_treaty", "accept_treaty"):
        target = pr["payload"].get("to") or 0
        if not target:
            return True, "Peace is good for trade."
        if opinion_of(n, dip.party_of(n.world, int(target))) >= -10:
            return True, "We can deal with them."
        return False, "I don't trust them."
    if kind == "offer_peace":
        return True, "Enough blood in the water."
    if kind == "set_tax":
        return True, "The treasury needs it."
    if kind == "faction_transfer":
        return True, "We look after our own."
    return True, ""


def _recruit(n: Npc, fac: Any, rng: Rng) -> None:
    """Invite one nearby independent now and then; humans first (docs/11 11.1)."""
    w = n.world
    if not rng.chance(fp(0.25)):
        return
    invited = n.memory.setdefault("invited", [])
    cands = []
    for pid, p in sorted(w.players.items()):
        if (
            p.faction is not None
            or p.state != "active"
            or pid in invited
            or pid in fac.invites
            or pid == n.pid
        ):
            continue
        ph = w.islands.get(p.home_island) if p.home_island else None
        if ph is None or ph.owner != pid or distance(ph.hex, n.home.hex) > 12:
            continue
        if dip.at_war(w, n.pid, pid):
            continue
        cands.append((0 if p.kind != "npc" else 1, distance(ph.hex, n.home.hex), pid))
    if not cands:
        return
    _, _, target = min(cands)
    if n.submit({"type": "invite", "player": target}, f"invite {w.players[target].name}"):
        invited.append(target)
        say(w, n.pid, target, "invite", n.archetype)


def _answer_treaties(n: Npc, mine: int) -> None:
    w = n.world
    for tid, t in sorted(w.treaties.items()):
        if t["state"] != "proposed" or mine not in t["parties"] or int(t["proposed_by"]) == mine:
            continue
        other = int(t["proposed_by"])
        c = t["clauses"]
        op = opinion_of(n, other)
        ok = True
        if c.get("alliance"):
            ok = op >= 10 or (n.archetype == "diplomat" and op >= 0)
        elif c.get("nap"):
            ok = op >= -20
        if c.get("tribute") and int(c["tribute"]["payer"]) == mine:
            ok = ok and c.get("peace") and op < -30  # only pay to end a losing war
        if c.get("protection") and int(c["protection"]["protector"]) == mine:
            ok = ok and c.get("tribute") is not None
        if c.get("peace"):
            ok = True if not c.get("tribute") or int(c["tribute"]["payer"]) != mine else ok
        if ok:
            n.submit({"type": "accept_treaty", "treaty": tid}, f"accept treaty #{tid}")
            say(w, n.pid, other, "treaty_accepted", n.archetype)
        elif not n.memory.get(f"rejected_{tid}"):
            n.memory[f"rejected_{tid}"] = 1
            say(w, n.pid, other, "treaty_rejected", n.archetype)


def _offer_treaties(n: Npc, mine: int, rng: Rng) -> None:
    w = n.world
    chance = fp(0.15) if n.archetype == "diplomat" else fp(0.02)
    if not rng.chance(chance):
        return
    proposed = {
        frozenset(t["parties"]) for t in w.treaties.values() if t["state"] in ("proposed", "active")
    }
    best = None
    for pid, p in sorted(w.players.items()):
        if p.state != "active" or not p.home_island:
            continue
        party = dip.party_of(w, pid)
        if party == mine or frozenset({party, mine}) in proposed:
            continue
        if dip.parties_at_war(w, party, mine):
            continue
        ph = w.islands.get(p.home_island)
        if ph is None or distance(ph.hex, n.home.hex) > 12:
            continue
        op = opinion_of(n, party)
        score = (op, -distance(ph.hex, n.home.hex), -party)
        if best is None or score > best[0]:
            best = (score, party, op)
    if best is None:
        return
    _, party, op = best
    clauses: dict[str, Any] = (
        {"alliance": True, "mutual_defense": True} if op >= 30 else {"nap": 30}
    )
    if n.submit(
        {"type": "propose_treaty", "to": party, "clauses": clauses},
        f"offer a treaty to {dip.party_name(w, party)}",
    ):
        say(w, n.pid, party, "treaty_offer", n.archetype)
