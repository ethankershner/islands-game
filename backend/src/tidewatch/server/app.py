"""HTTP API for the web client (M5; docs/13 13.1).

A thin layer over the same functions the Player Text Interface (CLI) uses, so the web
client sees exactly what a player may see: own assets, public geography and intel.
Fog of war is applied here, server-side. Nothing hidden is ever serialised.

Local development only for now: the player is chosen by id in the path, with no
accounts. ``TIDEWATCH_DEV=1`` also enables ``POST /api/dev/advance`` to resolve a Tide.
The world on disk stays the source of truth, so the CLI and the server can be used
side by side.
"""

from __future__ import annotations

import os
import threading
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from tidewatch.balance import Balance, load_balance
from tidewatch.engine import store
from tidewatch.fixed import fmt
from tidewatch.hexgrid import disk
from tidewatch.model import World
from tidewatch.rules import blockade, charting, intel, observer, politics, profiles
from tidewatch.rules import orders as ords


class OrderIn(BaseModel):
    order: dict[str, Any]


class MessageIn(BaseModel):
    to: int
    text: str


class BioIn(BaseModel):
    text: str


class OrderResult(BaseModel):
    ok: bool
    errors: list[str]
    pending: list[dict[str, Any]]


class _Game:
    """Loads the world per request (cheap at this scale) under one lock."""

    def __init__(self, world_dir: Path, balance_dir: Path | None) -> None:
        self.world_dir = world_dir
        self.balance: Balance = load_balance(balance_dir) if balance_dir else load_balance()
        self.lock = threading.Lock()

    def load(self) -> World:
        try:
            return store.load_world(self.world_dir)
        except FileNotFoundError as e:
            raise HTTPException(503, str(e)) from e

    def save(self, world: World) -> None:
        store.save_world(self.world_dir, world)


def _does(d: Any) -> str:
    """One line on what a building is for, from its definition."""
    if d.gather is not None:
        where = {"fertility": "fertile land", "fishing": "the fishing grounds"}.get(
            d.gather.source, f"{d.gather.resource} deposits"
        )
        return f"Gathers {d.gather.resource} from {where}."
    if d.process is not None:
        ins = " + ".join(sorted(d.process.inputs))
        outs = " + ".join(sorted(d.process.outputs))
        return f"Turns {ins} into {outs}."
    if d.housing:
        return f"Houses {next(iter(d.housing.values()))} more people."
    if d.docks:
        return "Lets ships dock, load and unload."
    if d.storage:
        return "More storage for goods."
    if d.name == "market":
        return "Opens your own Exchange to other captains, and more commerce."
    if d.commerce_mult is not None:
        return "More commerce: gold from your people."
    return {
        "counting_house": "Moves gold to and from the Bank cheaply.",
        "market": "Opens your own Exchange to other captains.",
        "shipyard": "Builds ships.",
        "barracks": "Trains soldiers and marines.",
        "watchtower": "Sees fleets farther out (intel).",
        "fort": "Coastal guns against raiders.",
    }.get(d.name, f"A {d.category} building.")


def _good_row(w: World, b: Balance, isl: Any, res: str, player: int | None) -> dict[str, Any]:
    """One good's prices at one Exchange (public), plus what the player holds there."""
    from tidewatch.rules.market import company_prices, sellable_at

    orders = [o for o in w.market_orders.values() if o.port == isl.id and o.resource == res]
    bids = sorted((o.price for o in orders if o.side == "buy"), reverse=True)
    asks = sorted(o.price for o in orders if o.side == "sell")
    row: dict[str, Any] = {
        "resource": res,
        "base": fmt(b.base_value[res]),
        "best_bid": fmt(bids[0], 2) if bids else None,
        "best_ask": fmt(asks[0], 2) if asks else None,
    }
    if isl.npc_type == "free_port":
        c_buy, c_sell = company_prices(w, b, isl.id, res)
        row["company_buys"], row["company_sells"] = fmt(c_buy, 2), fmt(c_sell, 2)
    last = w.last_price.get(f"{isl.id}:{res}")
    row["last"] = fmt(last[0], 2) if last else None
    if player is not None:
        row["you_have"] = fmt(sellable_at(w, isl, player, res))
    return row


def _relation(w: World, me: int, other: int) -> str:
    from tidewatch.rules.diplomacy import enemies_of, party_of

    if other == me:
        return "you"
    if party_of(w, other) == party_of(w, me):
        return "ally"
    if other in enemies_of(w, me):
        return "war"
    return "neutral"


