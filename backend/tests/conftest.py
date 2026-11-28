from __future__ import annotations

import pytest

from tidewatch.balance import Balance, load_balance
from tidewatch.model import World
from tidewatch.worldgen import generate_world


@pytest.fixture(scope="session")
def balance() -> Balance:
    return load_balance()


@pytest.fixture
def world(balance: Balance) -> World:
    return generate_world(42, balance, players=3)


def first_player(world: World) -> int:
    return min(world.players)


def home_of(world: World, pid: int):
    home = world.players[pid].home_island
    assert home is not None
    return world.islands[home]
