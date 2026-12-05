"""The Exchange and the Mainland Company (Tide phase 7; docs/05 5.1, 5.3).

- Every order names a port; goods change hands only there.
- Sell orders escrow goods from the seller's storage at the port; buy orders escrow
  gold from the buyer's Bank account.
- Books clear once per Tide with price-time priority. The trade price is the price of
  the order that was resting first.
- The Mainland Company is injected at every Free Port each Tide as a resting buyer and
  seller with limited volume. It is the economy's price floor/ceiling and its main
  source and sink of gold. It sells refined and military goods (``scarce``) dear and
  few, so captains who make them have buyers: a safety valve, not the market.
- Parties at war never trade with each other, nor at a port whose owner is at war with
  either of them. Members of one faction pay half the seller's fee.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from tidewatch.balance import Balance
from tidewatch.fixed import Q, fp, mul
from tidewatch.model import Fleet, Island, MarketOrder, World
from tidewatch.rules.buildings import add_goods, storage_cap
from tidewatch.rules.events import RESULTS, EventLog

COMPANY = 0


@dataclass
class Fill:
    port: int
    resource: str
    qty: int
    price: int
    buyer: int
    seller: int


@dataclass
class ClearResult:
    fills: list[Fill] = field(default_factory=list)
    company_bought: dict[str, int] = field(default_factory=dict)  # "port:res" -> qty
    company_sold: dict[str, int] = field(default_factory=dict)
    fees: int = 0


def key(port: int, res: str) -> str:
    return f"{port}:{res}"


def docked_fleets(world: World, port_id: int, pid: int) -> list[Fleet]:
    return [f for f in world.fleets_of(pid) if f.docked_island == port_id]


def sellable_at(world: World, port: Island, pid: int, res: str) -> int:
    """Goods a player can offer at a port: storage there plus docked fleets' holds."""
    have = world.storage_at(port, pid).get(res, 0)
    return have + sum(f.cargo.get(res, 0) for f in docked_fleets(world, port.id, pid))


def company_prices(world: World, balance: Balance, port: int, res: str) -> tuple[int, int]:
    """(Company buy price, Company sell price) at a Free Port, fixed-point gold per unit."""
    mc = balance.market["mainland_company"]
    base = balance.base_value[res]
    drift = world.company_drift.get(key(port, res), Q)
    buy_mult = fp(mc["spice_buy_mult"]) if res == "spice" else fp(mc["buy_mult"])
    buy = mul(mul(base, buy_mult), drift)
    scarce = mc.get("scarce", {}).get(res, {})
    sell = mul(mul(base, fp(scarce.get("sell_mult", mc["sell_mult"]))), drift)
    return buy, sell


def company_volume(balance: Balance, res: str) -> int:
    """Units of a good the Company sells at each Free Port per Tide (fixed point)."""
    mc = balance.market["mainland_company"]
    return fp(mc.get("scarce", {}).get(res, {}).get("volume", mc["volume_per_tide"]))


def post_order(
    world: World,
    balance: Balance,
    pid: int,
    port: Island,
    side: str,
    res: str,
    qty: int,
    price: int,
    tide: int,
) -> MarketOrder:
    """Create an order and move its escrow (caller has validated it)."""
    life = int(balance.market["exchange"]["order_lifetime"])
    o = MarketOrder(
        id=world.new_id(),
        port=port.id,
        player=pid,
        side=side,
        resource=res,
        qty=qty,
        price=price,
        created_tide=tide,
        expires_tide=tide + life,
    )
    if side == "sell":
        store = world.storage_at(port, pid)
        take = min(qty, store.get(res, 0))
        store[res] = store.get(res, 0) - take
        # Then straight from the holds of the seller's fleets docked here.
        for fleet in docked_fleets(world, port.id, pid):
            if take >= qty:
                break
            n = min(qty - take, fleet.cargo.get(res, 0))
            fleet.cargo[res] = fleet.cargo.get(res, 0) - n
            take += n
        o.qty = take
        o.escrow = take
    else:
        player = world.players[pid]
        cost = mul(qty, price)
        take = min(cost, player.bank_gold)
        player.bank_gold -= take
        o.escrow = take
        if take < cost:
            o.qty = (take * Q) // price
    world.market_orders[o.id] = o
    return o


