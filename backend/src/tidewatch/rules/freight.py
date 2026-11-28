"""Freight contracts (Tide phase 7; docs/05 5.2).

Life of a contract::

    open      goods and reward are in escrow; anyone (not the poster) may accept
    accepted  a hauler has posted collateral and named a fleet
    loaded    that fleet picked the goods up at the origin
    delivered goods arrived at the destination: hauler gets reward + collateral back
    late      deadline passed after pickup: poster got the collateral and the reward back;
              the goods are still delivered when the fleet arrives
    expired   deadline passed before pickup: everything goes back to the poster
    cancelled the poster withdrew it before anyone accepted
"""

from __future__ import annotations

from tidewatch.balance import Balance
from tidewatch.fixed import mul
from tidewatch.model import FreightContract, World
from tidewatch.rules.buildings import add_goods
from tidewatch.rules.events import CRITICAL, RESULTS, EventLog
from tidewatch.rules.orders import cargo_capacity


def cargo_value(goods: dict[str, int], balance: Balance) -> int:
    return sum(mul(q, balance.base_value[r]) for r, q in goods.items())


def post(
    world: World,
    balance: Balance,
    pid: int,
    origin: int,
    dest: int,
    goods: dict[str, int],
    reward: int,
    collateral: int | None,
    deadline: int,
    tide: int,
) -> FreightContract:
    port = world.islands[origin]
    store = world.storage_at(port, pid)
    taken: dict[str, int] = {}
    for res, amt in sorted(goods.items()):
        n = min(amt, store.get(res, 0))
        store[res] = store.get(res, 0) - n
        if n:
            taken[res] = n
    player = world.players[pid]
    reward = min(reward, player.bank_gold)
    player.bank_gold -= reward
    if collateral is None:
        collateral = mul(cargo_value(taken, balance), balance.m("freight", "default_collateral"))
    c = FreightContract(
        id=world.new_id(),
        poster=pid,
        origin=origin,
        dest=dest,
        goods=taken,
        reward=reward,
        collateral=collateral,
        deadline_tide=tide + deadline,
        created_tide=tide,
    )
    world.contracts[c.id] = c
    return c


def accept(world: World, pid: int, contract_id: int, fleet_id: int) -> FreightContract:
    c = world.contracts[contract_id]
    hauler = world.players[pid]
    hauler.bank_gold -= c.collateral
    c.state = "accepted"
    c.hauler = pid
    c.fleet = fleet_id
    return c


def _return_goods_to_origin(world: World, c: FreightContract) -> None:
    store = world.storage_at(world.islands[c.origin], c.poster)
    for res, amt in c.goods.items():
        add_goods(store, res, amt)
    c.goods = {}


def cancel(world: World, contract_id: int) -> FreightContract:
    c = world.contracts[contract_id]
    _return_goods_to_origin(world, c)
    world.players[c.poster].bank_gold += c.reward
    c.reward = 0
    c.state = "cancelled"
    return c


def process(world: World, balance: Balance, tide: int, log: EventLog) -> None:
    """Pick-ups, deliveries and deadlines, for every live contract."""
    for cid, c in sorted(world.contracts.items()):
        fleet = world.fleets.get(c.fleet) if c.fleet is not None else None
        origin = world.islands[c.origin]
        dest = world.islands[c.dest]

        if c.state == "accepted" and fleet is not None and fleet.docked_island == c.origin:
            room = cargo_capacity(fleet, balance) - fleet.cargo_used()
            if room >= sum(c.goods.values()):
                fleet.contract_cargo[cid] = dict(c.goods)
                c.goods = {}
                c.state = "loaded"
                log.add(
                    c.hauler, RESULTS, f"{fleet.name} picked up freight #{cid} at {origin.name}"
                )
                log.add(c.poster, RESULTS, f"Freight #{cid} was picked up at {origin.name}")
            else:
                log.add(c.hauler, CRITICAL, f"{fleet.name} has no room for freight #{cid}")

        if c.state in ("loaded", "late") and fleet is not None and fleet.docked_island == c.dest:
            goods = fleet.contract_cargo.pop(cid, {})
            store = world.storage_at(dest, c.poster)
            for res, amt in goods.items():
                add_goods(store, res, amt)
            hauler = world.players[c.hauler] if c.hauler is not None else None
            if c.state == "loaded" and hauler is not None:
                hauler.bank_gold += c.reward + c.collateral
                log.add(
                    c.hauler,
                    RESULTS,
                    f"Freight #{cid} delivered to {dest.name}: earned {c.reward / 1000:.1f} gold",
                )
                c.reward = 0
                c.collateral = 0
            c.state = "delivered"
            log.add(c.poster, RESULTS, f"Freight #{cid} arrived at {dest.name}")
            continue

        if tide < c.deadline_tide:
            continue
        poster = world.players[c.poster]
        if c.state == "open":
            _return_goods_to_origin(world, c)
            poster.bank_gold += c.reward
            c.reward = 0
            c.state = "expired"
            log.add(c.poster, RESULTS, f"Freight #{cid} expired with no hauler; goods returned")
        elif c.state == "accepted":
            _return_goods_to_origin(world, c)
            poster.bank_gold += c.reward + c.collateral
            c.reward = c.collateral = 0
            c.state = "expired"
            log.add(
                c.poster, RESULTS, f"Freight #{cid} was never picked up: you keep the collateral"
            )
            log.add(c.hauler, CRITICAL, f"Freight #{cid} expired before pickup: collateral lost")
        elif c.state == "loaded":
            poster.bank_gold += c.reward + c.collateral
            c.reward = c.collateral = 0
            c.state = "late"
            log.add(c.poster, RESULTS, f"Freight #{cid} is late: you receive the collateral")
            log.add(c.hauler, CRITICAL, f"Freight #{cid} is late: collateral and reward lost")


def prune(world: World, tide: int, keep_tides: int = 10) -> None:
    """Forget finished contracts after a while so state doesn't grow forever."""
    for cid, c in sorted(world.contracts.items()):
        if c.state in ("delivered", "expired", "cancelled") and tide - c.deadline_tide > keep_tides:
            del world.contracts[cid]
