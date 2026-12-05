"""Resolve one Tide (docs/02 2.4).

Phases run in a fixed order. Phases not yet implemented in M1 are kept as named
no-ops so the order of operations is fixed from the start.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from tidewatch.balance import Balance
from tidewatch.engine.dispatch import Dispatch, IslandSummary
from tidewatch.fixed import Q, fmt, fp, mul
from tidewatch.hexgrid import distance
from tidewatch.model import Fleet, World
from tidewatch.rng import Rng
from tidewatch.rules import (
    bank,
    blockade,
    charting,
    combat,
    conquest,
    diplomacy,
    factions,
    freight,
    intel,
    market,
    politics,
    raids,
    tradelog,
)
from tidewatch.rules import construction as con
from tidewatch.rules import orders as ords
from tidewatch.rules.buildings import add_goods, bank_for, housing_cap, storage_cap
from tidewatch.rules.economy import IslandLedger, run_economy
from tidewatch.rules.events import CRITICAL, ECONOMY, ORDERS, RESULTS, EventLog
from tidewatch.rules.governance import extra_islands
from tidewatch.rules.movement import move_all, parley_key, plan_route
from tidewatch.rules.population import PopResult, feed_crews, update_population
from tidewatch.rules.production import ProductionResult, run_production

PHASES: tuple[tuple[int, str], ...] = (
    (0, "lock"),
    (1, "diplomacy"),
    (2, "governance"),
    (3, "movement"),
    (4, "detection"),
    (5, "sea_combat"),
    (6, "island_actions"),
    (7, "cargo_trade"),
    (8, "production"),
    (9, "construction"),
    (10, "population"),
    (11, "economy"),
    (12, "world_npcs"),
    (13, "storm"),
    (14, "reports"),
)


@dataclass
class TideContext:
    world: World
    balance: Balance
    tide: int
    log: EventLog = field(default_factory=EventLog)
    orders: dict[int, list[tuple[int, dict[str, Any]]]] = field(default_factory=dict)
    treasury_before: dict[int, int] = field(default_factory=dict)
    production: dict[int, ProductionResult] = field(default_factory=dict)
    population: dict[int, PopResult] = field(default_factory=dict)
    ledgers: dict[int, IslandLedger] = field(default_factory=dict)
    market_result: market.ClearResult | None = None
    contacts: list[Any] = field(default_factory=list)
    raids: list[Any] = field(default_factory=list)
    blockaded: set[int] = field(default_factory=set)
    battles: list[Any] = field(default_factory=list)
    construction_spent: dict[int, int] = field(default_factory=dict)
    bank_moves: dict[int, int] = field(default_factory=dict)  # island -> treasury change
    faction_costs: dict[int, int] = field(default_factory=dict)
    new_intel: dict[int, list[dict[str, Any]]] = field(default_factory=dict)
    dispatches: dict[int, Dispatch] = field(default_factory=dict)

    def orders_for(self, phase: int) -> list[tuple[int, dict[str, Any]]]:
        return self.orders.get(phase, [])

    def revalidate(self, pid: int, order: dict[str, Any]) -> bool:
        errors = ords.validate(self.world, self.balance, pid, order)
        if errors:
            self.log.add(
                pid, ORDERS, f"Order failed ({order.get('type')}): {'; '.join(errors)}", order=order
            )
            return False
        return True


# --- phases --------------------------------------------------------------------


def phase_lock(ctx: TideContext) -> None:
    w = ctx.world
    for _, isl in sorted(w.islands.items()):
        ctx.treasury_before[isl.id] = isl.treasury
    for pid in sorted(w.pending_orders):
        if w.pending_orders[pid] and pid in w.players:
            w.players[pid].last_active_tide = ctx.tide
        for order in w.pending_orders[pid]:
            phase = ords.ORDER_PHASE.get(str(order.get("type")), 0)
            if phase == 0:
                ctx.log.add(pid, ORDERS, f"Order ignored: unknown type {order.get('type')!r}")
                continue
            ctx.orders.setdefault(phase, []).append((pid, order))
    w.pending_orders = {}


def execute_party_action(ctx: TideContext, actor: int, order: dict[str, Any]) -> None:
    """Carry out a faction action for the actor's party (Monarch order or passed vote)."""
    w, b = ctx.world, ctx.balance
    party = diplomacy.party_of(w, actor)
    kind = order["type"]
    if kind in ("declare_war", "offer_peace"):
        target = diplomacy.party_of(w, int(order["target"]))
        if kind == "declare_war":
            diplomacy.declare_war(w, party, target, ctx.tide, ctx.log, b, by_player=actor)
        else:
            diplomacy.offer_peace(w, party, target, ctx.tide, ctx.log)
    elif kind == "propose_treaty":
        to = diplomacy.party_of(w, int(order["to"]))
        clauses = dict(order["clauses"])
        if "tribute" in clauses:
            tr = dict(clauses["tribute"])
            tr["payer"] = party if tr["payer"] == "me" else to
            tr["amount"] = fp(tr["amount"])
            clauses["tribute"] = tr
        if "protection" in clauses:
            clauses["protection"] = {
                "protector": party if clauses["protection"]["protector"] == "me" else to
            }
        diplomacy.propose_treaty(w, party, to, clauses, ctx.tide, ctx.log)
    elif kind == "accept_treaty":
        diplomacy.accept_treaty(w, int(order["treaty"]), ctx.tide, ctx.log)
    elif kind == "break_treaty":
        diplomacy.break_treaty(w, int(order["treaty"]), party, ctx.tide, ctx.log, b)
    else:
        fac = factions.faction_of(w, actor)
        assert fac is not None
        if kind == "set_tax":
            fac.tax_rate = fp(order["rate"])
            diplomacy.log_party(
                w,
                ctx.log,
                fac.id,
                ECONOMY,
                f"{fac.name} tax rate is now {fmt(fac.tax_rate * 100, 0)}%",
            )
        elif kind == "kick":
            factions.leave(w, int(order["player"]), ctx.tide, ctx.log, kicked=True)
        elif kind == "faction_transfer":
            amount = fp(order["amount"])
            fac.treasury -= amount
            w.players[int(order["to"])].bank_gold += amount
            diplomacy.log_party(
                w,
                ctx.log,
                fac.id,
                ECONOMY,
                f"{fac.name} paid {fmt(amount)} gold to {w.players[int(order['to'])].name}",
            )