def _player(world: World, pid: int) -> None:
    p = world.players.get(pid)
    if p is None or p.kind == "npc":
        raise HTTPException(404, f"no player {pid}")


def create_app(
    world_dir: Path | str | None = None,
    balance_dir: Path | str | None = None,
    static_dir: Path | str | None = None,
    dev: bool | None = None,
) -> FastAPI:
    from tidewatch.cli import _ports, player_view

    wd = Path(world_dir or os.environ.get("TIDEWATCH_WORLD", "worlds/dev"))
    bd = balance_dir or os.environ.get("TIDEWATCH_BALANCE")
    game = _Game(wd, Path(bd) if bd else None)
    dev_mode = dev if dev is not None else os.environ.get("TIDEWATCH_DEV") == "1"
    app = FastAPI(title="Tidewatch", version="0.5.0")

    @app.get("/api/world")
    def world_info() -> dict[str, Any]:
        w = game.load()
        return {
            "tide": w.tide,
            "radius": w.radius,
            "dev": dev_mode,
            "players": [
                {"id": p.id, "name": p.name}
                for _, p in sorted(w.players.items())
                if p.kind != "npc" and p.state != "departed"
            ],
        }

    @app.get("/api/rules")
    def rules() -> dict[str, Any]:
        """Static game data the client needs for menus (public)."""
        b = game.balance
        return {
            "resources": list(b.resources),
            "buildings": {
                k: {
                    "category": d.category,
                    "workers": d.workers,
                    "cost": {r: fmt(v) for r, v in sorted(d.cost.items())},
                    "build_time": d.build_time,
                    "requires": d.requires_building,
                    "does": _does(d),
                    "deposit": d.gather.resource
                    if d.gather is not None and d.gather.source == "deposit"
                    else None,
                }
                for k, d in sorted(b.buildings.items())
            },
            "ships": {
                k: {
                    "speed": fmt(d.speed),
                    "hull": d.hull,
                    "guns": d.guns,
                    "cargo": d.cargo,
                    "crew": d.crew,
                    "marines": d.marines,
                    "colonists": d.colonists,
                    "bombard": d.bombard,
                    "upkeep": fmt(d.upkeep),
                    "role": d.role,
                    "shipyard_level": d.shipyard_level,
                    "cost": {r: fmt(v) for r, v in sorted(d.cost.items())},
                    "build_time": d.build_time,
                }
                for k, d in sorted(b.ships.items())
                if d.requires_faction is None
            },
        }

    @app.get("/api/map")
    def world_map(player: int | None = None) -> dict[str, Any]:
        """Geography: the islands within the Storm Wall, and who owns them.

        With ?player=, only the waters that captain has charted, plus the charted hexes,
        so the client can leave the rest of the world blank.
        """
        from tidewatch.rules.diplomacy import party_name, party_of

        w = game.load()
        known: set[tuple[int, int]] | None = None
        if player is not None:
            _player(w, player)
            known = charting.charted(w, game.balance, player)
        shown = [i for _, i in sorted(w.islands.items()) if known is None or i.hex in known]
        seen = _watched(w, player) if player is not None else None
        sieges: dict[int, int] = {}
        for _, bl in sorted(w.blockades.items()):
            if bl.get("end") is None and (
                seen is None or blockade.visible_to(w, game.balance, bl, player or 0, seen)
            ):
                sieges[int(bl["island"])] = int(bl["id"])
        # The powers whose flags fly on the charted islands (the political chart).
        parties: dict[int, dict[str, Any]] = {}
        for i in shown:
            if i.owner is None or i.npc_type == "free_port" or i.owner not in w.players:
                continue
            pa = party_of(w, i.owner)
            entry = parties.setdefault(
                pa,
                {
                    "id": pa,
                    "name": party_name(w, pa),
                    "faction": pa in w.factions,
                    "relation": _relation(w, player, i.owner) if player is not None else "neutral",
                    "captains": [],
                    "islands": 0,
                },
            )
            entry["islands"] += 1
            if i.owner not in entry["captains"]:
                entry["captains"].append(i.owner)
        return {
            "radius": w.radius,
            "charted": None if known is None else [list(h) for h in sorted(known)],
            "parties": sorted(parties.values(), key=lambda e: (-e["islands"], e["id"])),
            "islands": [
                {
                    "id": i.id,
                    "name": i.name,
                    "hex": [i.q, i.r],
                    "size": i.size,
                    "terrain": i.terrain,
                    "owner": i.owner,
                    "owner_name": w.players[i.owner].name if i.owner in w.players else None,
                    "party": party_of(w, i.owner)
                    if i.owner in w.players and i.npc_type != "free_port"
                    else None,
                    "free_port": i.npc_type == "free_port",
                    "settled": i.settled,
                    "hall_level": i.hall_level,
                    "blockade": sieges.get(i.id),
                }
                for i in shown
            ],
        }

    @app.get("/api/players/{pid}/view")
    def view(pid: int) -> dict[str, Any]:
        w = game.load()
        _player(w, pid)
        v = player_view(w, game.balance, pid)
        v.pop("known_islands", None)
        return v

    @app.get("/api/players/{pid}/dispatch")
    def dispatch(pid: int, tide: int | None = None) -> dict[str, Any]:
        import json

        w = game.load()
        _player(w, pid)
        t = tide if tide is not None else w.tide
        path = store.dispatch_dir(game.world_dir, t) / f"{pid}.json"
        if t < 1 or not path.exists():
            raise HTTPException(404, f"no Dispatch for Tide {t}")
        d = json.loads(path.read_text(encoding="utf-8"))
        d["text"] = store.read_dispatch(game.world_dir, t, pid)
        return d

    @app.get("/api/players/{pid}/intel")
    def intel_ledger(pid: int) -> list[dict[str, Any]]:
        w = game.load()
        _player(w, pid)
        reps = sorted(intel.known_reports(w, pid), key=lambda r: (-int(r["tide"]), int(r["id"])))
        return [intel.client_view(r) for r in reps]

    @app.get("/api/players/{pid}/orders")
    def pending(pid: int) -> list[dict[str, Any]]:
        w = game.load()
        _player(w, pid)
        return list(w.pending_orders.get(pid, []))

    @app.post("/api/players/{pid}/orders/preview")
    def preview(pid: int, body: OrderIn) -> OrderResult:
        w = game.load()
        _player(w, pid)
        errors = ords.validate(w, game.balance, pid, body.order)
        return OrderResult(ok=not errors, errors=errors, pending=w.pending_orders.get(pid, []))

    @app.post("/api/players/{pid}/orders")
    def submit(pid: int, body: OrderIn) -> OrderResult:
        with game.lock:
            w = game.load()
            _player(w, pid)
            errors = ords.validate(w, game.balance, pid, body.order)
            if not errors:
                w.pending_orders.setdefault(pid, []).append(
                    ords.normalize(w, game.balance, body.order)
                )
                game.save(w)
            return OrderResult(ok=not errors, errors=errors, pending=w.pending_orders.get(pid, []))

    @app.delete("/api/players/{pid}/orders/{index}")
    def cancel(pid: int, index: int) -> OrderResult:
        with game.lock:
            w = game.load()
            _player(w, pid)
            mine = w.pending_orders.get(pid, [])
            if not 0 <= index < len(mine):
                raise HTTPException(404, "no such pending order")
            mine.pop(index)
            game.save(w)
            return OrderResult(ok=True, errors=[], pending=mine)

    @app.get("/api/players/{pid}/messages")
    def messages(pid: int) -> list[dict[str, Any]]:
        w = game.load()
        _player(w, pid)
        out = []
        for m in w.messages:
            if pid not in (m["to"], m["from"]):
                continue
            out.append(
                {
                    **m,
                    "from_name": w.players[m["from"]].name if m["from"] in w.players else "?",
                    "to_name": w.players[m["to"]].name if m["to"] in w.players else "?",
                }
            )
        return out[-100:]

    @app.post("/api/players/{pid}/messages")
    def send(pid: int, body: MessageIn) -> dict[str, Any]:
        with game.lock:
            w = game.load()
            _player(w, pid)
            if body.to not in w.players:
                raise HTTPException(404, "no such captain")
            m = {"tide": w.tide, "from": pid, "to": body.to, "text": body.text[:500]}
            w.messages.append(m)
            game.save(w)
            return m

    @app.get("/api/players/{pid}/ports")
    def ports(pid: int) -> list[dict[str, Any]]:
        w = game.load()
        _player(w, pid)
        return _ports(w, pid)

    @app.get("/api/captains")
    def captains() -> list[dict[str, Any]]:
        """Public information only: names, islands, wars, intel reputation."""
        from tidewatch.rules.diplomacy import enemies_of, party_name, party_of

        w = game.load()
        return [
            {
                "id": pid,
                "name": p.name,
                "npc": p.kind == "npc",
                "party": party_name(w, party_of(w, pid)),
                "islands": [i.id for i in w.islands_of(pid)],
                "protected_until": p.protected_until,
                "at_war_with": [w.players[e].name for e in enemies_of(w, pid)],
                "intel_reputation": intel.reputation(w, pid),
            }
            for pid, p in sorted(w.players.items())
            if p.state != "departed"
        ]

    @app.get("/api/ports/{port}/market")
    def market(port: int, player: int | None = None) -> dict[str, Any]:
        from tidewatch.rules.movement import is_trading_port

        w, b = game.load(), game.balance
        isl = w.islands.get(port)
        if isl is None or not is_trading_port(isl):
            raise HTTPException(404, "no Exchange there")
        rows = [_good_row(w, b, isl, res, player) for res in b.resources]
        out: dict[str, Any] = {
            "port": port,
            "name": isl.name,
            "free_port": isl.npc_type == "free_port",
            "goods": rows,
        }
        if player is not None:
            _player(w, player)
            out["your_orders"] = [
                {
                    "id": o.id,
                    "side": o.side,
                    "resource": o.resource,
                    "qty": fmt(o.qty),
                    "price": fmt(o.price, 2),
                    "expires_tide": o.expires_tide,
                }
                for _, o in sorted(w.market_orders.items())
                if o.port == port and o.player == player
            ]
            out["docked"] = [
                f.id for f in w.fleets_of(player) if f.docked_island == port and f.ships
            ]
        return out

    @app.get("/api/captains/{cid}")
    def captain(cid: int, player: int | None = None) -> dict[str, Any]:
        """A captain's public profile: holdings, faction, wars, achievements and bio."""
        w = game.load()
        if cid not in w.players or w.players[cid].state == "departed":
            raise HTTPException(404, f"no captain {cid}")
        known = None
        if player is not None:
            _player(w, player)
            known = charting.charted(w, game.balance, player)
        out = profiles.profile(w, cid, viewer=player, charted=known)
        if player is not None:
            out["relation"] = _relation(w, player, cid)
        return out

    @app.put("/api/players/{pid}/bio")
    def bio(pid: int, body: BioIn) -> dict[str, Any]:
        with game.lock:
            w = game.load()
            _player(w, pid)
            text = profiles.set_bio(w, pid, body.text)
            game.save(w)
            return {"bio": text}

    @app.get("/api/players/{pid}/sight")
    def sight(pid: int) -> dict[str, Any]:
        """Where this captain is watching now: each lookout's place and range (the intel
        chart). Charted waters outside these rings may hide fleets."""
        w = game.load()
        _player(w, pid)
        lookouts = []
        for o in intel.observers(w, game.balance):
            if o.owner != pid:
                continue
            kind, oid = o.key[0], int(o.key[1:])
            if kind == "f":
                name, what = w.fleets[oid].name, "fleet"
            else:
                isl = w.islands[oid]
                towers = [b.level for b in isl.buildings.values() if b.type == "watchtower"]
                name = isl.name
                what = f"watchtower {max(towers)}" if towers else "island"
            lookouts.append({"hex": list(o.hex), "range": o.range, "kind": what, "name": name})
        return {"tide": w.tide, "lookouts": lookouts}

    def _watched(w: World, pid: int) -> set[tuple[int, int]]:
        """Hexes this captain's lookouts watch right now."""
        out: set[tuple[int, int]] = set()
        for o in intel.observers(w, game.balance):
            if o.owner == pid:
                out.update(disk(o.range, o.hex))
        return out

    @app.get("/api/blockades")
    def blockades(player: int | None = None) -> list[dict[str, Any]]:
        """Blockades, ongoing first, then the recently ended. With ?player=, only those
        the captain's party is part of or is watching; without it (dev only), all."""
        w = game.load()
        if player is None and not dev_mode:
            raise HTTPException(400, "player required")
        seen = None
        if player is not None:
            _player(w, player)
            seen = _watched(w, player)
        rows = [
            blockade.summary(w, bl)
            for _, bl in sorted(w.blockades.items())
            if seen is None or blockade.visible_to(w, game.balance, bl, player or 0, seen)
        ]
        return sorted(rows, key=lambda r: (r["end"] is not None, -(r["end"] or r["start"])))

    @app.get("/api/politics")
    def politics_view(
        player: int | None = None, faction: int | None = None, limit: int = 200
    ) -> dict[str, Any]:
        """The political record, newest first: votes with every ballot, decrees, calls to
        war and membership. With ?player=, what that captain may see (their own faction's
        votes, and everyone's public acts) and only their own faction's roster; without it
        (dev only), everything, with each NPC's temperament and latest thinking."""
        w = game.load()
        if player is None and not dev_mode:
            raise HTTPException(400, "player required")
        if player is not None:
            _player(w, player)
        rows = [
            e
            for e in reversed(w.politics)
            if politics.visible(w, e, player) and (faction is None or e.get("party") == faction)
        ][: max(1, min(limit, 600))]
        roster = politics.roster(w)
        if player is not None:
            mine = w.players[player].faction
            roster = [f for f in roster if f["id"] == mine]
            for f in roster:
                for m in f["members"]:
                    m["aggression"] = None
                    m["thinking"] = []
        return {
            "tide": w.tide,
            "record": rows,
            "open": politics.open_votes(w, player),
            "factions": roster,
        }

    @app.get("/api/blockades/{bid}")
    def blockade_detail(bid: int, player: int | None = None) -> dict[str, Any]:
        """One blockade, Tide by Tide: ships and their damage, siege progress, events."""
        w = game.load()
        bl = w.blockades.get(bid)
        if bl is None:
            raise HTTPException(404, "no such blockade")
        if player is None and not dev_mode:
            raise HTTPException(400, "player required")
        if player is not None:
            _player(w, player)
            if not blockade.visible_to(w, game.balance, bl, player, _watched(w, player)):
                raise HTTPException(403, "you have no news of that blockade")
        return blockade.detail(w, game.balance, bl)

    def _price_rows(w: World, resource: str, pid: int | None) -> list[dict[str, Any]]:
        from tidewatch.rules.movement import is_trading_port

        b = game.balance
        if resource not in b.resources:
            raise HTTPException(404, f"no good {resource}")
        if pid is not None:
            known = charting.charted(w, b, pid)
            ports = [p for p in _ports(w, pid) if w.islands[p["id"]].hex in known]
        else:
            ports = [
                {
                    "id": i.id,
                    "name": i.name,
                    "kind": "free_port" if i.npc_type == "free_port" else "trading_port",
                    "hex": [i.q, i.r],
                    "distance": None,
                }
                for _, i in sorted(w.islands.items())
                if is_trading_port(i)
            ]
        return [
            {
                "port": p["id"],
                "name": p["name"],
                "kind": p["kind"],
                "hex": p["hex"],
                "distance": p["distance"],
                **_good_row(w, b, w.islands[p["id"]], resource, pid),
            }
            for p in ports
        ]

    @app.get("/api/players/{pid}/prices")
    def prices(pid: int, resource: str) -> dict[str, Any]:
        """One good's prices at every Exchange the captain knows of (the trade chart)."""
        w = game.load()
        _player(w, pid)
        return {"resource": resource, "ports": _price_rows(w, resource, pid)}

    if dev_mode:

        @app.post("/api/dev/advance")
        def advance(tides: int = 1, archive: bool = True, bots: bool = False) -> dict[str, Any]:
            """Resolve Tides. A watched simulation passes archive=false (no snapshots or
            Dispatch files) and bots=true (scripted test captains play too)."""
            with game.lock:
                w = game.load()
                for _ in range(max(1, min(tides, 50))):
                    store.advance(game.world_dir, w, game.balance, bots=bots, archive=archive)
                return {"tide": w.tide}

        # The observer's god's-eye view, for watching a simulation (dev only: it shows
        # everything, including every fleet and treasury).
        @app.get("/api/observer/summary")
        def observer_summary() -> dict[str, Any]:
            return observer.summary(game.load(), game.balance)

        @app.get("/api/observer/fleets")
        def observer_fleets() -> list[dict[str, Any]]:
            return observer.fleets(game.load(), game.balance)

        @app.get("/api/observer/prices")
        def observer_prices(resource: str) -> dict[str, Any]:
            return {"resource": resource, "ports": _price_rows(game.load(), resource, None)}

        @app.get("/api/observer/trade")
        def observer_trade(tides: int = 50) -> dict[str, Any]:
            from tidewatch.rules import tradelog

            return tradelog.summary(game.load(), max(1, min(tides, tradelog.KEEP)))

    sd = Path(static_dir) if static_dir else None
    if sd is not None and (sd / "index.html").exists():
        app.mount("/assets", StaticFiles(directory=sd / "assets"), name="assets")

        @app.get("/{path:path}", include_in_schema=False)
        def spa(path: str) -> FileResponse:
            f = sd / path
            return FileResponse(f if path and f.is_file() else sd / "index.html")

    return app
