"""The trade ledger: who traded what with whom, and who made the refined goods.

Each Tide adds one entry to ``world.trade_log``:

- ``fills``: Exchange fills summed by (port, good, buyer, seller) as
  ``[port, good, qty, value, buyer, seller]`` (fixed point; 0 is the Mainland Company).
- ``made``: refined goods made that Tide, by owner: ``{pid: {good: qty}}``.

``summary`` reads a window of it for the observer's trade dashboard: how much of the
trade is between captains rather than with the Company, the biggest flows between
captains, and who makes and who buys each good. Only the last ``KEEP`` Tides are kept.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from tidewatch.fixed import Q, mul
from tidewatch.model import World
from tidewatch.rules.market import COMPANY, ClearResult
from tidewatch.rules.production import ProductionResult

KEEP = 120


def record(
    world: World, tide: int, market: ClearResult | None, production: dict[int, ProductionResult]
) -> None:
    rows: dict[tuple[int, str, int, int], list[int]] = {}
    for f in market.fills if market is not None else []:
        k = (f.port, f.resource, f.buyer, f.seller)
        row = rows.setdefault(k, [0, 0])
        row[0] += f.qty
        row[1] += mul(f.qty, f.price)
    made: dict[str, dict[str, int]] = {}
    for iid, prod in sorted(production.items()):
        owner = world.islands[iid].owner if iid in world.islands else None
        if owner is None:
            continue
        for res, q in sorted(prod.produced.items()):
            if q > 0:
                mine = made.setdefault(str(owner), {})
                mine[res] = mine.get(res, 0) + q
    world.trade_log.append(
        {
            "tide": tide,
            "fills": [[p, r, q, v, b, s] for (p, r, b, s), (q, v) in sorted(rows.items())],
            "made": made,
        }
    )
    del world.trade_log[:-KEEP]


def _name(world: World, pid: int) -> str:
    if pid == COMPANY:
        return "the Mainland Company"
    p = world.players.get(pid)
    return p.name if p is not None else f"#{pid}"


def _top(d: dict[int, int], world: World, n: int = 5) -> list[dict[str, Any]]:
    return [
        {"id": pid, "name": _name(world, pid), "qty": q // Q}
        for pid, q in sorted(d.items(), key=lambda kv: (-kv[1], kv[0]))[:n]
        if q >= Q
    ]


def summary(world: World, tides: int = 50) -> dict[str, Any]:
    """The observer's trade dashboard over the last ``tides`` Tides."""
    window = [e for e in world.trade_log if e["tide"] > world.tide - tides]
    company_sold = company_bought = captains = 0
    goods: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    flows: dict[tuple[int, int, str], list[int]] = {}
    makers: dict[str, dict[int, int]] = defaultdict(lambda: defaultdict(int))
    buyers: dict[str, dict[int, int]] = defaultdict(lambda: defaultdict(int))
    sources: dict[str, dict[int, int]] = defaultdict(lambda: defaultdict(int))
    series = []
    for e in window:
        tide_company = tide_captains = 0
        for _port, res, q, v, buyer, seller in e["fills"]:
            g = goods[res]
            if seller == COMPANY:
                company_sold += v
                tide_company += v
                g["company_sold"] += q
            elif buyer == COMPANY:
                company_bought += v
                tide_company += v
                g["company_bought"] += q
            else:
                captains += v
                tide_captains += v
                g["captains"] += q
                g["captains_value"] += v
                flow = flows.setdefault((seller, buyer, res), [0, 0])
                flow[0] += q
                flow[1] += v
            if buyer != COMPANY:
                buyers[res][buyer] += q
                sources[res][seller] += q
        for pid, made in e["made"].items():
            for res, q in made.items():
                goods[res]["made"] += q
                makers[res][int(pid)] += q
        total = tide_company + tide_captains
        series.append(
            {"tide": e["tide"], "share": (100 * tide_captains) // total if total else None}
        )
    total = company_sold + company_bought + captains
    rows = []
    for res in sorted(goods):
        g = goods[res]
        rows.append(
            {
                "resource": res,
                "made": g["made"] // Q,
                "company_sold": g["company_sold"] // Q,
                "company_bought": g["company_bought"] // Q,
                "captains": g["captains"] // Q,
                "captain_price": round(g["captains_value"] / g["captains"], 2)
                if g["captains"]
                else None,
                "makers": _top(makers[res], world),
                "buyers": _top(buyers[res], world),
                "sources": _top(sources[res], world),
            }
        )
    top_flows = [
        {
            "seller": s,
            "seller_name": _name(world, s),
            "buyer": b,
            "buyer_name": _name(world, b),
            "resource": res,
            "qty": q // Q,
            "value": v // Q,
        }
        for (s, b, res), (q, v) in sorted(flows.items(), key=lambda kv: (-kv[1][1], kv[0]))[:15]
    ]
    return {
        "tides": len(window),
        "from_tide": window[0]["tide"] if window else None,
        "company_sold": company_sold // Q,
        "company_bought": company_bought // Q,
        "captains": captains // Q,
        "captain_share": (100 * captains) // total if total else None,
        "series": series,
        "goods": rows,
        "flows": top_flows,
    }
