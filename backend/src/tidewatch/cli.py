"""Command-line world runner and Player Text Interface (docs/13 13.7).

Examples::

    tidewatch new-world --world worlds/test --seed 42 --players 3
    tidewatch advance 10 --world worlds/test --bots
    tidewatch dispatch 92 --world worlds/test
    tidewatch view 92 --world worlds/test
    tidewatch orders 92 my_orders.json --world worlds/test
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from tidewatch.balance import Balance, load_balance
from tidewatch.engine import store
from tidewatch.fixed import fmt
from tidewatch.hexgrid import distance
from tidewatch.model import World
from tidewatch.rules import orders as ords
from tidewatch.rules.buildings import housing_cap, slots_total, slots_used, storage_cap
from tidewatch.rules.construction import describe
from tidewatch.rules.market import company_prices
from tidewatch.rules.movement import fleet_speed, is_trading_port
from tidewatch.worldgen import generate_world

DEFAULT_WORLD = Path("worlds/default")


def _balance(args: argparse.Namespace) -> Balance:
    return load_balance(args.balance) if args.balance else load_balance()


def _load(args: argparse.Namespace) -> tuple[World, Balance]:
    world = store.load_world(Path(args.world))
    balance = _balance(args)
    if world.balance_version != balance.version:
        print(
            f"note: balance data changed since world creation "
            f"({world.balance_version} -> {balance.version})",
            file=sys.stderr,
        )
    return world, balance


def cmd_new_world(args: argparse.Namespace) -> int:
    wdir = Path(args.world)
    if (wdir / store.WORLD_FILE).exists() and not args.force:
        print(f"a world already exists at {wdir}; use --force to replace it", file=sys.stderr)
        return 1
    balance = _balance(args)
    seats = args.npcs if args.npcs is not None else int(balance.worldgen["spawn"]["default_seats"])
    world = generate_world(args.seed, balance, players=args.players, npcs=seats)
    store.save_world(wdir, world)
    print(
        f"Created world at {wdir}: seed {world.seed}, {len(world.islands)} islands, "
        f"{len(world.players)} captains ({world.seats} NPC seats), "
        f"{len(world.free_ports())} Free Ports"
    )
    for _, p in sorted(world.players.items()):
        if p.kind == "npc":
            continue
        home = world.islands[p.home_island] if p.home_island else None
        print(f"  player {p.id}: {p.name} ({p.kind}) on {home.name if home else '-'}")
    return 0


def cmd_advance(args: argparse.Namespace) -> int:
    wdir = Path(args.world)
    world, balance = _load(args)
    for _ in range(args.tides):
        dispatches = store.advance(wdir, world, balance, bots=args.bots)
        if not args.quiet:
            crit = sum(1 for d in dispatches.values() for e in d.events if e.category == "critical")
            print(f"Tide {world.tide} resolved ({crit} critical items across all players)")
    if args.quiet:
        print(f"Advanced to Tide {world.tide}")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    world, balance = _load(args)
    print(
        f"Tide {world.tide}, seed {world.seed}, radius {world.radius}, "
        f"{len(world.islands)} islands, balance {balance.version}"
    )
    for _, p in sorted(world.players.items()):
        isls = world.islands_of(p.id)
        pop = sum(i.pop for i in isls)
        gold = sum(i.treasury for i in isls)
        pending = len(world.pending_orders.get(p.id, []))
        print(
            f"  {p.id:>4} {p.name:<14} {p.kind:<5} islands {len(isls)} pop {pop} "
            f"gold {fmt(gold)} fleets {len(world.fleets_of(p.id))} pending orders {pending}"
        )
    return 0


def cmd_dispatch(args: argparse.Namespace) -> int:
    world, _ = _load(args)
    tide = args.tide if args.tide is not None else world.tide
    if tide < 1:
        print("no Tide has resolved yet", file=sys.stderr)
        return 1
    print(store.read_dispatch(Path(args.world), tide, args.player), end="")
    return 0


def player_view(world: World, balance: Balance, pid: int) -> dict[str, Any]:
    """Everything a player may see (M1: no fog of war yet, so geography is public)."""
    player = world.players[pid]
    islands = []
    for isl in world.islands_of(pid):
        islands.append(
            {
                "id": isl.id,
                "name": isl.name,
                "hex": [isl.q, isl.r],
                "size": isl.size,
                "terrain": isl.terrain,
                "fertility": fmt(isl.fertility, 2),
                "fishing": fmt(isl.fishing, 2),
                "deposits": {k: fmt(v, 2) for k, v in sorted(isl.deposits.items())},
                "hall_level": isl.hall_level,
                "pop": isl.pop,
                "housing_cap": housing_cap(isl, balance),
                "happiness": isl.happiness,
                "treasury": fmt(isl.treasury),
                "slots": f"{slots_used(isl)}/{slots_total(isl, balance)}",
                "storage_cap": fmt(storage_cap(isl, balance)),
                "storage": {k: fmt(v) for k, v in sorted(isl.storage.items()) if v},
                "buildings": [
                    {"id": b.id, "type": b.type, "level": b.level, "workers": b.workers}
                    for _, b in sorted(isl.buildings.items())
                ],
                "build_queue": [
                    describe(p) + (f" ({p.remaining} Tides left)" if p.started else " (waiting)")
                    for p in isl.build_queue
                ],
                "ship_queue": [
                    describe(p) + (f" ({p.remaining} Tides left)" if p.started else " (waiting)")
                    for p in isl.ship_queue
                ],
            }
        )
    fleets = []
    for f in world.fleets_of(pid):
        fleets.append(
            {
                "id": f.id,
                "name": f.name,
                "hex": [f.q, f.r],
                "docked_at": f.docked_island,
                "speed": fmt(fleet_speed(f, balance)),
                "route_remaining": len(f.path),
                "destination": list(f.path[-1]) if f.path else None,
                "ships": [
                    {"id": s.id, "class": s.cls, "name": s.name, "hull": s.hull, "crew": s.crew}
                    for _, s in sorted(f.ships.items())
                ],
                "cargo": {k: fmt(v) for k, v in sorted(f.cargo.items()) if v},
            }
        )
    known = [
        {
            "id": i.id,
            "name": i.name,
            "hex": [i.q, i.r],
            "size": i.size,
            "owner": i.owner,
            "owner_name": world.players[i.owner].name if i.owner in world.players else None,
            "free_port": i.npc_type == "free_port",
            "deposits": sorted(i.deposits),
        }
        for _, i in sorted(world.islands.items())
    ]
    return {
        "tide": world.tide,
        "player": {"id": pid, "name": player.name, "bank_gold": fmt(player.bank_gold)},
        "islands": islands,
        "fleets": fleets,
        "pending_orders": world.pending_orders.get(pid, []),
        "ports": _ports(world, pid),
        "known_islands": known,
    }


def _ports(world: World, pid: int) -> list[dict[str, Any]]:
    """Free Ports and trading ports, nearest to the player's home first."""
    player = world.players[pid]
    home = world.islands.get(player.home_island) if player.home_island else None
    out = []
    for _, isl in sorted(world.islands.items()):
        if isl.npc_type == "free_port":
            kind = "free_port"
        elif is_trading_port(isl):
            kind = "own_market" if isl.owner == pid else "trading_port"
        else:
            continue
        out.append(
            {
                "id": isl.id,
                "name": isl.name,
                "kind": kind,
                "hex": [isl.q, isl.r],
                "distance": distance(home.hex, isl.hex) if home else None,
                "your_goods_here": {
                    k: fmt(v) for k, v in sorted(world.storage_at(isl, pid).items()) if v
                }
                if isl.owner != pid
                else {},
            }
        )
    out.sort(key=lambda p: (p["distance"] if p["distance"] is not None else 0, p["id"]))
    return out