def _decree(ctx: TideContext, pid: int, order: dict[str, Any]) -> None:
    """Put a faction action taken directly (a Monarch's, or an independent's) on the record."""
    w = ctx.world
    fac = factions.faction_of(w, pid)
    politics.record(
        w,
        {
            "tide": ctx.tide,
            "type": "decree",
            "party": diplomacy.party_of(w, pid),
            "faction": fac.name if fac else None,
            "by": pid,
            "by_name": w.players[pid].name,
            "kind": order["type"],
            "text": politics.describe(w, order, diplomacy.party_of(w, pid)),
        },
    )


def phase_diplomacy(ctx: TideContext) -> None:
    w = ctx.world
    diplomacy.activate_wars(w, ctx.tide, ctx.log)
    diplomacy.expire_treaties(w, ctx.tide, ctx.log)
    for pid, order in ctx.orders_for(1):
        if not ctx.revalidate(pid, order):
            continue
        _decree(ctx, pid, order)
        execute_party_action(ctx, pid, order)


def phase_governance(ctx: TideContext) -> None:
    w, b = ctx.world, ctx.balance
    for pid, order in ctx.orders_for(2):
        if not ctx.revalidate(pid, order):
            continue
        kind = order["type"]
        if kind == "found_faction":
            factions.found(w, b, pid, order["faction_type"], order["name"], ctx.tide, ctx.log)
        elif kind == "invite":
            fac = factions.faction_of(w, pid)
            assert fac is not None
            factions.invite(w, fac, int(order["player"]), ctx.tide, ctx.log)
            politics.record(
                w,
                {
                    "tide": ctx.tide,
                    "type": "member",
                    "party": fac.id,
                    "faction": fac.name,
                    "by": pid,
                    "by_name": w.players[pid].name,
                    "text": f"invited {w.players[int(order['player'])].name} to {fac.name}",
                },
            )
            ctx.log.add(
                pid, ORDERS, f"Invited {w.players[int(order['player'])].name} to {fac.name}"
            )
        elif kind == "join":
            factions.join(w, b, pid, w.factions[int(order["faction"])], ctx.tide, ctx.log)
        elif kind == "leave":
            factions.leave(w, pid, ctx.tide, ctx.log)
        elif kind == "propose":
            fac = factions.faction_of(w, pid)
            assert fac is not None
            action = ords.normalize(w, b, order["action"])
            factions.open_proposal(
                w, b, fac, pid, action["type"], action, ctx.tide, ctx.log, order.get("say")
            )
        elif kind == "vote":
            yes = order.get("yes")
            factions.vote(
                w, pid, int(order["proposal"]), None if yes is None else bool(yes), order.get("say")
            )
        else:
            _decree(ctx, pid, order)
            execute_party_action(ctx, pid, order)

    def run_passed(fac: Any, by: int, _kind: str, action: dict[str, Any]) -> None:
        actor = by if by in fac.members else (fac.members[0] if fac.members else by)
        errors = ords.validate(w, b, actor, action, as_party=True)
        if errors:
            diplomacy.log_party(
                w,
                ctx.log,
                fac.id,
                ORDERS,
                f"A passed proposal could not be carried out: {'; '.join(errors)}",
            )
            return
        execute_party_action(ctx, actor, action)

    factions.resolve_proposals(w, b, ctx.tide, ctx.log, run_passed)
    factions.governance(w, b, ctx.tide, ctx.log)


def _hostile_fn(world: World) -> Callable[[int, int], bool]:
    return lambda a, b: diplomacy.hostile(world, a, b)


def _apply_fleet_order(ctx: TideContext, pid: int, order: dict[str, Any]) -> None:
    w = ctx.world
    fleet = w.fleets[order["fleet"]]
    otype = order["type"]
    if otype == "move":
        route = plan_route(w, fleet, ords.parse_waypoints(w, order["to"]))
        assert route is not None
        fleet.path = route
        fleet.progress = 0
        fleet.mission = None
        ctx.log.add(pid, ORDERS, f"{fleet.name}: setting sail ({len(route)} hexes)", fleet=fleet.id)
    elif otype == "fleet_options":
        if order.get("stance") is not None:
            fleet.stance = order["stance"]
        if order.get("surrender_cargo") is not None:
            fleet.surrender_cargo = bool(order["surrender_cargo"])
        ctx.log.add(
            pid,
            ORDERS,
            f"{fleet.name}: stance {fleet.stance}"
            + (", will surrender cargo" if fleet.surrender_cargo else ""),
        )
    elif otype == "cancel_mission":
        fleet.mission = None
        fleet.path = []
        ctx.log.add(pid, ORDERS, f"{fleet.name}: mission cancelled")
    elif otype in ("raid", "occupy", "blockade", "colonize"):
        isl = w.islands[order["island"]]
        fleet.mission = {"type": otype, "island": isl.id, "since": ctx.tide}
        fleet.path = []
        ctx.log.add(pid, ORDERS, f"{fleet.name}: {otype} {isl.name}")
    else:  # patrol / plunder
        c = order["center"]
        fleet.mission = {
            "type": otype,
            "q": int(c[0]),
            "r": int(c[1]),
            "radius": int(order.get("radius", 3)),
            "since": ctx.tide,
        }
        fleet.path = []
        ctx.log.add(pid, ORDERS, f"{fleet.name}: {otype} around {list(c)}")


