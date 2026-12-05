"""Factions: founding, membership, governance, taxes, Faction Points and bonuses (docs/08).

M4 implements two faction types:

- **Kingdom:** the Monarch decides alone, and decisions take effect at the next Tide.
  Succession goes to the member with the most FP (a human, if any qualifies) when the
  Monarch is inactive for 7 Tides or leaves.
- **Commonwealth:** one member, one vote. Faction decisions are proposals open for 2 Tides,
  passing on a majority of votes cast (60% for war and for breaking treaties). It needs 3
  members within 10 Tides of founding. Half of its tax income is shared equally among
  members (the Commons Dividend).

Players outside any faction are independents: their own party in diplomacy.
"""

from __future__ import annotations

from typing import Any

from tidewatch.balance import Balance
from tidewatch.fixed import Q, fp, mul
from tidewatch.model import Faction, World
from tidewatch.rules import diplomacy as dip
from tidewatch.rules import politics
from tidewatch.rules.events import CRITICAL, ECONOMY, RESULTS, EventLog

# Decisions a faction makes collectively. Kingdoms: the Monarch acts directly.
FACTION_ACTIONS = (
    "declare_war",
    "offer_peace",
    "propose_treaty",
    "accept_treaty",
    "break_treaty",
    "set_tax",
    "kick",
    "faction_transfer",
)


def faction_of(world: World, pid: int) -> Faction | None:
    p = world.players.get(pid)
    if p is None or p.faction is None:
        return None
    f = world.factions.get(p.faction)
    return f if f is not None and f.state != "dissolved" else None


def type_cfg(balance: Balance, ftype: str) -> dict[str, Any]:
    return balance.factions["types"][ftype]


def bonus(world: World, balance: Balance, pid: int | None, key: str) -> int:
    """A faction-type bonus for a player, fixed-point (0 if none or not active)."""
    if pid is None:
        return 0
    f = faction_of(world, pid)
    if f is None or f.state != "active":
        return 0
    val = type_cfg(balance, f.type).get("bonuses", {}).get(key)
    return fp(val) if val is not None else 0


def can_act_for_party(world: World, pid: int) -> tuple[bool, str]:
    """May this player act for their party directly (or must they propose)?"""
    f = faction_of(world, pid)
    if f is None:
        return True, ""
    if f.state != "active":
        return False, f"{f.name} is still forming (it needs more members)"
    if f.type == "kingdom":
        if f.leader == pid:
            return True, ""
        return False, f"only the Monarch of {f.name} can do that"
    return False, f"{f.name} decides by vote: submit a 'propose' order"


# --- founding and membership -------------------------------------------------------------


def found(
    world: World, balance: Balance, pid: int, ftype: str, name: str, tide: int, log: EventLog
) -> Faction:
    cfg = type_cfg(balance, ftype)
    player = world.players[pid]
    player.bank_gold -= fp(cfg["founding_cost"])
    fac = Faction(
        id=world.new_id(),
        name=name,
        type=ftype,
        members=[pid],
        leader=pid if ftype == "kingdom" else None,
        founded_tide=tide,
        state="active" if int(cfg["min_founders"]) <= 1 else "forming",
    )
    world.factions[fac.id] = fac
    player.faction = fac.id
    player.fp = 0
    log.add(
        pid,
        CRITICAL,
        f"You founded the {ftype} of {name}"
        + (
            ""
            if fac.state == "active"
            else f"; it needs {cfg['min_founders']} members within "
            f"{cfg.get('forming_tides', 10)} Tides"
        ),
    )
    politics.record(
        world,
        {
            "tide": tide,
            "type": "member",
            "party": fac.id,
            "faction": fac.name,
            "by": pid,
            "by_name": player.name,
            "text": f"founded the {ftype} {name}",
        },
    )
    dip.chronicle(
        world,
        tide,
        "faction_founded",
        f"{player.name} founded the {ftype} {name}",
        a=pid,
        faction=fac.id,
    )
    return fac


def invite(world: World, fac: Faction, target: int, tide: int, log: EventLog) -> None:
    again = target in fac.invites
    fac.invites[target] = tide
    if again:
        return  # one notice per faction, not one per member who asks (run-004 F6)
    log.add(
        target,
        CRITICAL,
        f"You are invited to join {fac.name} ({fac.type}). "
        f"Accept with the order {{'type': 'join', 'faction': {fac.id}}}.",
        faction=fac.id,
    )