def refund(world: World, o: MarketOrder) -> None:
    """Return whatever is left in an order's escrow to its owner."""
    if o.player == COMPANY or o.escrow <= 0:
        o.escrow = 0
        return
    if o.side == "sell":
        add_goods(world.storage_at(world.islands[o.port], o.player), o.resource, o.escrow)
    else:
        world.players[o.player].bank_gold += o.escrow
    o.escrow = 0


def cancel_order(world: World, order_id: int) -> MarketOrder | None:
    o = world.market_orders.pop(order_id, None)
    if o is not None:
        refund(world, o)
    return o


def _company_orders(world: World, balance: Balance) -> list[MarketOrder]:
    mc = balance.market["mainland_company"]
    volume = fp(mc["volume_per_tide"])
    unlimited = fp(10**9)
    orders: list[MarketOrder] = []
    n = 0
    for port in world.free_ports():
        for res in balance.resources:
            buy, sell = company_prices(world, balance, port.id, res)
            n += 1
            sold = company_volume(balance, res)
            orders.append(MarketOrder(-n, port.id, COMPANY, "sell", res, sold, sell, -1, 10**9))
            n += 1
            qty = unlimited if res == "spice" else volume
            orders.append(MarketOrder(-n, port.id, COMPANY, "buy", res, qty, buy, -1, 10**9))
    return orders


def _receive_room(world: World, balance: Balance, port: Island, pid: int, res: str) -> int:
    """How much a buyer can receive at this port (own islands are capped by storage)."""
    if port.owner == pid:
        return max(0, storage_cap(port, balance) - port.storage.get(res, 0))
    return 10**15


def can_trade(world: World, port: Island, a: int, b: int) -> bool:
    """No trade between parties at war, nor at a port whose owner is at war with either."""
    from tidewatch.rules.diplomacy import at_war

    if a != COMPANY and b != COMPANY and at_war(world, a, b):
        return False
    owner = port.owner
    return owner is None or not any(p != COMPANY and at_war(world, owner, p) for p in (a, b))


def same_faction(world: World, a: int, b: int) -> bool:
    pa, pb = world.players.get(a), world.players.get(b)
    return (
        pa is not None
        and pb is not None
        and pa.faction is not None
        and pa.faction == pb.faction
        and pa.faction in world.factions
    )