def _steer_missions(ctx: TideContext) -> None:
    """Point fleets with missions at their targets for this Tide's movement."""
    w = ctx.world
    for _, fleet in sorted(w.fleets.items()):
        m = fleet.mission
        if not m or fleet.battle is not None:
            continue
        if m["type"] == "colonize":
            isl = w.islands.get(int(m["island"]))
            if isl is not None and fleet.hex != isl.hex and not fleet.path:
                route = plan_route(w, fleet, [isl.hex])
                if route is not None:
                    fleet.path = route
            continue
        if m["type"] in ("raid", "occupy", "blockade"):
            isl = w.islands.get(int(m["island"]))
            if isl is None or isl.owner is None or not diplomacy.at_war(w, fleet.owner, isl.owner):
                ctx.log.add(fleet.owner, RESULTS, f"{fleet.name}: mission over (no longer at war)")
                fleet.mission = None
                continue
            if fleet.hex != isl.hex and not fleet.path:
                route = plan_route(w, fleet, [isl.hex])
                if route is not None:
                    fleet.path = route
        elif m["type"] in ("patrol", "plunder"):
            center = (int(m["q"]), int(m["r"]))
            radius = int(m["radius"])
            seen = intel.detected_fleets(w, fleet.owner, ctx.tide - 1)
            targets = [
                f
                for _, f in sorted(w.fleets.items())
                if f.id in seen
                and f.owner != fleet.owner
                and f.docked_island is None
                and diplomacy.hostile(w, fleet.owner, f.owner)
                and distance(f.hex, center) <= radius
            ]
            if m["type"] == "plunder":
                targets = [f for f in targets if f.cargo_used() > 0] or targets
            if targets:
                prey = min(targets, key=lambda f: (distance(f.hex, fleet.hex), f.id))
                route = plan_route(w, fleet, [prey.hex])
                if route is not None:
                    fleet.path = route
            elif fleet.hex != center and not fleet.path:
                route = plan_route(w, fleet, [center])
                if route is not None:
                    fleet.path = route


def _load_before_sailing(ctx: TideContext) -> None:
    """Cargo orders for a docked fleet that sails this Tide happen before it leaves.

    Otherwise "load, then sail" in one Tide sailed off empty and tried to load at the
    destination (playtest run-004 F10). Everything else stays in phase 7.
    """
    w = ctx.world
    sailing = {
        int(o["fleet"])
        for _, o in ctx.orders_for(3)
        if o["type"] == "move"
        and int(o["fleet"]) in w.fleets
        and w.fleets[int(o["fleet"])].docked_island is not None
    }
    if not sailing:
        return
    later = []
    for pid, order in ctx.orders_for(7):
        if order["type"] in ("load", "unload") and int(order["fleet"]) in sailing:
            if ctx.revalidate(pid, order):
                _load_unload(ctx, pid, order)
        else:
            later.append((pid, order))
    ctx.orders[7] = later


def phase_movement(ctx: TideContext) -> None:
    w, b = ctx.world, ctx.balance
    _load_before_sailing(ctx)
    for pid, order in ctx.orders_for(3):
        if not ctx.revalidate(pid, order):
            continue
        _apply_fleet_order(ctx, pid, order)
    _steer_missions(ctx)
    w.parleys = {k: t for k, t in w.parleys.items() if ctx.tide - t <= 1}
    results, ctx.contacts = move_all(
        w, b, _hostile_fn(w), lambda x, y: combat.wants_to_fight(x, y, b), ctx.tide
    )
    for fid, res in sorted(results.items()):
        fleet = w.fleets[fid]
        if res.arrived_island is not None:
            isl = w.islands[res.arrived_island]
            ctx.log.add(fleet.owner, RESULTS, f"{fleet.name} arrived at {isl.name}", fleet=fleet.id)
        elif res.blocked:
            ctx.log.add(
                fleet.owner, CRITICAL, f"{fleet.name} could not continue its route", fleet=fleet.id
            )
        elif res.hexes_moved:
            ctx.log.add(
                fleet.owner,
                RESULTS,
                f"{fleet.name} sailed {res.hexes_moved} hexes to {list(res.end)}, "
                f"{len(fleet.path)} to go",
                fleet=fleet.id,
            )


def _plunder(ctx: TideContext, out: combat.BattleOutcome, fa: list[Any], fb: list[Any]) -> None:
    """A side on a plunder mission takes half the cargo of a beaten side that got away."""
    share = ctx.balance.c("plunder", "surrender_share")
    for winners, losers, lost_side in ((fa, fb, "b"), (fb, fa, "a")):
        if out.result not in (f"{lost_side}_withdrew",) or not losers:
            continue
        raiders = [f for f in winners if f.mission and f.mission.get("type") == "plunder"]
        if raiders:
            _take_cargo(ctx, raiders, losers, share)


