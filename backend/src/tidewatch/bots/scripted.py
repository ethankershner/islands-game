"""A simple scripted builder used to exercise the engine (not an NPC Captain).

Each Tide it queues the next affordable building from a fixed plan on its home island
and sends its sloop on short round trips. It submits orders through the normal order
validation, exactly like a player would.
"""

from __future__ import annotations

from typing import Any

from tidewatch.balance import Balance
from tidewatch.hexgrid import disk, distance
from tidewatch.model import Island, World
from tidewatch.rng import Rng
from tidewatch.rules import orders as ords
from tidewatch.rules.buildings import can_pay, level_cost
from tidewatch.rules.movement import is_open_sea

# (building type, how many the bot wants in total)
BUILD_PLAN: tuple[tuple[str, int], ...] = (
    ("lumber_camp", 1),
    ("quarry", 1),
    ("housing", 2),
    ("sawmill", 1),
    ("hemp_field", 1),
    ("resin_tapper", 1),
    ("mine", 1),
    ("warehouse", 1),
    ("housing", 3),
    ("smelter", 1),
    ("weavery", 1),
)


def _count(island: Island, btype: str) -> int:
    built = sum(1 for b in island.buildings.values() if b.type == btype)
    queued = sum(1 for p in island.build_queue if p.kind == "build" and p.target == btype)
    return built + queued


def plan_orders(world: World, balance: Balance, player_id: int) -> list[dict[str, Any]]:
    orders: list[dict[str, Any]] = []
    player = world.players[player_id]
    home = world.islands.get(player.home_island) if player.home_island else None
    if home is None:
        return orders

    if not home.build_queue:
        for btype, want in BUILD_PLAN:
            if _count(home, btype) >= want:
                continue
            order = {"type": "build", "island": home.id, "building": btype}
            if ords.validate(world, balance, player_id, order):
                continue
            if can_pay(home, level_cost(balance.buildings[btype], 1, balance)):
                continue
            orders.append(order)
            break

    rng = Rng(world.seed, world.tide, "bot", player_id)
    for fleet in world.fleets_of(player_id):
        is_sloop = any(s.cls == "sloop" for s in fleet.ships.values())
        if not is_sloop or fleet.path or fleet.docked_island != home.id:
            continue
        if world.tide % 6 != 1:
            continue
        targets = [
            h for h in disk(5, home.hex) if distance(h, home.hex) >= 3 and is_open_sea(world, h)
        ]
        if not targets:
            continue
        dest = rng.choice(targets)
        order = {"type": "move", "fleet": fleet.id, "to": [list(dest), {"island": home.id}]}
        if not ords.validate(world, balance, player_id, order):
            orders.append(order)
    return orders


def submit_bot_orders(world: World, balance: Balance) -> int:
    """Queue orders for every 'test' player. Returns the number of orders queued."""
    n = 0
    for pid, player in sorted(world.players.items()):
        if player.kind != "test":
            continue
        for order in plan_orders(world, balance, pid):
            world.pending_orders.setdefault(pid, []).append(ords.normalize(world, balance, order))
            n += 1
    return n