def clear(world: World, balance: Balance, tide: int, log: EventLog) -> ClearResult:
    result = ClearResult()
    fee_rate = balance.m("exchange", "seller_fee")
    books: dict[tuple[int, str], list[MarketOrder]] = {}
    for _, o in sorted(world.market_orders.items()):
        books.setdefault((o.port, o.resource), []).append(o)
    for o in _company_orders(world, balance):
        books.setdefault((o.port, o.resource), []).append(o)

    for (port_id, res), orders in sorted(books.items()):
        port = world.islands[port_id]
        if port.flags.get("blockade_tides", 0) > 0:
            continue  # a blockade stops the port's Exchange (docs/07 7.8)
        buys = sorted(
            (o for o in orders if o.side == "buy"), key=lambda o: (-o.price, o.created_tide, o.id)
        )
        sells = sorted(
            (o for o in orders if o.side == "sell"), key=lambda o: (o.price, o.created_tide, o.id)
        )
        if not buys or not sells:
            continue
        for b in buys:
            for s in sells:
                if b.qty <= 0:
                    break
                if s.qty <= 0 or s.player == b.player:
                    continue
                if s.price > b.price:
                    break
                if b.player == COMPANY and s.player == COMPANY:
                    continue
                if not can_trade(world, port, b.player, s.player):
                    continue
                price = b.price if (b.created_tide, b.id) < (s.created_tide, s.id) else s.price
                q = min(b.qty, s.qty)
                if b.player != COMPANY:
                    q = min(q, _receive_room(world, balance, port, b.player, res))
                if q <= 0:
                    break
                _execute(world, port, res, q, price, b, s, fee_rate, result)
        # Record the last price for this book.
        last = [f for f in result.fills if f.port == port_id and f.resource == res]
        if last:
            vol = sum(f.qty for f in last)
            world.last_price[key(port_id, res)] = [last[-1].price, tide, vol]

    for f in result.fills:
        for pid, verb in ((f.buyer, "bought"), (f.seller, "sold")):
            if pid != COMPANY:
                other = "the Mainland Company" if COMPANY in (f.buyer, f.seller) else "a trader"
                log.add(
                    pid,
                    RESULTS,
                    f"Exchange at {world.islands[f.port].name}: {verb} {f.qty / Q:.1f} "
                    f"{f.resource} at {f.price / Q:.2f} ({other})",
                    port=f.port,
                    resource=f.resource,
                    qty=f.qty,
                    price=f.price,
                )

    # Remove filled orders; expire old ones.
    for oid, o in sorted(world.market_orders.items()):
        if o.qty <= 0 or tide >= o.expires_tide:
            if o.qty > 0:
                log.add(
                    o.player,
                    RESULTS,
                    f"Your {o.side} order for {o.resource} at {world.islands[o.port].name} expired",
                )
            refund(world, o)
            del world.market_orders[oid]

    _update_drift(world, balance, result)
    return result


def _execute(
    world: World,
    port: Island,
    res: str,
    q: int,
    price: int,
    b: MarketOrder,
    s: MarketOrder,
    fee_rate: int,
    result: ClearResult,
) -> None:
    value = mul(q, price)
    if b.player != COMPANY:
        reserved = mul(q, b.price)
        reserved = min(reserved, b.escrow)
        b.escrow -= reserved
        world.players[b.player].bank_gold += reserved - min(value, reserved)
        add_goods(world.storage_at(port, b.player), res, q)
    else:
        add_goods(result.company_bought, key(port.id, res), q)
    if s.player != COMPANY:
        s.escrow -= q
        rate = fee_rate
        inf = world.players[s.player].infamy if s.player in world.players else 0
        if b.player != COMPANY and same_faction(world, b.player, s.player):
            rate //= 2  # trade within a faction (docs/05 5.6)
        if inf >= fp(50):
            rate += fp(0.02)  # infamous sellers pay more (docs/08 8.5)
        fee = mul(value, rate)
        world.players[s.player].bank_gold += value - fee
        result.fees += fee
    else:
        add_goods(result.company_sold, key(port.id, res), q)
    b.qty -= q
    s.qty -= q
    result.fills.append(Fill(port.id, res, q, price, b.player, s.player))


def _update_drift(world: World, balance: Balance, result: ClearResult) -> None:
    mc = balance.market["mainland_company"]
    step, decay = fp(mc["drift_step"]), fp(mc["drift_decay"])
    lo, hi = fp(mc["drift_min"]), fp(mc["drift_max"])
    keys = set(world.company_drift) | set(result.company_bought) | set(result.company_sold)
    for k in sorted(keys):
        d = world.company_drift.get(k, Q)
        sold = result.company_sold.get(k, 0)  # players bought from the Company: scarcer
        bought = result.company_bought.get(k, 0)  # players sold to the Company: glut
        if sold > bought:
            d += step
        elif bought > sold:
            d -= step
        elif d > Q:
            d = max(Q, d - decay)
        elif d < Q:
            d = min(Q, d + decay)
        d = max(lo, min(hi, d))
        if d == Q:
            world.company_drift.pop(k, None)
        else:
            world.company_drift[k] = d