def _take_cargo(ctx: TideContext, takers: list[Any], victims: list[Any], share: int) -> int:
    b = ctx.balance
    total = 0
    for v in victims:
        for res, q in sorted(v.cargo.items()):
            want = mul(q, share)
            for t in takers:
                room = ords.cargo_capacity(t, b) - t.cargo_used()
                n = min(want, room)
                if n <= 0:
                    continue
                v.cargo[res] -= n
                add_goods(t.cargo, res, n)
                want -= n
                total += n
    if total:
        names = ", ".join(sorted({v.name for v in victims}))
        ctx.log.add(takers[0].owner, RESULTS, f"Plundered {fmt(total)} units of cargo from {names}")
        ctx.log.add(
            victims[0].owner, CRITICAL, f"{names}: lost {fmt(total)} units of cargo to raiders"
        )
    return total


class _Names:
    """Captain names by id, for any player (sides can include allies)."""

    def __init__(self, world: World) -> None:
        self.world = world

    def __getitem__(self, pid: int) -> str:
        p = self.world.players.get(pid)
        return p.name if p is not None else f"#{pid}"


def phase_detection(ctx: TideContext) -> None:
    ctx.new_intel = intel.detect(ctx.world, ctx.balance, ctx.tide)
    intel.check_received(ctx.world, ctx.balance, ctx.tide, ctx.new_intel)
    charting.update(ctx.world, ctx.balance)


def phase_sea_combat(ctx: TideContext) -> None:
    w, b = ctx.world, ctx.balance
    outcomes: list[combat.BattleOutcome] = []
    for _, battle in sorted(w.battles.items()):
        if not diplomacy.at_war(w, int(battle["a"]), int(battle["b"])):
            continue
        outcomes.append(
            combat.resolve_battle(
                w, b, battle, ctx.tide, lambda o, fa, fb: _plunder(ctx, o, fa, fb)
            )
        )
    seen: set[tuple[int, int, int, int]] = set()
    for c in ctx.contacts:
        k = (c.hex[0], c.hex[1], c.a, c.b)
        if k in seen:
            continue
        seen.add(k)

        def side_of(pid: int, enemy: int, h: Any = c.hex) -> list[Fleet]:
            # The player's fleets, plus those of faction-mates and allies at war with
            # the enemy, all in this hex and free (docs/08: allies fight together).
            mine = diplomacy.party_of(w, pid)
            return [
                f
                for _, f in sorted(w.fleets.items())
                if f.hex == h
                and f.battle is None
                and f.ships
                and f.docked_island is None
                and (
                    f.owner == pid
                    or (
                        diplomacy.allied(w, diplomacy.party_of(w, f.owner), mine, ctx.tide)
                        and diplomacy.hostile(w, f.owner, enemy)
                    )
                )
            ]

        side = {c.a: side_of(c.a, c.b), c.b: side_of(c.b, c.a)}
        fa, fb = side[c.a], side[c.b]
        if not fa or not fb:
            continue
        wa, wb = combat.wants_to_fight(fa, fb, b), combat.wants_to_fight(fb, fa, b)
        names = _Names(w)  # any captain on either side, allies included
        if not wa and not wb:
            for me, them in ((c.a, c.b), (c.b, c.a)):
                ctx.log.add(
                    me, RESULTS, f"Passed {names[them]}'s ships at {list(c.hex)} without a fight"
                )
            continue

        def parley(fa: list[Fleet] = fa, fb: list[Fleet] = fb) -> None:
            for x in fa:
                for y in fb:
                    w.parleys[parley_key(x.id, y.id)] = ctx.tide

        if wa != wb:
            evader, pursuer = (fb, fa) if wa else (fa, fb)
            e_pid, p_pid = evader[0].owner, pursuer[0].owner
            if any(f.surrender_cargo for f in evader):
                taken = _take_cargo(ctx, pursuer, evader, b.c("plunder", "surrender_share"))
                ctx.log.add(
                    e_pid, CRITICAL, f"Surrendered cargo to {names[p_pid]} at {list(c.hex)}"
                )
                if taken == 0:
                    ctx.log.add(
                        p_pid,
                        RESULTS,
                        f"{names[e_pid]}'s {', '.join(f.name for f in evader)} struck its colours "
                        f"at {list(c.hex)}, but carried nothing worth taking",
                    )
                parley()
                continue
            rng = Rng(w.seed, ctx.tide, "evade", c.hex[0], c.hex[1], c.a, c.b)
            if rng.chance(combat.evade_chance(evader, pursuer, b)):
                ctx.log.add(e_pid, RESULTS, f"Evaded {names[p_pid]}'s ships at {list(c.hex)}")
                ctx.log.add(p_pid, RESULTS, f"{names[e_pid]}'s ships escaped at {list(c.hex)}")
                parley()
                continue
        battle = combat.start_battle(w, c.a, c.b, c.hex, fa, fb, ctx.tide)
        outcomes.append(
            combat.resolve_battle(w, b, battle, ctx.tide, lambda o, x, y: _plunder(ctx, o, x, y))
        )
    for out in outcomes:
        combat.report(w, out, ctx.log)
        if combat.is_major(out, b) and out.result != "continues":
            diplomacy.chronicle(
                w,
                ctx.tide,
                "battle",
                f"Battle at {list(out.hex)}: {w.players[out.a].name} vs {w.players[out.b].name} "
                f"({out.result.replace('_', ' ')})",
                a=out.a,
                b=out.b,
            )
    ctx.battles = outcomes
    per_hull = fp(b.factions["fp"]["per_hull_damage"])
    win = fp(b.factions["fp"]["battle_win"])
    for out in outcomes:
        dealt_a = sum(r.damage_by_a for r in out.rounds)
        dealt_b = sum(r.damage_by_b for r in out.rounds)
        factions.award_fp(
            w, out.a, dealt_a * per_hull + (win if out.result.startswith("b_") else 0)
        )
        factions.award_fp(
            w, out.b, dealt_b * per_hull + (win if out.result.startswith("a_") else 0)
        )