def cmd_captains(args: argparse.Namespace) -> int:
    """Public information about every captain: who they are, what they own, their wars."""
    from tidewatch.rules.diplomacy import enemies_of

    world, _ = _load(args)
    me = world.players.get(args.player) if args.player is not None else None
    home = world.islands.get(me.home_island) if me and me.home_island else None
    rows = []
    for pid, p in sorted(world.players.items()):
        if p.state == "departed" and not args.all:
            continue
        isls = world.islands_of(pid)
        near = min((distance(home.hex, i.hex) for i in isls), default=None) if home else None
        rows.append((near if near is not None else 999, pid, p, isls))
    rows.sort(key=lambda r: (r[0], r[1]))
    print(f"{'id':>4} {'captain':<16} {'kind':<5} {'dist':>4} {'protected':>9}  islands / wars")
    for near, pid, p, isls in rows:
        kind = "NPC" if p.kind == "npc" else "human"
        prot = f"T{p.protected_until}" if p.protected_until > world.tide else "-"
        wars = [world.players[e].name for e in enemies_of(world, pid)]
        names = ", ".join(i.name for i in isls) or f"({p.state})"
        dist = "" if near == 999 else str(near)
        line = f"{pid:>4} {p.name:<16} {kind:<5} {dist:>4} {prot:>9}  {names}"
        if wars:
            line += f"  | at war with: {', '.join(wars)}"
        print(line)
    return 0


