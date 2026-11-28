"""Headless simulation runs: a fresh world, N Tides, per-Tide metrics and a report.

Layer 1 of the playtest loop (docs/14 14.4): NPC-only (or NPC + bot) worlds, run fast,
to check the numbers: growth, inflation, trade, starvation, stuck captains.

Output directory::

    metrics.csv     one row per Tide
    report.md       human-readable summary
    world.json      final state (for inspection)
"""

from __future__ import annotations

import csv
import statistics
import time
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from tidewatch.balance import Balance
from tidewatch.engine.runner import step
from tidewatch.fixed import Q
from tidewatch.model import World
from tidewatch.rules.market import COMPANY, ClearResult
from tidewatch.worldgen import generate_world

COLUMNS = (
    "tide",
    "pop",
    "avg_happiness",
    "starving_islands",
    "food_stock",
    "gold_treasury",
    "gold_bank",
    "gold_escrow",
    "gold_total",
    "commerce",
    "upkeep_paid",
    "upkeep_unpaid",
    "company_paid_players",
    "players_paid_company",
    "exchange_fees",
    "fills_company",
    "fills_p2p",
    "buildings",
    "hall_l2_plus",
    "open_orders",
    "freight_open",
    "freight_delivered_total",
    "freight_late_total",
    "order_events",
    "wars",
    "battles",
    "ships_lost",
    "raids",
    "raids_won",
    "islands_taken_total",
    "departed_total",
    "warships",
    "faction_treasury",
    "seconds",
)


@dataclass
class SimResult:
    rows: list[dict[str, Any]] = field(default_factory=list)
    world: World | None = None
    elapsed: float = 0.0
    freight_delivered: int = 0
    freight_late: int = 0
    freight_expired: int = 0


def _gold_escrow(world: World) -> int:
    buys = sum(o.escrow for o in world.market_orders.values() if o.side == "buy")
    freight = sum(
        c.reward + (c.collateral if c.state in ("accepted", "loaded") else 0)
        for c in world.contracts.values()
        if c.state in ("open", "accepted", "loaded")
    )
    return buys + freight


def _row(
    world: World, stats: dict[str, Any], seconds: float, res: SimResult, npc_orders: int
) -> dict[str, Any]:
    owned = [i for _, i in sorted(world.islands.items()) if i.owner is not None]
    market: ClearResult | None = stats.get("market")
    paid_players = paid_company = p2p = comp = 0
    fees = 0
    if market is not None:
        fees = market.fees
        for f in market.fills:
            value = f.qty * f.price // Q
            if f.buyer == COMPANY:
                paid_players += value
                comp += 1
            elif f.seller == COMPANY:
                paid_company += value
                comp += 1
            else:
                p2p += 1
    ledgers = stats.get("ledgers", {})
    pops = stats.get("population", {})
    treasury = sum(i.treasury for i in owned)
    bank = sum(p.bank_gold for p in world.players.values()) + sum(
        f.treasury for f in world.factions.values()
    )  # Bank accounts, including faction treasuries
    escrow = _gold_escrow(world)
    return {
        "tide": world.tide,
        "pop": sum(i.pop for i in owned),
        "avg_happiness": round(statistics.mean(i.happiness for i in owned), 1) if owned else 0,
        "starving_islands": sum(1 for p in pops.values() if p.starving),
        "food_stock": sum(i.storage.get("food", 0) for i in owned) // Q,
        "gold_treasury": treasury // Q,
        "gold_bank": bank // Q,
        "gold_escrow": escrow // Q,
        "gold_total": (treasury + bank + escrow) // Q,
        "commerce": sum(led.commerce for led in ledgers.values()) // Q,
        "upkeep_paid": sum(led.paid for led in ledgers.values()) // Q,
        "upkeep_unpaid": sum(led.unpaid for led in ledgers.values()) // Q,
        "company_paid_players": paid_players // Q,
        "players_paid_company": paid_company // Q,
        "exchange_fees": fees // Q,
        "fills_company": comp,
        "fills_p2p": p2p,
        "buildings": sum(len(i.buildings) for i in owned),
        "hall_l2_plus": sum(1 for i in owned if i.hall_level >= 2),
        "open_orders": len(world.market_orders),
        "freight_open": sum(1 for c in world.contracts.values() if c.state == "open"),
        "freight_delivered_total": res.freight_delivered,
        "freight_late_total": res.freight_late,
        "order_events": npc_orders,
        "wars": len(world.wars),
        "battles": len(stats.get("battles", [])),
        "ships_lost": sum(o.ships_lost_a + o.ships_lost_b for o in stats.get("battles", [])),
        "raids": len(stats.get("raids", [])),
        "raids_won": sum(1 for r in stats.get("raids", []) if r.won),
        "islands_taken_total": sum(1 for c in world.chronicle if c.get("kind") == "island_taken"),
        "departed_total": sum(1 for p in world.players.values() if p.state == "departed"),
        "warships": sum(
            len(f.ships)
            for f in world.fleets.values()
            if any(
                s.cls in ("sloop", "brigantine", "frigate", "galleon", "ship_of_the_line")
                for s in f.ships.values()
            )
            and not any(s.cls == "merchantman" for s in f.ships.values())
        ),
        "faction_treasury": sum(f.treasury for f in world.factions.values()) // Q,
        "seconds": round(seconds, 3),
    }