def phase_island_actions(ctx: TideContext) -> None:
    """Raids, then (M3c) occupation and colonization, then blockades (docs/02 2.4)."""
    w, b = ctx.world, ctx.balance
    for _, fleet in sorted(w.fleets.items()):
        m = fleet.mission
        if not m or m.get("type") != "raid" or fleet.battle is not None:
            continue
        isl = w.islands.get(int(m["island"]))
        if isl is None or fleet.hex != isl.hex or isl.owner is None:
            continue
        if not diplomacy.hostile(w, fleet.owner, isl.owner):
            continue
        if fleet.marines <= 0:
            ctx.log.add(
                fleet.owner, CRITICAL, f"{fleet.name}: no marines aboard to raid {isl.name}"
            )
            fleet.mission = None
            continue
        result = raids.resolve_raid(w, b, fleet, isl, ctx.tide, ctx.log)
        ctx.raids.append(result)
        if result.landed and not result.won:
            factions.award_fp(w, isl.owner, fp(b.factions["fp"]["defend_island"]))
    conquest.process_occupations(w, b, ctx.tide, ctx.log)
    conquest.process_colonies(w, b, ctx.tide, ctx.log)
    ctx.blockaded = blockade.update_blockades(w, b, ctx.tide, ctx.log)
    conquest.check_eliminations(w, b, ctx.tide, ctx.log)


def _load_unload(ctx: TideContext, pid: int, order: dict[str, Any]) -> None:
    w, b = ctx.world, ctx.balance
    fleet = w.fleets[order["fleet"]]
    assert fleet.docked_island is not None
    isl = w.islands[fleet.docked_island]
    store = w.storage_at(isl, pid)
    goods = ords.parse_goods(b, order["goods"])
    moved: dict[str, int] = {}
    if order["type"] == "load":
        free = ords.cargo_capacity(fleet, b) - fleet.cargo_used()
        for res, amt in sorted(goods.items()):
            n = max(0, min(amt, store.get(res, 0), free))
            if n:
                store[res] -= n
                add_goods(fleet.cargo, res, n)
                free -= n
                moved[res] = n
    else:
        own = isl.owner == pid
        cap = storage_cap(isl, b) if own else 10**15
        for res, amt in sorted(goods.items()):
            n = max(0, min(amt, fleet.cargo.get(res, 0), cap - store.get(res, 0)))
            if n:
                fleet.cargo[res] -= n
                add_goods(store, res, n)
                moved[res] = n
    verb = "loaded" if order["type"] == "load" else "unloaded"
    text = ", ".join(f"{fmt(v)} {k}" for k, v in sorted(moved.items())) or "nothing"
    short = any(moved.get(k, 0) < v for k, v in goods.items())
    ctx.log.add(
        pid,
        RESULTS,
        f"{fleet.name} {verb} {text} at {isl.name}" + (" (less than ordered)" if short else ""),
        fleet=fleet.id,
    )


def phase_cargo(ctx: TideContext) -> None:
    """Cargo, freight and the Exchange, in that order."""
    w, b = ctx.world, ctx.balance
    for pid, order in ctx.orders_for(7):
        if not ctx.revalidate(pid, order):
            continue
        otype = order["type"]
        if otype in ("load", "unload"):
            _load_unload(ctx, pid, order)
        elif otype == "merge":
            src, dst = w.fleets[order["fleet"]], w.fleets[order["into"]]
            dst.ships.update(src.ships)
            for res, q in src.cargo.items():
                add_goods(dst.cargo, res, q)
            dst.contract_cargo.update(src.contract_cargo)
            for c in w.contracts.values():
                if c.fleet == src.id:
                    c.fleet = dst.id
            dst.marines += src.marines
            dst.colonists += src.colonists
            del w.fleets[src.id]
            ctx.log.add(pid, ORDERS, f"{src.name} joined {dst.name} ({len(dst.ships)} ships)")
        elif otype == "split":
            src = w.fleets[order["fleet"]]
            new = Fleet(
                id=w.new_id(),
                owner=pid,
                name=f"{src.name} (detached)",
                q=src.q,
                r=src.r,
                home_island=src.home_island,
                docked_island=src.docked_island,
                stance=src.stance,
            )
            for sid in order["ships"]:
                new.ships[sid] = src.ships.pop(sid)
            w.fleets[new.id] = new
            ctx.log.add(pid, ORDERS, f"{new.name} formed from {len(new.ships)} ships")
        elif otype in ("embark", "disembark"):
            fleet = w.fleets[order["fleet"]]
            isl = w.islands[fleet.docked_island]  # type: ignore[index]
            n = int(order["count"])
            if otype == "embark" and order.get("unit") == "colonists":
                isl.pop -= n
                fleet.colonists += n
                ctx.log.add(pid, ORDERS, f"{fleet.name}: {n} colonists aboard")
            elif otype == "embark":
                isl.marines -= n
                fleet.marines += n
            else:
                fleet.marines -= n
                isl.marines += n
            ctx.log.add(pid, ORDERS, f"{fleet.name}: {otype}ed {n} marines at {isl.name}")
        elif otype == "post_freight":
            collateral = order.get("collateral")
            c = freight.post(
                w,
                b,
                pid,
                order["origin"],
                order["dest"],
                ords.parse_goods(b, order["goods"]),
                fp(order["reward"]),
                fp(collateral) if collateral is not None else None,
                int(order["deadline"]),
                ctx.tide,
            )
            ctx.log.add(
                pid,
                ORDERS,
                f"Posted freight #{c.id}: {w.islands[c.origin].name} -> "
                f"{w.islands[c.dest].name}, reward {fmt(c.reward)}",
            )
        elif otype == "accept_freight":
            c = freight.accept(w, pid, order["contract"], order["fleet"])
            ctx.log.add(pid, ORDERS, f"Accepted freight #{c.id} (collateral {fmt(c.collateral)})")
            ctx.log.add(c.poster, RESULTS, f"Freight #{c.id} was accepted by {w.players[pid].name}")
        elif otype == "cancel_freight":
            freight.cancel(w, order["contract"])
            ctx.log.add(pid, ORDERS, f"Cancelled freight #{order['contract']}")
        elif otype == "post_order":
            port = w.islands[order["port"]]
            o = market.post_order(
                w,
                b,
                pid,
                port,
                order["side"],
                order["resource"],
                fp(order["qty"]),
                fp(order["price"]),
                ctx.tide,
            )
            ctx.log.add(
                pid,
                ORDERS,
                f"Posted {o.side} order #{o.id}: {fmt(o.qty)} {o.resource} "
                f"at {fmt(o.price, 2)} at {port.name}",
            )
        elif otype == "cancel_order":
            o = market.cancel_order(w, order["order"])
            if o is not None:
                ctx.log.add(pid, ORDERS, f"Cancelled order #{o.id}")
    freight.process(w, b, ctx.tide, ctx.log)
    ctx.market_result = market.clear(w, b, ctx.tide, ctx.log)
    freight.prune(w, ctx.tide)


