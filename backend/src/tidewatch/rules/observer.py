"""The observer's view: the whole world at once, for watching a simulation run.

This is a god's-eye view for tuning, never shown to a player: it includes every fleet,
treasury and stockpile. The server only offers it in dev mode (``serve --dev``).
"""

from __future__ import annotations

from typing import Any

from tidewatch.balance import Balance
from tidewatch.fixed import fmt
from tidewatch.model import World
from tidewatch.rules.diplomacy import party_name, party_of
from tidewatch.rules.intel import flagship
from tidewatch.rules.market import company_prices

WARSHIP_GUNS = 10  # brigantine and up
MERCHANT_CARGO = 100


def _ship_kind(balance: Balance, cls: str) -> str:
    d = balance.ships[cls]
    if d.guns >= WARSHIP_GUNS:
        return "warship"
    if d.cargo >= MERCHANT_CARGO:
        return "merchant"
    return "other"


def fleets(world: World, balance: Balance) -> list[dict[str, Any]]:
    """Every fleet afloat, with its owner's party and what it's made of."""
    out = []
    for _, f in sorted(world.fleets.items()):
        if not f.ships or f.owner not in world.players:
            continue
        kinds = [_ship_kind(balance, s.cls) for s in f.ships.values()]
        out.append(
            {
                "id": f.id,
                "owner": f.owner,
                "owner_name": world.players[f.owner].name,
                "party": party_of(world, f.owner),
                "hex": [f.q, f.r],
                "docked": f.docked_island,
                "ships": len(kinds),
                "warships": kinds.count("warship"),
                "merchants": kinds.count("merchant"),
                "classes": [s.cls for _, s in sorted(f.ships.items())],
                "flagship": flagship([s.cls for s in f.ships.values()], balance),
                "hull_pct": sum(s.hull for s in f.ships.values())
                * 100
                // max(1, sum(balance.ships[s.cls].hull for s in f.ships.values())),
                "marines": f.marines,
                "stance": f.stance,
                "heading": list(f.path[-1]) if f.path else None,
                "mission": (f.mission or {}).get("type"),
            }
        )
    return out


def summary(world: World, balance: Balance) -> dict[str, Any]:
    """One Tide's state of the world: each power's strength, wars, events and prices."""
    powers: dict[int, dict[str, Any]] = {}

    def power(pid: int) -> dict[str, Any]:
        pa = party_of(world, pid)
        return powers.setdefault(
            pa,
            {
                "party": pa,
                "name": party_name(world, pa),
                "faction": pa in world.factions,
                "captains": set(),
                "islands": 0,
                "towns": 0,
                "pop": 0,
                "gold": 0,
                "fleets": 0,
                "ships": 0,
                "warships": 0,
                "merchants": 0,
            },
        )

    for pid, p in sorted(world.players.items()):
        if p.state == "departed":
            continue
        held = world.islands_of(pid)
        if not held and not world.fleets_of(pid):
            continue
        e = power(pid)
        e["captains"].add(pid)
        e["gold"] += p.bank_gold
        for i in held:
            if i.npc_type == "free_port":
                continue
            e["islands"] += 1
            e["towns"] += 1 if i.settled else 0
            e["pop"] += i.pop
            e["gold"] += i.treasury
    for f in fleets(world, balance):
        e = power(f["owner"])
        e["fleets"] += 1
        e["ships"] += f["ships"]
        e["warships"] += f["warships"]
        e["merchants"] += f["merchants"]
    rows = []
    for e in powers.values():
        if e["islands"] == 0 and e["ships"] == 0:
            continue
        rows.append({**e, "captains": len(e["captains"]), "gold": int(e["gold"] // 1000)})
    rows.sort(key=lambda e: (-e["islands"], -e["pop"], e["party"]))

    wars = []
    for k, v in sorted(world.wars.items()):
        a, b = (int(x) for x in k.split(":"))
        wars.append(
            {
                "a": a,
                "b": b,
                "a_name": party_name(world, a),
                "b_name": party_name(world, b),
                "since": int(v.get("since", 0)),
            }
        )

    ports = world.free_ports()
    prices: dict[str, Any] = {}
    for res in balance.resources:
        sells = [company_prices(world, balance, p.id, res)[1] for p in ports]
        traded = [
            v
            for k, v in world.last_price.items()
            if k.endswith(f":{res}") and len(v) > 2 and int(v[1]) == world.tide
        ]
        prices[res] = {
            "company_sells": fmt(sum(sells) // len(sells), 2) if sells else None,
            "volume": fmt(sum(int(v[2]) for v in traded)),
        }
    open_orders = sum(1 for o in world.market_orders.values() if o.player != 0)

    return {
        "tide": world.tide,
        "powers": rows,
        "wars": wars,
        "factions": [
            {"id": f.id, "name": f.name, "type": f.type, "members": len(f.members)}
            for _, f in sorted(world.factions.items())
            if f.state != "dissolved"
        ],
        "chronicle": world.chronicle[-40:],
        "totals": {
            "pop": sum(e["pop"] for e in rows),
            "gold": sum(e["gold"] for e in rows),
            "islands_held": sum(e["islands"] for e in rows),
            "islands": len(world.islands),
            "ships": sum(e["ships"] for e in rows),
            "warships": sum(e["warships"] for e in rows),
            "open_orders": open_orders,
        },
        "prices": prices,
    }