def run_sim(seed: int, balance: Balance, tides: int, npcs: int = 40, bots: int = 0) -> SimResult:
    world = generate_world(seed, balance, players=bots, npcs=npcs)
    res = SimResult()
    start = time.perf_counter()
    for _ in range(tides):
        t0 = time.perf_counter()
        stats: dict[str, Any] = {}
        before = {cid: c.state for cid, c in world.contracts.items()}
        step(world, balance, bots=bots > 0, stats=stats)
        for cid, c in world.contracts.items():
            if before.get(cid) != c.state:
                if c.state == "delivered":
                    res.freight_delivered += 1
                elif c.state == "late":
                    res.freight_late += 1
                elif c.state == "expired":
                    res.freight_expired += 1
        npc_orders = sum(1 for e in stats.get("events", []) if e.category == "orders")
        res.rows.append(_row(world, stats, time.perf_counter() - t0, res, npc_orders))
    res.elapsed = time.perf_counter() - start
    res.world = world
    return res


# --- reporting ------------------------------------------------------------------------


def _pct(a: float, b: float) -> str:
    return f"{(100 * a / b):.0f}%" if b else "-"


def _spread(values: list[int]) -> str:
    if not values:
        return "-"
    return f"{min(values)} / {int(statistics.median(values))} / {max(values)}"