def cmd_market(args: argparse.Namespace) -> int:
    world, balance = _load(args)
    port = world.islands.get(args.port)
    if port is None or not is_trading_port(port):
        print(f"island {args.port} has no Exchange", file=sys.stderr)
        return 1
    print(f"Exchange at {port.name} (island {port.id}) - Tide {world.tide}")
    resources = [args.resource] if args.resource else list(balance.resources)
    is_fp = port.npc_type == "free_port"
    header = f"{'good':<8} {'base':>5}"
    if is_fp:
        header += f" {'Co. buys':>9} {'Co. sells':>9}"
    header += f" {'last':>7} {'tide':>5} {'best bid':>14} {'best ask':>14}"
    print(header)
    for res in resources:
        orders = [
            o for o in world.market_orders.values() if o.port == port.id and o.resource == res
        ]
        bids = sorted((o for o in orders if o.side == "buy"), key=lambda o: -o.price)
        asks = sorted((o for o in orders if o.side == "sell"), key=lambda o: o.price)
        line = f"{res:<8} {fmt(balance.base_value[res]):>5}"
        if is_fp:
            c_buy, c_sell = company_prices(world, balance, port.id, res)
            line += f" {fmt(c_buy, 2):>9} {fmt(c_sell, 2):>9}"
        last = world.last_price.get(f"{port.id}:{res}")
        line += f" {fmt(last[0], 2) if last else '-':>7} {last[1] if last else '-':>5}"
        bid = f"{fmt(bids[0].price, 2)} x{fmt(bids[0].qty)}" if bids else "-"
        ask = f"{fmt(asks[0].price, 2)} x{fmt(asks[0].qty)}" if asks else "-"
        print(line + f" {bid:>14} {ask:>14}")
    if args.player is not None:
        mine = [
            o for o in world.market_orders.values() if o.port == port.id and o.player == args.player
        ]
        print(f"\nYour open orders here: {len(mine)}")
        for o in sorted(mine, key=lambda o: o.id):
            print(
                f"  #{o.id} {o.side} {fmt(o.qty)} {o.resource} at {fmt(o.price, 2)} "
                f"(expires Tide {o.expires_tide})"
            )
    if is_fp:
        print(
            "\nThe Mainland Company trades up to "
            f"{balance.market['mainland_company']['volume_per_tide']} units per good per Tide here."
        )
    return 0


def cmd_view(args: argparse.Namespace) -> int:
    world, balance = _load(args)
    if args.player not in world.players:
        print(f"no such player {args.player}", file=sys.stderr)
        return 1
    view = player_view(world, balance, args.player)
    if not args.all_islands:
        view.pop("known_islands")
    print(json.dumps(view, indent=2, ensure_ascii=False))
    return 0


def cmd_orders(args: argparse.Namespace) -> int:
    wdir = Path(args.world)
    world, balance = _load(args)
    if args.player not in world.players:
        print(f"no such player {args.player}", file=sys.stderr)
        return 1
    raw = json.loads(Path(args.file).read_text(encoding="utf-8"))
    orders = raw if isinstance(raw, list) else [raw]
    ok = 0
    for i, order in enumerate(orders):
        errors = ords.validate(world, balance, args.player, order)
        if errors:
            print(f"order {i + 1} rejected: {'; '.join(errors)}")
            continue
        ok += 1
        if not args.dry_run:
            world.pending_orders.setdefault(args.player, []).append(
                ords.normalize(world, balance, order)
            )
        print(f"order {i + 1} OK: {order.get('type')}")
    if not args.dry_run:
        store.save_world(wdir, world)
    print(f"{ok}/{len(orders)} orders {'valid' if args.dry_run else 'queued for the next Tide'}")
    return 0 if ok == len(orders) else 2


