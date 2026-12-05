"""Factions, governance, taxes, FP, party diplomacy and treaties (docs/08)."""

from __future__ import annotations

from test_combat import _fleet, _sea, _submit
from test_raids import _home

from tidewatch.balance import Balance
from tidewatch.engine.tide import run_tide
from tidewatch.fixed import Q, fp
from tidewatch.model import World
from tidewatch.rules import combat, diplomacy, factions
from tidewatch.rules import orders as ords
from tidewatch.rules.raids import defence_strength
from tidewatch.worldgen import generate_world


def _w(balance: Balance, n: int = 4) -> tuple[World, list[int]]:
    w = generate_world(13, balance, players=n, npcs=0)
    pids = sorted(w.players)
    for pid in pids:
        w.players[pid].protected_until = 0
        w.players[pid].bank_gold = fp(3000)
    return w, pids


def _fid(w: World, pid: int) -> int:
    fid = w.players[pid].faction
    assert fid is not None
    return fid


def _kingdom(w: World, balance: Balance, monarch: int, members: list[int]) -> int:
    _submit(
        w, balance, monarch, {"type": "found_faction", "faction_type": "kingdom", "name": "Rook"}
    )
    run_tide(w, balance)
    fid = _fid(w, monarch)
    assert fid is not None
    for m in members:
        _submit(w, balance, monarch, {"type": "invite", "player": m})
    run_tide(w, balance)
    for m in members:
        _submit(w, balance, m, {"type": "join", "faction": fid})
    run_tide(w, balance)
    return fid


def test_found_kingdom_costs_gold_and_monarch_rules(balance: Balance) -> None:
    w, (a, b, c, _d) = _w(balance)
    fid = _kingdom(w, balance, a, [b])
    fac = w.factions[fid]
    assert fac.type == "kingdom" and fac.state == "active" and fac.leader == a
    assert w.players[a].bank_gold <= fp(1000)
    assert set(fac.members) == {a, b}
    # Only the Monarch may declare war for the Kingdom.
    errs = ords.validate(w, balance, b, {"type": "declare_war", "target": c})
    assert any("Monarch" in e for e in errs)
    _submit(w, balance, a, {"type": "declare_war", "target": c})
    run_tide(w, balance)
    run_tide(w, balance)
    assert diplomacy.at_war(w, b, c)  # members share the Kingdom's wars
    assert diplomacy.hostile(w, b, c) and not diplomacy.hostile(w, a, b)


def test_joining_needs_an_invite(balance: Balance) -> None:
    w, (a, b, _c, _d) = _w(balance)
    _submit(w, balance, a, {"type": "found_faction", "faction_type": "kingdom", "name": "Rook"})
    run_tide(w, balance)
    fid = _fid(w, a)
    errs = ords.validate(w, balance, b, {"type": "join", "faction": fid})
    assert any("invitation" in e for e in errs)


def test_commonwealth_forms_with_three_and_votes(balance: Balance) -> None:
    w, (a, b, c, d) = _w(balance)
    _submit(w, balance, a, {"type": "found_faction", "faction_type": "commonwealth", "name": "Fen"})
    run_tide(w, balance)
    fid = _fid(w, a)
    assert w.factions[fid].state == "forming"
    for m in (b, c):
        _submit(w, balance, a, {"type": "invite", "player": m})
    errs = ords.validate(w, balance, a, {"type": "declare_war", "target": d})
    assert any("forming" in e for e in errs)
    run_tide(w, balance)
    for m in (b, c):
        _submit(w, balance, m, {"type": "join", "faction": fid})
    run_tide(w, balance)
    assert w.factions[fid].state == "active"
    # War needs a proposal with 60%.
    errs = ords.validate(w, balance, a, {"type": "declare_war", "target": d})
    assert any("vote" in e for e in errs)
    _submit(w, balance, a, {"type": "propose", "action": {"type": "declare_war", "target": d}})
    run_tide(w, balance)
    prop = next(iter(w.proposals))
    _submit(w, balance, b, {"type": "vote", "proposal": prop, "yes": True})
    _submit(w, balance, c, {"type": "vote", "proposal": prop, "yes": False})
    run_tide(w, balance)  # 2 of 3 = 67% >= 60%
    run_tide(w, balance)
    run_tide(w, balance)
    assert diplomacy.at_war(w, c, d)


