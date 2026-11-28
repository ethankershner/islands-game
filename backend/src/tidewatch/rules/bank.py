"""The Tidewater Bank (docs/04 4.5): deposits, withdrawals, transfers and fees."""

from __future__ import annotations

from tidewatch.balance import Balance
from tidewatch.fixed import Q, fp, mul
from tidewatch.model import Island, Player, World
from tidewatch.rules.buildings import has_building


def fee(amount: int, balance: Balance, kind: str) -> int:
    return mul(amount, balance.m("bank", f"{kind}_fee"))


def can_reach_bank(island: Island) -> bool:
    """Deposits and withdrawals: a Counting House, or a courier from any Harbor."""
    return has_building(island, "counting_house") or has_building(island, "harbor")


def counter_fee(amount: int, island: Island, balance: Balance, kind: str) -> int:
    """Deposit/withdraw fee: 1% with a Counting House, otherwise the courier fee (3%)."""
    if has_building(island, "counting_house"):
        return fee(amount, balance, kind)
    return mul(amount, balance.m("bank", "courier_fee"))


def deposit(player: Player, island: Island, amount: int, balance: Balance) -> int:
    """Move gold from an island treasury into the Bank. Returns the amount credited."""
    amount = min(amount, island.treasury)
    island.treasury -= amount
    credited = amount - counter_fee(amount, island, balance, "deposit")
    player.bank_gold += credited
    return credited


def withdraw(player: Player, island: Island, amount: int, balance: Balance) -> int:
    """Move gold from the Bank to an island treasury. Returns the amount withdrawn."""
    f = counter_fee(amount, island, balance, "withdraw")
    if player.bank_gold < amount + f:
        return 0
    player.bank_gold -= amount + f
    island.treasury += amount
    return amount


def transfer(sender: Player, receiver: Player, amount: int, balance: Balance) -> int:
    f = fee(amount, balance, "transfer")
    if sender.bank_gold < amount + f:
        return 0
    sender.bank_gold -= amount + f
    receiver.bank_gold += amount
    return amount


def storage_fee(player: Player, balance: Balance) -> int:
    """Anti-hoarding fee on balances above the threshold. Charged and returned."""
    threshold = fp(balance.market["bank"]["storage_fee_threshold"])
    over = player.bank_gold - threshold
    if over <= 0:
        return 0
    f = mul(over, balance.m("bank", "storage_fee"))
    player.bank_gold -= f
    return f


def free_port_storage_fees(world: World, balance: Balance) -> dict[int, int]:
    """Charge rented storage at Free Ports from each player's Bank. Returns fees by player."""
    per_100 = balance.m("free_port", "storage_fee_per_100")
    charged: dict[int, int] = {}
    for (port_id, pid), goods in sorted(world.port_storage.items()):
        port = world.islands.get(port_id)
        player = world.players.get(pid)
        if port is None or player is None or port.npc_type != "free_port":
            continue
        units = sum(goods.values())
        if units <= 0:
            continue
        due = (units * per_100) // (100 * Q)
        paid = min(due, player.bank_gold)
        player.bank_gold -= paid
        charged[pid] = charged.get(pid, 0) + paid
    return charged