def write_report(
    res: SimResult, balance: Balance, out: Path, seed: int, npcs: int, bots: int
) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    with (out / "metrics.csv").open("w", newline="", encoding="utf-8") as fh:
        fieldnames: list[str] = list(COLUMNS)
        writer: csv.DictWriter[str] = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for row in res.rows:
            writer.writerow(row)
    assert res.world is not None
    world = res.world
    (out / "world.json").write_text(world.to_json(), encoding="utf-8", newline="\n")

    rows = res.rows
    first, last = rows[0], rows[-1]
    marks = sorted(
        {1, *[t for t in (10, 25, 50, 100, 150, 200, 300, 500) if t <= len(rows)], len(rows)}
    )
    keys = (
        "pop",
        "avg_happiness",
        "buildings",
        "hall_l2_plus",
        "gold_total",
        "freight_delivered_total",
        "wars",
        "warships",
        "islands_taken_total",
        "departed_total",
        "faction_treasury",
    )

    def total(col: str) -> int:
        return sum(int(r[col]) for r in rows)

    npc_players = [p for p in world.players.values() if p.kind == "npc"]
    homes = [world.islands[p.home_island] for p in npc_players if p.home_island]
    pops = [i.pop for i in homes]
    wealth = [
        (p.bank_gold + sum(i.treasury for i in world.islands_of(p.id))) // Q for p in npc_players
    ]
    blds = Counter(b.type for i in homes for b in i.buildings.values())
    halls = Counter(i.hall_level for i in homes)
    archetypes = Counter(p.npc["archetype"] for p in npc_players if p.npc)
    stuck = [
        p.name for p in npc_players if p.npc and not p.npc.get("memory", {}).get("last_reasons")
    ]
    starving_tides = sum(1 for r in rows if int(r["starving_islands"]) > 0)

    prices: dict[str, list[float]] = {}
    for k, (price, _t, _v) in world.last_price.items():
        res_name = k.split(":", 1)[1]
        prices.setdefault(res_name, []).append(price / Q)

    per_tide_ms = 1000 * res.elapsed / max(1, len(rows))
    fills_c, fills_p = total("fills_company"), total("fills_p2p")
    lines = [
        f"# Simulation report: seed {seed}, {len(rows)} Tides",
        "",
        f"- Captains: {npcs} NPC Captains ({dict(archetypes)}), {bots} scripted bots",
        f"- World: {len(world.islands)} islands, {len(world.free_ports())} Free Ports",
        f"- Balance version: `{balance.version}`",
        f"- Run time: {res.elapsed:.1f}s ({per_tide_ms:.0f} ms per Tide)",
        "",
        "## Over time",
        "",
        "| Tide | " + " | ".join(keys) + " |",
        "|" + "---|" * (len(keys) + 1),
    ]
    for t in marks:
        r = rows[t - 1]
        lines.append(f"| {t} | " + " | ".join(str(r[k]) for k in keys) + " |")

    lines += [
        "",
        "## Gold flows (whole run)",
        "",
        f"- Commerce income: {total('commerce')}",
        f"- Upkeep paid: {total('upkeep_paid')} (unpaid: {total('upkeep_unpaid')})",
        f"- Mainland Company paid players: {total('company_paid_players')}",
        f"- Players paid the Company: {total('players_paid_company')}",
        f"- Exchange fees: {total('exchange_fees')}",
        f"- Gold in the world: {first['gold_total']} at Tide 1 -> "
        f"{last['gold_total']} at Tide {last['tide']}",
        "",
        "## Trade",
        "",
        f"- Exchange fills: {fills_c} with the Company, {fills_p} between captains "
        f"({_pct(fills_p, fills_c + fills_p)} player-to-player)",
        f"- Freight: {res.freight_delivered} delivered, {res.freight_late} late, "
        f"{res.freight_expired} expired",
        "- Last traded prices (min-max across ports, vs base value):",
    ]
    for r_name in balance.resources:
        if r_name in prices:
            ps = prices[r_name]
            base = balance.base_value[r_name] / Q
            lines.append(f"  - {r_name}: {min(ps):.2f}-{max(ps):.2f} (base {base:g})")

    wars_declared = sum(1 for c in world.chronicle if c.get("kind") == "war_declared")
    peaces = sum(1 for c in world.chronicle if c.get("kind") == "peace")
    lines += [
        "",
        "## Conflict",
        "",
        f"- Wars declared: {wars_declared}; peace made: {peaces}; "
        f"wars still active: {len(world.wars)}",
        f"- Battles: {total('battles')} (ships lost: {total('ships_lost')})",
        f"- Raids: {total('raids')} ({total('raids_won')} succeeded)",
        f"- Islands taken: {last['islands_taken_total']}; NPC Captains driven out: "
        f"{last['departed_total']}",
        f"- Warships afloat at the end: {last['warships']}",
        f"- Colonies founded: {sum(1 for c in world.chronicle if c.get('kind') == 'colony')}",
    ]
    lines += [
        "",
        "## NPC Captains at the end",
        "",
        f"- Home pop (min / median / max): {_spread(pops)}",
        f"- Wealth in gold (min / median / max): {_spread(wealth)}",
        f"- Hall levels: {dict(sorted(halls.items()))}",
        f"- Buildings: {dict(blds.most_common())}",
        f"- Tides with any starving island: {starving_tides}",
        f"- NPCs with no plan last Tide: {len(stuck)}",
        "",
    ]
    report = out / "report.md"
    report.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return report