def join(world: World, balance: Balance, pid: int, fac: Faction, tide: int, log: EventLog) -> None:
    player = world.players[pid]
    # Treaties you signed as an independent end: your faction speaks for you now.
    for tid, t in sorted(world.treaties.items()):
        if pid in t["parties"] and t["state"] in ("active", "proposed"):
            t["state"] = "expired"
            log.add(pid, RESULTS, f"Treaty #{tid} ended: you now belong to {fac.name}")
    fac.invites.pop(pid, None)
    fac.members.append(pid)
    player.faction = fac.id
    player.fp = 0
    for m in fac.members:
        if m != pid:
            log.add(m, RESULTS, f"{player.name} joined {fac.name}")
    log.add(pid, CRITICAL, f"You joined {fac.name}")
    politics.record(
        world,
        {
            "tide": tide,
            "type": "member",
            "party": fac.id,
            "faction": fac.name,
            "by": pid,
            "by_name": player.name,
            "text": f"joined {fac.name}",
        },
    )
    cfg = type_cfg(balance, fac.type)
    if fac.state == "forming" and len(fac.members) >= int(cfg["min_founders"]):
        fac.state = "active"
        dip.log_party(world, log, fac.id, CRITICAL, f"{fac.name} is now established")
    _maybe_npc_defers(world, fac, log)


def leave(world: World, pid: int, tide: int, log: EventLog, kicked: bool = False) -> None:
    player = world.players[pid]
    fac = world.factions.get(player.faction) if player.faction is not None else None
    player.faction = None
    player.fp = 0
    player.left_faction_tide = tide
    if fac is None:
        return
    if pid in fac.members:
        fac.members.remove(pid)
    log.add(
        pid, CRITICAL, f"You were expelled from {fac.name}" if kicked else f"You left {fac.name}"
    )
    for m in fac.members:
        log.add(m, RESULTS, f"{player.name} {'was expelled from' if kicked else 'left'} {fac.name}")
    politics.record(
        world,
        {
            "tide": tide,
            "type": "member",
            "party": fac.id,
            "faction": fac.name,
            "by": pid,
            "by_name": player.name,
            "text": f"was expelled from {fac.name}" if kicked else f"left {fac.name}",
        },
    )
    if not fac.members:
        dissolve(world, fac, tide, log)
    elif fac.leader == pid:
        fac.leader = successor(world, fac)
        if fac.leader is not None:
            politics.record(
                world,
                {
                    "tide": tide,
                    "type": "member",
                    "party": fac.id,
                    "faction": fac.name,
                    "by": fac.leader,
                    "by_name": world.players[fac.leader].name,
                    "text": f"became Monarch of {fac.name}",
                },
            )
            dip.log_party(
                world,
                log,
                fac.id,
                CRITICAL,
                f"{world.players[fac.leader].name} is the new Monarch of {fac.name}",
            )


def dissolve(world: World, fac: Faction, tide: int, log: EventLog) -> None:
    fac.state = "dissolved"
    for m in list(fac.members):
        world.players[m].faction = None
    # Split what's left of the treasury among the last members.
    if fac.members and fac.treasury > 0:
        share = fac.treasury // len(fac.members)
        for m in fac.members:
            world.players[m].bank_gold += share
    fac.treasury = 0
    fac.members = []
    dip.end_wars_of(world, fac.id)
    for t in world.treaties.values():
        if fac.id in t["parties"] and t["state"] in ("active", "proposed"):
            t["state"] = "expired"
    dip.chronicle(world, tide, "faction_dissolved", f"{fac.name} dissolved", faction=fac.id)


def successor(world: World, fac: Faction) -> int | None:
    """Top-FP member; NPC Captains always defer to a human (docs/10 10.0)."""
    members = [m for m in fac.members if world.players[m].state == "active"]
    if not members:
        return None
    humans = [m for m in members if world.players[m].kind != "npc"]
    pool = humans or members
    return max(pool, key=lambda m: (world.players[m].fp, -m))


def _maybe_npc_defers(world: World, fac: Faction, log: EventLog, need_fp: int = 50 * Q) -> None:
    """An NPC Monarch steps aside for a human member who qualifies (enough FP)."""
    if fac.type != "kingdom" or fac.leader is None:
        return
    leader = world.players[fac.leader]
    if leader.kind != "npc":
        return
    humans = [
        m
        for m in fac.members
        if world.players[m].kind != "npc"
        and world.players[m].state == "active"
        and world.players[m].fp >= need_fp
    ]
    if humans:
        best = max(humans, key=lambda m: (world.players[m].fp, -m))
        fac.leader = best
        dip.log_party(
            world,
            log,
            fac.id,
            CRITICAL,
            f"{leader.name} steps aside: "
            f"{world.players[best].name} is the new Monarch of {fac.name}",
        )