def test_commonwealth_dissolves_if_it_never_forms(balance: Balance) -> None:
    w, (a, *_rest) = _w(balance)
    _submit(w, balance, a, {"type": "found_faction", "faction_type": "commonwealth", "name": "Fen"})
    run_tide(w, balance)
    bank = w.players[a].bank_gold
    for _ in range(12):
        run_tide(w, balance)
    assert w.players[a].faction is None
    assert w.players[a].bank_gold > bank  # refunded


def test_taxes_fp_and_kingdom_bonuses(balance: Balance) -> None:
    w, (a, b, _c, _d) = _w(balance)
    fid = _kingdom(w, balance, a, [b])
    _submit(w, balance, a, {"type": "set_tax", "rate": 0.2})
    run_tide(w, balance)
    treasury = w.factions[fid].treasury
    run_tide(w, balance)
    assert w.factions[fid].treasury > treasury
    assert w.players[b].fp > 0
    fp_b = w.players[b].fp
    w.factions[fid].tax_rate = 0
    run_tide(w, balance)
    assert w.players[b].fp < fp_b  # decays
    assert combat.faction_fire_mod(w, balance, b) == fp(1.15)
    home = _home(w, b)
    home.soldiers, home.pop = 10, 0
    assert (
        defence_strength(home, balance, w)
        == fp(12.5) * (Q + balance.terrain_defense[home.terrain]) // Q
    )


def test_commonwealth_dividend_and_production_bonus(balance: Balance) -> None:
    w, (a, b, c, _d) = _w(balance)
    _submit(w, balance, a, {"type": "found_faction", "faction_type": "commonwealth", "name": "Fen"})
    run_tide(w, balance)
    fid = _fid(w, a)
    for m in (b, c):
        _submit(w, balance, a, {"type": "invite", "player": m})
    run_tide(w, balance)
    for m in (b, c):
        _submit(w, balance, m, {"type": "join", "faction": fid})
    run_tide(w, balance)
    w.factions[fid].tax_rate = fp(0.2)
    banks = {m: w.players[m].bank_gold for m in (a, b, c)}
    run_tide(w, balance)
    assert all(w.players[m].bank_gold > banks[m] for m in (a, b, c))
    assert factions.bonus(w, balance, a, "production") == fp(0.15)


def test_monarch_succession_prefers_humans(balance: Balance) -> None:
    w = generate_world(13, balance, players=1, npcs=2)
    human = next(p.id for p in w.players.values() if p.kind == "test")
    npc1, npc2 = sorted(p.id for p in w.players.values() if p.kind == "npc")
    w.players[npc1].bank_gold = fp(3000)
    _submit(w, balance, npc1, {"type": "found_faction", "faction_type": "kingdom", "name": "Gull"})
    w.players[npc1].npc = None  # keep the NPC planner out of this test
    w.players[npc1].kind = "npc"
    run_tide(w, balance)
    fid = _fid(w, npc1)
    w.factions[fid].invites[human] = w.tide
    _submit(w, balance, human, {"type": "join", "faction": fid})
    run_tide(w, balance)
    assert w.factions[fid].leader == npc1  # joining alone isn't enough
    w.players[human].fp = fp(150)  # earned through taxes, battles and defence
    run_tide(w, balance)
    assert w.factions[fid].leader == human  # the NPC Monarch steps aside
    del npc2


def test_nap_treaty_and_breaking_it_costs_infamy(balance: Balance) -> None:
    w, (a, b, _c, _d) = _w(balance)
    _submit(w, balance, a, {"type": "propose_treaty", "to": b, "clauses": {"nap": 20}})
    run_tide(w, balance)
    tid = next(iter(w.treaties))
    _submit(w, balance, b, {"type": "accept_treaty", "treaty": tid})
    run_tide(w, balance)
    assert diplomacy.has_nap(w, a, b, w.tide)
    _submit(w, balance, a, {"type": "declare_war", "target": b})
    run_tide(w, balance)
    assert w.treaties[tid]["state"] == "broken"
    assert w.players[a].infamy >= fp(25)


def test_alliance_mutual_defence(balance: Balance) -> None:
    w, (a, b, c, _d) = _w(balance)
    _submit(
        w,
        balance,
        a,
        {"type": "propose_treaty", "to": b, "clauses": {"alliance": True, "mutual_defense": True}},
    )
    run_tide(w, balance)
    tid = next(iter(w.treaties))
    _submit(w, balance, b, {"type": "accept_treaty", "treaty": tid})
    run_tide(w, balance)
    _submit(w, balance, c, {"type": "declare_war", "target": a})
    run_tide(w, balance)
    run_tide(w, balance)
    assert diplomacy.at_war(w, c, a) and diplomacy.at_war(w, c, b)


