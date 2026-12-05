"""The observer's view: the whole world at once, for watching a simulation run.

This is a god's-eye view for tuning, never shown to a player: it includes every fleet,
treasury and stockpile. The server only offers it in dev mode (``serve --dev``).
"""

from __future__ import annotations

from typing import Any

from tidewatch.balance import Balance
from tidewatch.fixed import Q, fmt
from tidewatch.model import Fleet, World
from tidewatch.rules.diplomacy import party_name, party_of
from tidewatch.rules.intel import flagship
from tidewatch.rules.market import company_prices
from tidewatch.rules.orders import cargo_capacity

WARSHIP_GUNS = 10  # brigantine and up
MERCHANT_CARGO = 100


def _ship_kind(balance: Balance, cls: str) -> str:
    d = balance.ships[cls]
    if d.guns >= WARSHIP_GUNS:
        return "warship"
    if d.cargo >= MERCHANT_CARGO:
        return "merchant"
    return "other"


def _goods(goods: dict[str, int], top: int = 3) -> str:
    """ "80 timber, 40 stone and 2 more" (largest first)."""
    items = sorted(((q, r) for r, q in goods.items() if q >= Q), reverse=True)
    words = [f"{q // Q} {r}" for q, r in items[:top]]
    more = len(items) - top
    text = ", ".join(words)
    return f"{text} and {more} more" if more > 0 else text


def voyage(world: World, f: Fleet) -> dict[str, Any] | None:
    """What a fleet is doing with its hold, in words, and where it's bound: a freight
    contract, an NPC's trade run, or just a course. None for fleets on other business."""
    name = {i.id: i.name for i in world.islands.values()}
    dest = None
    if f.path:
        end = tuple(f.path[-1])
        dest = next((i for i in world.islands.values() if (i.q, i.r) == end), None)
    carrying = _goods(f.cargo)
    for _, c in sorted(world.contracts.items()):
        if c.fleet != f.id or c.state not in ("accepted", "loaded"):
            continue
        poster = world.players[c.poster].name if c.poster in world.players else "someone"
        what = _goods(c.goods) or carrying or "goods"
        if c.state == "accepted":
            text = f"to {name.get(c.origin, '?')} to collect {poster}'s freight ({what})"
        else:
            text = f"hauling {what} for {poster} to {name.get(c.dest, '?')}"
        return {
            "kind": "freight",
            "text": f"{text}: {fmt(c.reward)} gold on delivery by Tide {c.deadline_tide}",
            "to": name.get(c.dest if c.state == "loaded" else c.origin),
        }
    owner = world.players.get(f.owner)
    trip = (owner.npc or {}).get("memory", {}).get("trip", {}) if owner else {}
    is_trader = any(s.cls == "merchantman" for s in f.ships.values())
    if owner and owner.npc and is_trader and trip:
        stage = str(trip.get("stage", "home"))
        port = name.get(int(trip.get("port") or 0), "market")
        wants = _goods(dict(trip.get("wants", {})))
        if stage == "loading":
            text = f"loading {carrying or 'the hold'} for {port}"
        elif stage == "outbound":
            deals = ([f"sell {carrying}"] if carrying else []) + ([f"buy {wants}"] if wants else [])
            text = f"bound for {port}" + (f" to {' and '.join(deals)}" if deals else "")
        elif stage == "at_port":
            text = f"trading at {port}" + (f": buying {wants}" if wants else "")
        elif stage == "inbound":
            text = "homeward" + (f" with {carrying}" if carrying else ", hold empty")
        elif stage.startswith("freight"):
            text = "waiting on a freight contract"
        else:
            text = "in home port" + (f" with {carrying}" if carrying else "")
        home = name.get(owner.home_island or 0)
        to = port if stage in ("loading", "outbound") else home if stage == "inbound" else None
        return {"kind": "trade", "text": text, "to": dest.name if dest else to}
    if carrying or dest is not None:
        text = (f"carrying {carrying}" if carrying else "") + (
            f"{', ' if carrying else ''}bound for {dest.name}" if dest else ""
        )
        return {"kind": "course", "text": text, "to": dest.name if dest else None}
    return None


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
                "cargo": {r: fmt(q) for r, q in sorted(f.cargo.items()) if q > 0},
                "cargo_units": f.cargo_used() // Q,
                "capacity": cargo_capacity(f, balance) // Q,
                "voyage": voyage(world, f),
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
