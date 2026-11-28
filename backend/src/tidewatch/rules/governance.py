"""Governance capacity and overextension (docs/04-islands-and-economy.md 4.6)."""

from __future__ import annotations

from tidewatch.balance import Balance
from tidewatch.model import World


def governance_capacity(world: World, player_id: int, balance: Balance) -> int:
    cap = balance.governance_base_capacity
    for isl in world.islands_of(player_id):
        for level in range(2, isl.hall_level + 1):
            cap += (
                balance.hall_upgrades[level].governance_bonus
                if level in balance.hall_upgrades
                else 0
            )
    return cap


def extra_islands(world: World, player_id: int, balance: Balance) -> int:
    owned = len(world.islands_of(player_id))
    return max(0, owned - governance_capacity(world, player_id, balance))