def test_tribute_and_peace_treaty(balance: Balance) -> None:
    w, (a, b, _c, _d) = _w(balance)
    w.wars[diplomacy.war_key(a, b)] = {"since": 0, "declared_by": a}
    _submit(
        w,
        balance,
        b,
        {
            "type": "propose_treaty",
            "to": a,
            "clauses": {"peace": True, "tribute": {"amount": 10, "payer": "me", "tides": 5}},
        },
    )
    run_tide(w, balance)
    tid = next(iter(w.treaties))
    bank_a, bank_b = w.players[a].bank_gold, w.players[b].bank_gold
    _submit(w, balance, a, {"type": "accept_treaty", "treaty": tid})
    run_tide(w, balance)
    assert not diplomacy.at_war(w, a, b)
    assert w.players[a].bank_gold >= bank_a + fp(10)
    assert w.players[b].bank_gold <= bank_b - fp(10)


def test_allies_do_not_fight_and_faction_mates_never_fight(balance: Balance) -> None:
    w, (a, b, _c, _d) = _w(balance)
    fid = _kingdom(w, balance, a, [b])
    h = _sea(w)
    fa = _fleet(w, balance, a, h, {"frigate": 1}, stance="aggressive")
    fb = _fleet(w, balance, b, h, {"frigate": 1}, stance="aggressive")
    run_tide(w, balance)
    assert fa.battle is None and fb.battle is None
    assert all(s.hull == 160 for s in fa.ships.values())
    del fid


def _treaty(
    w: World, balance: Balance, frm: int, to: int, clauses: dict, acceptor: int | None = None
) -> int:
    _submit(w, balance, frm, {"type": "propose_treaty", "to": to, "clauses": clauses})
    run_tide(w, balance)
    tid = max(w.treaties)
    _submit(w, balance, acceptor or to, {"type": "accept_treaty", "treaty": tid})
    run_tide(w, balance)
    return tid


def test_allies_fight_on_the_same_side(balance: Balance) -> None:
    w, (a, b, c, _d) = _w(balance)
    _treaty(w, balance, a, b, {"alliance": True, "mutual_defense": True})
    for x in (a, b):
        w.wars[diplomacy.war_key(diplomacy.party_of(w, x), c)] = {"since": 0, "declared_by": c}
    h = _sea(w)
    fa = _fleet(w, balance, a, h, {"frigate": 1}, stance="aggressive")
    fb = _fleet(w, balance, b, h, {"frigate": 1}, stance="aggressive")
    fc = _fleet(w, balance, c, h, {"frigate": 1}, stance="aggressive")
    stats: dict = {}
    from tidewatch.engine.tide import run_tide as rt

    rt(w, balance, stats)
    battles = stats["battles"]
    assert battles, "a battle should start"
    out = battles[0]
    sides = {frozenset(out.owners_a), frozenset(out.owners_b)}
    assert frozenset({a, b}) in sides and frozenset({c}) in sides
    del fa, fb, fc


def test_infamous_captains_are_turned_away_from_free_ports(balance: Balance) -> None:
    w, (a, *_r) = _w(balance)
    port = w.free_ports()[0]
    fleet = w.fleets_of(a)[0]
    order = {"type": "move", "fleet": fleet.id, "to": [{"island": port.id}]}
    assert ords.validate(w, balance, a, order) == []
    w.players[a].infamy = fp(120)
    assert any("cannot dock" in e for e in ords.validate(w, balance, a, order))


def test_protection_contract_drags_in_the_protector(balance: Balance) -> None:
    w, (a, b, c, _d) = _w(balance)
    fid = _kingdom(w, balance, a, [])
    _treaty(
        w,
        balance,
        c,
        fid,
        {"protection": {"protector": "them"}, "tribute": {"amount": 5, "payer": "me", "tides": 20}},
        acceptor=a,
    )
    _submit(w, balance, b, {"type": "declare_war", "target": c})
    run_tide(w, balance)
    run_tide(w, balance)
    assert diplomacy.at_war(w, b, c) and diplomacy.at_war(w, b, a)
    assert w.players[b].infamy >= fp(25)


def test_treasury_upkeep_and_holding_fee(balance: Balance) -> None:
    from tidewatch.rules.events import EventLog

    w, (a, b, _c, _d) = _w(balance)
    fid = _kingdom(w, balance, a, [b])
    fac = w.factions[fid]
    fac.treasury = fp(3000)
    factions.treasury_costs(w, balance, EventLog())
    # 2 members x 2 gold + 1% of the 1000 above 2000
    assert fac.treasury == fp(3000) - fp(4) - fp(10)