# --- governance (Tide phase 2) ------------------------------------------------------------


def open_proposal(
    world: World,
    balance: Balance,
    fac: Faction,
    pid: int,
    kind: str,
    payload: dict[str, Any],
    tide: int,
    log: EventLog,
    say: str | None = None,
) -> int:
    # The same motion already on the table: second it instead of opening another. (NPCs
    # plan at once, and fifteen members each proposed the same treaty: seed 5.)
    for prid, pr in sorted(world.proposals.items()):
        if int(pr["faction"]) == fac.id and pr["kind"] == kind and pr["payload"] == payload:
            vote(world, pid, prid, True, say)
            return prid
    pid_ = world.new_id()
    cfg = type_cfg(balance, fac.type)
    world.proposals[pid_] = {
        "id": pid_,
        "faction": fac.id,
        "kind": kind,
        "payload": payload,
        "by": pid,
        "opens": tide,
        "closes": tide + int(cfg.get("vote_tides", 2)),
        "votes": {str(pid): 1},
        "says": {str(pid): say} if say else {},
    }
    dip.log_party(
        world,
        log,
        fac.id,
        CRITICAL,
        f"Proposal #{pid_} by {world.players[pid].name}: {kind} {payload}. "
        f"Vote by Tide {world.proposals[pid_]['closes']}.",
    )
    return pid_


def vote(world: World, pid: int, proposal: int, yes: bool | None, say: str | None = None) -> None:
    """Cast (or change) a ballot; yes=None abstains, on the record."""
    pr = world.proposals[proposal]
    pr["votes"].pop(str(pid), None)
    pr.setdefault("abstain", {}).pop(str(pid), None)
    if yes is None:
        pr["abstain"][str(pid)] = 1
    else:
        pr["votes"][str(pid)] = 1 if yes else 0
    if say:
        pr.setdefault("says", {})[str(pid)] = say


def resolve_proposals(
    world: World, balance: Balance, tide: int, log: EventLog, execute: Any
) -> None:
    for prid, pr in sorted(world.proposals.items()):
        if int(pr["closes"]) > tide:
            continue
        del world.proposals[prid]
        fac = world.factions.get(int(pr["faction"]))
        if fac is None or fac.state != "active":
            continue
        votes = {int(k): int(v) for k, v in pr["votes"].items() if int(k) in fac.members}
        yes, total = sum(votes.values()), len(votes)
        cfg = type_cfg(balance, fac.type)
        if pr["kind"] in ("declare_war", "break_treaty"):
            passed = total > 0 and yes * Q >= fp(cfg["war_majority"]) * total
        else:
            passed = total > 0 and yes * Q > fp(cfg["majority"]) * total
        verdict = "PASSED" if passed else "failed"
        need = int(
            cfg["war_majority" if pr["kind"] in ("declare_war", "break_treaty") else "majority"]
            * 100
        )
        entry = politics.ballot_entry(world, fac, prid, pr, passed, need)
        entry["tide"] = tide
        politics.record(world, entry)
        dip.log_party(
            world,
            log,
            fac.id,
            CRITICAL,
            f"Proposal #{prid} ({pr['kind']}) {verdict}: {yes} of {total} votes in favour",
        )
        if passed:
            execute(fac, int(pr["by"]), pr["kind"], pr["payload"])


def governance(world: World, balance: Balance, tide: int, log: EventLog) -> None:
    """Succession, forming deadlines, invite expiry."""
    for _, fac in sorted(world.factions.items()):
        if fac.state == "dissolved":
            continue
        fac.members = [m for m in fac.members if world.players[m].state not in ("departed",)]
        cfg = type_cfg(balance, fac.type)
        if fac.state == "forming" and tide - fac.founded_tide > int(cfg.get("forming_tides", 10)):
            founder = fac.members[0] if fac.members else None
            if founder is not None:
                world.players[founder].bank_gold += fp(cfg["founding_cost"])
                log.add(
                    founder,
                    CRITICAL,
                    f"{fac.name} never found enough members and is "
                    "dissolved; the founding cost is refunded",
                )
            dissolve(world, fac, tide, log)
            continue
        if not fac.members:
            dissolve(world, fac, tide, log)
            continue
        if fac.type == "kingdom":
            leader = world.players.get(fac.leader) if fac.leader is not None else None
            inactive = int(balance.factions["succession_inactive_tides"])
            if (
                leader is None
                or fac.leader not in fac.members
                or leader.state != "active"
                or (leader.kind != "npc" and tide - leader.last_active_tide > inactive)
            ):
                new = successor(world, fac)
                if new != fac.leader and new is not None:
                    fac.leader = new
                    dip.log_party(
                        world,
                        log,
                        fac.id,
                        CRITICAL,
                        f"{world.players[new].name} is the new Monarch of {fac.name}",
                    )
            else:
                _maybe_npc_defers(world, fac, log, fp(balance.factions["npc_defer_fp"]))
        fac.invites = {p: t for p, t in fac.invites.items() if tide - t <= 10}