def phase_production(ctx: TideContext) -> None:
    w, b = ctx.world, ctx.balance
    for pid, order in ctx.orders_for(8):
        if not ctx.revalidate(pid, order):
            continue
        isl = w.islands[order["island"]]
        isl.priorities = list(order["order"])
        ctx.log.add(
            pid, ORDERS, f"{isl.name}: worker priorities set to {', '.join(isl.priorities)}"
        )
    extra_cache: dict[int, int] = {}
    for _, isl in sorted(w.islands.items()):
        if not isl.settled or isl.owner is None:
            continue
        extra = 0
        if isl.owner is not None:
            if isl.owner not in extra_cache:
                extra_cache[isl.owner] = extra_islands(w, isl.owner, b)
            extra = extra_cache[isl.owner]
        res = run_production(isl, b, extra, ctx.tide, factions.bonus(w, b, isl.owner, "production"))
        ctx.production[isl.id] = res
        if res.wasted:
            ctx.log.add(isl.owner, ECONOMY, f"{isl.name}: storage full, some goods were lost")


def phase_construction(ctx: TideContext) -> None:
    w, b = ctx.world, ctx.balance
    for pid, order in ctx.orders_for(9):
        if not ctx.revalidate(pid, order):
            continue
        isl = w.islands[order["island"]]
        otype = order["type"]
        if otype == "train":
            n = raids.start_training(
                isl,
                order["unit"],
                int(order["count"]),
                b,
                # Kingdoms train soldiers in half the time (a multiplier, not a bonus).
                (factions.bonus(w, b, pid, "soldier_training_time") or Q)
                if order["unit"] == "soldier"
                else Q,
            )
            ctx.log.add(pid, ORDERS, f"{isl.name}: training {n} {order['unit']}s")
            continue
        if otype == "build":
            p = con.enqueue_build(w, isl, order["building"])
        elif otype == "upgrade":
            p = con.enqueue_upgrade(isl, order["building_id"])
        elif otype == "demolish":
            p = con.enqueue_demolish(isl, order["building_id"])
        elif otype == "upgrade_hall":
            p = con.enqueue_hall_upgrade(isl)
        else:
            p = con.enqueue_ship(isl, order["class"], order.get("name"))
        ctx.log.add(pid, ORDERS, f"{isl.name}: queued {con.describe(p)}", island=isl.id)
    for _, isl in sorted(w.islands.items()):
        if not isl.settled or isl.owner is None:
            continue
        bank = bank_for(isl, w.players.get(isl.owner))
        raids.advance_training(isl, ctx.log)
        before = isl.treasury + (bank.bank_gold if bank is not None else 0)
        con.advance_build_queue(isl, b, ctx.log, bank)
        con.advance_ship_queue(w, isl, b, ctx.log, bank)
        after = isl.treasury + (bank.bank_gold if bank is not None else 0)
        if before > after:
            ctx.construction_spent[isl.id] = before - after
    combat.burn_and_repair(w, b, ctx.log)