def test_favor_cashes_in_fp(balance: Balance) -> None:
    w, (a, b, _c, _d) = _w(balance)
    fid = _kingdom(w, balance, a, [b])
    w.factions[fid].treasury = fp(1000)
    w.players[b].fp = fp(30)
    bank = w.players[b].bank_gold
    _submit(w, balance, b, {"type": "favor", "fp": 10})
    run_tide(w, balance)
    assert w.players[b].bank_gold >= bank + fp(50)
    assert w.players[b].fp < fp(21)


def test_npc_leaders_spend_surplus_treasury(balance: Balance) -> None:
    from tidewatch.engine.runner import step

    w = generate_world(2027, balance, players=0, npcs=40)
    kingdom = next(f for f in w.factions.values() if f.type == "kingdom")
    kingdom.treasury = fp(5000)
    for _ in range(3):
        step(w, balance)
    assert kingdom.treasury < fp(5000) - fp(200)


def test_ally_merchant_surrendering_does_not_crash(balance: Balance) -> None:
    """Regression: an ally's fleet in a side evading/surrendering used an unknown name."""
    w, (a, b, c, _d) = _w(balance)
    _treaty(w, balance, a, b, {"alliance": True})
    for x in (a, b):
        w.wars[diplomacy.war_key(diplomacy.party_of(w, x), c)] = {"since": 0, "declared_by": c}
    h = _sea(w)
    _fleet(w, balance, a, h, {"sloop": 1}, stance="evasive")
    ally = _fleet(w, balance, b, h, {"merchantman": 1}, stance="evasive")
    ally.surrender_cargo = True
    attacker = _fleet(w, balance, c, h, {"frigate": 2}, stance="aggressive")
    run_tide(w, balance)
    assert attacker.id in w.fleets


def _commonwealth(w: World, balance: Balance, members: list[int]) -> int:
    a = members[0]
    _submit(w, balance, a, {"type": "found_faction", "faction_type": "commonwealth", "name": "Fen"})
    run_tide(w, balance)
    fid = _fid(w, a)
    for m in members[1:]:
        _submit(w, balance, a, {"type": "invite", "player": m})
    run_tide(w, balance)
    for m in members[1:]:
        _submit(w, balance, m, {"type": "join", "faction": fid})
    run_tide(w, balance)
    return fid


def test_the_political_record_keeps_every_ballot(balance: Balance) -> None:
    from tidewatch.rules import politics

    w, (a, b, c, d) = _w(balance)
    fid = _commonwealth(w, balance, [a, b, c])
    war = {"type": "declare_war", "target": d}
    _submit(w, balance, a, {"type": "propose", "action": war, "say": "They are weak."})
    _submit(w, balance, b, {"type": "propose", "action": war})  # seconds it: one motion
    run_tide(w, balance)
    assert len(w.proposals) == 1
    prop = next(iter(w.proposals))
    assert politics.open_votes(w, None)[0]["yes"] == 2
    _submit(w, balance, c, {"type": "vote", "proposal": prop, "yes": None, "say": "Not mine."})
    for _ in range(3):
        run_tide(w, balance)
    votes = [e for e in w.politics if e["type"] == "vote"]
    assert len(votes) == 1
    v = votes[0]
    assert v["passed"] and v["need"] == 60 and (v["yes"], v["no"]) == (2, 0)
    ballots = {x["id"]: x for x in v["ballots"]}
    assert ballots[a]["say"] == "They are weak." and ballots[c]["vote"] == "abstain"
    assert ballots[c]["say"] == "Not mine."
    assert "declare war on" in v["text"]
    # Joins are public; the vote is the Commonwealth's own business.
    kinds = {e["type"] for e in w.politics}
    assert {"member", "vote"} <= kinds
    assert not politics.visible(w, v, d) and politics.visible(w, v, b)
    assert politics.visible(w, next(e for e in w.politics if e["type"] == "member"), d)
    assert any(f["id"] == fid and len(f["members"]) == 3 for f in politics.roster(w))


def test_a_monarchs_decrees_are_on_the_record(balance: Balance) -> None:
    w, (a, b, c, d) = _w(balance)
    _kingdom(w, balance, a, [b])
    _submit(w, balance, a, {"type": "set_tax", "rate": 0.2})
    _submit(w, balance, a, {"type": "declare_war", "target": d})
    run_tide(w, balance)
    texts = [e["text"] for e in w.politics if e["type"] == "decree" and e["by"] == a]
    assert "set the tax at 20%" in texts
    assert any(t.startswith("declare war on") for t in texts)
