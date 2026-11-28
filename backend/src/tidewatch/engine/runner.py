"""One full Tide step: computer players plan, then the Tide resolves.

The Tide Engine (``engine.tide``) only resolves orders. Planning for NPC Captains (and,
optionally, the scripted test bots) happens here, just before lock, through the same
order validation that human players use (docs/02 2.4, docs/10 10.0).
"""

from __future__ import annotations

from typing import Any

from tidewatch.balance import Balance
from tidewatch.bots.scripted import submit_bot_orders
from tidewatch.engine.dispatch import Dispatch
from tidewatch.engine.tide import run_tide
from tidewatch.model import World
from tidewatch.npc.planner import submit_npc_orders


def step(
    world: World, balance: Balance, bots: bool = False, stats: dict[str, Any] | None = None
) -> dict[int, Dispatch]:
    submit_npc_orders(world, balance)
    if bots:
        submit_bot_orders(world, balance)
    return run_tide(world, balance, stats)