def phase_population(ctx: TideContext) -> None:
    w, b = ctx.world, ctx.balance
    crew_food: dict[int, int] = {}
    for cf in feed_crews(w, b):
        fleet = w.fleets[cf.fleet_id]
        crew_food[fleet.home_island] = crew_food.get(fleet.home_island, 0) + cf.from_home
        if cf.shortfall > 0:
            ctx.log.add(
                fleet.owner,
                CRITICAL,
                f"{fleet.name}: the crew is going hungry ({cf.crew_lost} lost)",
                fleet=fleet.id,
            )
    extra_cache: dict[int, int] = {}
    for _, isl in sorted(w.islands.items()):
        if not isl.settled or isl.owner is None:
            continue
        extra = 0
        if isl.owner is not None:
            if isl.owner not in extra_cache:
                extra_cache[isl.owner] = extra_islands(w, isl.owner, b)
            extra = extra_cache[isl.owner]
        prod = ctx.production.get(isl.id)
        res = update_population(
            isl,
            b,
            food_produced=prod.food if prod else 0,
            crew_food_from_island=crew_food.get(isl.id, 0),
            extra_islands=extra,
            tide=ctx.tide,
            growth_bonus=factions.bonus(w, b, isl.owner, "growth"),
            happiness_bonus=factions.tax_happiness(w, b, isl.owner),
        )
        ctx.population[isl.id] = res
        if res.starving:
            ctx.log.add(
                isl.owner,
                CRITICAL,
                f"{isl.name}: STARVATION, pop {res.pop_before} -> {res.pop_after}",
            )
        elif res.food_flow < 0:
            stock = isl.storage.get("food", 0)
            tides_left = stock // -res.food_flow
            if tides_left <= 10:
                ctx.log.add(
                    isl.owner,
                    CRITICAL,
                    f"{isl.name}: eating more food than it produces; stores last about "
                    f"{tides_left} more Tides",
                )


def phase_economy(ctx: TideContext) -> None:
    w, b = ctx.world, ctx.balance
    ctx.ledgers = run_economy(w, b, ctx.tide)
    for iid, led in sorted(ctx.ledgers.items()):
        if led.unpaid:
            isl = w.islands[iid]
            ctx.log.add(
                isl.owner, CRITICAL, f"{isl.name}: could not pay {fmt(led.unpaid)} gold of upkeep"
            )
    # Bank orders resolve after income and upkeep.
    for pid, order in ctx.orders_for(11):
        if not ctx.revalidate(pid, order):
            continue
        if order["type"] == "favor":
            factions.favor(w, b, pid, fp(order["fp"]), ctx.log)
            continue
        player = w.players[pid]
        amount = fp(order["amount"])
        if order["type"] == "deposit":
            isl = w.islands[order["island"]]
            before = isl.treasury
            got = bank.deposit(player, isl, amount, b)
            ctx.bank_moves[isl.id] = ctx.bank_moves.get(isl.id, 0) + isl.treasury - before
            ctx.log.add(pid, ECONOMY, f"Deposited {fmt(got)} gold from {isl.name} into the Bank")
        elif order["type"] == "withdraw":
            isl = w.islands[order["island"]]
            got = bank.withdraw(player, isl, amount, b)
            ctx.bank_moves[isl.id] = ctx.bank_moves.get(isl.id, 0) + got
            ctx.log.add(pid, ECONOMY, f"Withdrew {fmt(got)} gold from the Bank to {isl.name}")
        else:
            to = w.players[order["to"]]
            got = bank.transfer(player, to, amount, b)
            ctx.log.add(pid, ECONOMY, f"Sent {fmt(got)} gold to {to.name}")
            ctx.log.add(to.id, ECONOMY, f"Received {fmt(got)} gold from {player.name}")
    factions.collect_taxes(
        w, b, {iid: led.commerce for iid, led in ctx.ledgers.items()}, ctx.tide, ctx.log
    )
    diplomacy.pay_tributes(w, ctx.tide, ctx.log)
    ctx.faction_costs = factions.treasury_costs(w, b, ctx.log)
    factions.decay_fp(w, b)
    diplomacy.decay_infamy(w, b)
    for pid, paid in sorted(bank.free_port_storage_fees(w, b).items()):
        if paid:
            ctx.log.add(pid, ECONOMY, f"Free Port storage rent: {fmt(paid)} gold")
    for _, player in sorted(w.players.items()):
        f = bank.storage_fee(player, b)
        if f:
            ctx.log.add(player.id, ECONOMY, f"Bank storage fee: {fmt(f)} gold")