def cmd_clear_orders(args: argparse.Namespace) -> int:
    wdir = Path(args.world)
    world, _ = _load(args)
    n = len(world.pending_orders.pop(args.player, []))
    store.save_world(wdir, world)
    print(f"cleared {n} pending orders for player {args.player}")
    return 0


def cmd_sim(args: argparse.Namespace) -> int:
    from tidewatch.analysis.sim import run_sim, write_report

    balance = _balance(args)
    seats = args.npcs if args.npcs is not None else int(balance.worldgen["spawn"]["default_seats"])
    res = run_sim(args.seed, balance, args.tides, npcs=seats, bots=args.bots)
    out = Path(args.out) if args.out else Path(f"../playtests/sims/seed{args.seed}-t{args.tides}")
    report = write_report(res, balance, out, args.seed, seats, args.bots)
    print(f"Simulated {args.tides} Tides in {res.elapsed:.1f}s -> {report}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="tidewatch", description="Tidewatch world runner")
    parser.add_argument("--world", default=str(DEFAULT_WORLD), help="world directory")
    parser.add_argument("--balance", default=None, help="balance data directory")
    sub = parser.add_subparsers(dest="command", required=True)

    def add(name: str, help_text: str) -> argparse.ArgumentParser:
        p = sub.add_parser(name, help=help_text)
        # Allow --world/--balance after the subcommand too.
        p.add_argument("--world", default=argparse.SUPPRESS, help="world directory")
        p.add_argument("--balance", default=argparse.SUPPRESS, help="balance data directory")
        return p

    p = add("new-world", "generate a new world")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--players", type=int, default=3, help="number of scripted test players")
    p.add_argument("--npcs", type=int, default=None, help="NPC Captain seats (default 40)")
    p.add_argument("--force", action="store_true")
    p.set_defaults(func=cmd_new_world)

    p = add("advance", "resolve Tides")
    p.add_argument("tides", type=int, nargs="?", default=1)
    p.add_argument("--bots", action="store_true", help="let scripted test players submit orders")
    p.add_argument("--quiet", action="store_true")
    p.set_defaults(func=cmd_advance)

    p = add("status", "world summary")
    p.set_defaults(func=cmd_status)

    p = add("dispatch", "show a player's Dispatch")
    p.add_argument("player", type=int)
    p.add_argument("--tide", type=int, default=None)
    p.set_defaults(func=cmd_dispatch)

    p = add("view", "show what a player can see, as JSON")
    p.add_argument("player", type=int)
    p.add_argument("--all-islands", action="store_true", help="include the public island list")
    p.set_defaults(func=cmd_view)

    p = add("orders", "validate and queue orders from a JSON file")
    p.add_argument("player", type=int)
    p.add_argument("file")
    p.add_argument("--dry-run", action="store_true", help="validate only")
    p.set_defaults(func=cmd_orders)

    p = add("captains", "list captains (public info), nearest first if --player is given")
    p.add_argument("--player", type=int, default=None)
    p.add_argument("--all", action="store_true", help="include captains who left the world")
    p.set_defaults(func=cmd_captains)

    p = add("market", "show prices and the order book at a port")
    p.add_argument("port", type=int)
    p.add_argument("--resource", default=None)
    p.add_argument("--player", type=int, default=None, help="also list this player's orders")
    p.set_defaults(func=cmd_market)

    p = add("sim", "run a headless simulation and write a report")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--tides", type=int, default=200)
    p.add_argument("--npcs", type=int, default=None, help="NPC Captain seats (default 40)")
    p.add_argument("--bots", type=int, default=0, help="scripted test players")
    p.add_argument("--out", default=None, help="output directory")
    p.set_defaults(func=cmd_sim)

    p = add("clear-orders", "drop a player's pending orders")
    p.add_argument("player", type=int)
    p.set_defaults(func=cmd_clear_orders)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except FileNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