# --- taxes, dividends and FP (Tide phase 11) -------------------------------------------


def collect_taxes(
    world: World, balance: Balance, commerce: dict[int, int], tide: int, log: EventLog
) -> None:
    """Tax each member's commerce income (from island treasuries) into the faction."""
    per_gold = fp(balance.factions["fp"]["per_tax_gold"])
    for _, fac in sorted(world.factions.items()):
        if fac.state != "active" or fac.tax_rate <= 0:
            continue
        income = 0
        for m in fac.members:
            for isl in world.islands_of(m):
                due = mul(commerce.get(isl.id, 0), fac.tax_rate)
                paid = min(due, isl.treasury)
                isl.treasury -= paid
                income += paid
                world.players[m].fp += mul(paid, per_gold)
        fac.treasury += income
        if fac.type == "commonwealth" and income > 0:
            share = mul(income, fp(type_cfg(balance, fac.type)["commons_dividend"]))
            active = [m for m in fac.members if world.players[m].state == "active"]
            if active:
                each = share // len(active)
                for m in active:
                    world.players[m].bank_gold += each
                fac.treasury -= each * len(active)


def treasury_costs(world: World, balance: Balance, log: EventLog) -> dict[int, int]:
    """Administration upkeep and a holding fee on big treasuries: a real gold sink."""
    tc = balance.factions["treasury"]
    spent: dict[int, int] = {}
    for fid, fac in sorted(world.factions.items()):
        if fac.state != "active":
            continue
        due = len(fac.members) * fp(tc["upkeep_per_member"])
        over = fac.treasury - fp(tc["holding_threshold"])
        if over > 0:
            due += mul(over, fp(tc["holding_fee"]))
        paid = min(due, fac.treasury)
        fac.treasury -= paid
        spent[fid] = paid
    return spent


def favor(world: World, balance: Balance, pid: int, fp_spent: int, log: EventLog) -> int:
    """Cash in FP for treasury gold (a minimal Favor Shop). Returns gold paid."""
    tc = balance.factions["treasury"]
    fac = faction_of(world, pid)
    player = world.players[pid]
    if fac is None:
        return 0
    cap = mul(fac.treasury, fp(tc["favor_max_share"]))
    fp_spent = min(fp_spent, player.fp)
    gold = min(mul(fp_spent, fp(tc["favor_gold_per_fp"])), cap)
    if gold <= 0:
        return 0
    used = gold * Q // fp(tc["favor_gold_per_fp"])
    player.fp -= used
    fac.treasury -= gold
    player.bank_gold += gold
    log.add(pid, ECONOMY, f"Cashed in {used / Q:.0f} FP for {gold / Q:.0f} gold from {fac.name}")
    return gold


def decay_fp(world: World, balance: Balance) -> None:
    rate = fp(balance.factions["fp"]["decay"])
    for p in world.players.values():
        p.fp = max(0, p.fp - mul(p.fp, rate))


def award_fp(world: World, pid: int, amount: int) -> None:
    p = world.players.get(pid)
    if p is not None and faction_of(world, pid) is not None:
        p.fp += amount


def tax_happiness(world: World, balance: Balance, pid: int | None) -> int:
    """Happiness change from faction taxes and type (whole points)."""
    if pid is None:
        return 0
    f = faction_of(world, pid)
    if f is None or f.state != "active":
        return 0
    free = fp(balance.factions["tax_free_rate"])
    step = fp(balance.factions["tax_happiness_step"])
    penalty = max(0, (f.tax_rate - free) // step) if f.tax_rate > free else 0
    return bonus(world, balance, pid, "member_happiness") // Q - penalty


def notify(world: World, log: EventLog, pid: int, text: str) -> None:
    log.add(pid, ECONOMY, text)