def phase_reports(ctx: TideContext) -> None:
    w, b = ctx.world, ctx.balance
    for _, player in sorted(w.players.items()):
        d = Dispatch(player.id, player.name, ctx.tide, events=ctx.log.for_player(player.id))
        d.bank_gold = player.bank_gold
        fac = factions.faction_of(w, player.id)
        if fac is not None:
            role = " (Monarch)" if fac.leader == player.id else ""
            votes = sum(
                1
                for p in w.proposals.values()
                if int(p["faction"]) == fac.id and str(player.id) not in p["votes"]
            )
            d.faction_line = (
                f"Faction: {fac.name}{role}, {fac.type}, tax "
                f"{fmt(fac.tax_rate * 100, 0)}%, your FP {fmt(player.fp, 0)}"
                + (f", {votes} proposal(s) await your vote" if votes else "")
            )
        homes = [i.hex for i in w.islands_of(player.id)]
        # One line per fleet: own sightings first, then allied vision, then hearsay.
        rank = {"own": 0, "allied": 1, "received": 2}
        best: dict[Any, dict[str, Any]] = {}
        for r in intel.known_reports(w, player.id, ctx.tide):
            if r["provenance"] not in rank:
                continue
            k = r.get("fleet") if r.get("fleet") is not None else f"r{r['id']}"
            cur = best.get(k)
            if cur is None or (
                rank[r["provenance"]],
                -intel.FIDELITY_RANK[r["fidelity"]],
            ) < (rank[cur["provenance"]], -intel.FIDELITY_RANK[cur["fidelity"]]):
                best[k] = r
        sightings = sorted(best.values(), key=lambda r: int(r["id"]))
        near = sorted(
            sightings,
            key=lambda r: min((distance((r["q"], r["r"]), h) for h in homes), default=99),
        )
        for r in near[:4]:
            who = r.get("owner_name") or r.get("party") or "unknown colours"
            what = (
                f"{r.get('count', '?')} ship{'' if r.get('count') == 1 else 's'}"
                if r["fidelity"] != "glimpse"
                else f"a {r['size']} fleet"
            )
            src = {"own": "", "allied": " (allied vision)"}.get(
                r["provenance"],
                f" (from {w.players[r['source']].name})" if r["source"] in w.players else "",
            )
            d.intel.append(f"{r['fidelity'].title()}: {what}, {who}, at {[r['q'], r['r']]}{src}")
        if len(sightings) > 4:
            d.intel.append(f"...and {len(sightings) - 4} more in your Intel Ledger")
        for m in w.messages:
            if m["to"] == player.id and int(m["tide"]) >= ctx.tide - 1:
                frm = w.players[m["from"]].name if m["from"] in w.players else "?"
                d.messages.append(f"{frm}: {m['text']}")
        d.open_orders = sum(1 for o in w.market_orders.values() if o.player == player.id)
        d.open_contracts = sum(
            1
            for c in w.contracts.values()
            if player.id in (c.poster, c.hauler) and c.state in ("open", "accepted", "loaded")
        )
        for isl in w.islands_of(player.id):
            pop = ctx.population.get(isl.id)
            prod = ctx.production.get(isl.id)
            led = ctx.ledgers.get(isl.id)
            d.islands.append(
                IslandSummary(
                    island_id=isl.id,
                    name=isl.name,
                    pop_before=pop.pop_before if pop else isl.pop,
                    pop_after=isl.pop,
                    pop_cap=housing_cap(isl, b),
                    happiness=isl.happiness,
                    food_flow=pop.food_flow if pop else 0,
                    food_stock=isl.storage.get("food", 0),
                    treasury_before=ctx.treasury_before.get(isl.id, isl.treasury),
                    treasury_after=isl.treasury,
                    commerce=led.commerce if led else 0,
                    upkeep_paid=led.paid if led else 0,
                    upkeep_unpaid=led.unpaid if led else 0,
                    construction=ctx.construction_spent.get(isl.id, 0),
                    bank_moves=ctx.bank_moves.get(isl.id, 0),
                    gathered=dict(prod.gathered) if prod else {},
                    produced=dict(prod.produced) if prod else {},
                    wasted=dict(prod.wasted) if prod else {},
                    workers_used=prod.workers_used if prod else 0,
                    workers_short=prod.workers_short if prod else 0,
                )
            )
        ctx.dispatches[player.id] = d


def phase_storm(ctx: TideContext) -> None:
    """Storm Turning arrives later; for now: respawns of eliminated captains."""
    for pid, order in ctx.orders_for(13):
        if not ctx.revalidate(pid, order):
            continue
        conquest.respawn(ctx.world, ctx.balance, pid, ctx.tide, ctx.log)


def _noop(ctx: TideContext) -> None:
    return None


PHASE_FUNCS: dict[int, Callable[[TideContext], None]] = {
    0: phase_lock,
    1: phase_diplomacy,
    2: phase_governance,
    3: phase_movement,
    4: phase_detection,
    5: phase_sea_combat,
    6: phase_island_actions,
    7: phase_cargo,
    8: phase_production,
    9: phase_construction,
    10: phase_population,
    11: phase_economy,
    12: _noop,
    13: phase_storm,
    14: phase_reports,
}


def run_tide(
    world: World, balance: Balance, stats: dict[str, Any] | None = None
) -> dict[int, Dispatch]:
    """Advance the world by one Tide in place and return each player's Dispatch.

    If ``stats`` is given, it is filled with world-level numbers for this Tide (used by
    the simulation harness): market fills, fees, production and population results.
    """
    ctx = TideContext(world=world, balance=balance, tide=world.tide + 1)
    for number, _name in PHASES:
        PHASE_FUNCS[number](ctx)
    world.tide = ctx.tide
    tradelog.record(world, ctx.tide, ctx.market_result, ctx.production)
    world.messages = [m for m in world.messages if world.tide - int(m["tide"]) <= 30]
    check_invariants(world)
    if stats is not None:
        stats["market"] = ctx.market_result
        stats["production"] = ctx.production
        stats["population"] = ctx.population
        stats["ledgers"] = ctx.ledgers
        stats["events"] = ctx.log.events
        stats["battles"] = ctx.battles
        stats["raids"] = ctx.raids
    return ctx.dispatches


def check_invariants(world: World) -> None:
    """Cheap sanity checks after every Tide; a failure is a rules bug."""
    for _, isl in sorted(world.islands.items()):
        if isl.pop < 0:
            raise AssertionError(f"island {isl.id} has negative pop")
        if isl.treasury < 0:
            raise AssertionError(f"island {isl.id} has negative treasury")
        for res, v in isl.storage.items():
            if v < 0:
                raise AssertionError(f"island {isl.id} has negative {res}")
    for _, fleet in sorted(world.fleets.items()):
        for res, v in fleet.cargo.items():
            if v < 0:
                raise AssertionError(f"fleet {fleet.id} has negative {res}")
        for s in fleet.ships.values():
            if s.crew < 0:
                raise AssertionError(f"ship {s.id} has negative crew")
