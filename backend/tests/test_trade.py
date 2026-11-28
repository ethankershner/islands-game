"""Free Ports, the Exchange, the Mainland Company, the Bank and freight contracts."""

from __future__ import annotations

from conftest import home_of

from tidewatch.balance import Balance
from tidewatch.engine.tide import run_tide
from tidewatch.fixed import fp, mul
from tidewatch.hexgrid import distance
from tidewatch.model import Building, Fleet, Island, World
from tidewatch.rules import market
from tidewatch.rules import orders as ords


def _submit(world: World, balance: Balance, pid: int, order: dict) -> None:
    errors = ords.validate(world, balance, pid, order)
    assert errors == [], errors
    world.pending_orders.setdefault(pid, []).append(ords.normalize(world, balance, order))


def _teleport(fleet: Fleet, isl: Island) -> None:
    fleet.q, fleet.r = isl.q, isl.r
    fleet.docked_island = isl.id
    fleet.path = []


def _merchant(world: World, pid: int) -> Fleet:
    return next(
        f for f in world.fleets_of(pid) if any(s.cls == "merchantman" for s in f.ships.values())
    )


def _players(world: World) -> tuple[int, int]:
    a, b = sorted(world.players)[:2]
    return a, b


def test_free_ports_exist_and_spawns_are_near_them(world: World, balance: Balance) -> None:
    ports = world.free_ports()
    assert len(ports) == len(world.islands) // 25
    assert all(p.size in ("medium", "large") and p.owner is None for p in ports)
    homes = [i for i in world.islands.values() if i.is_home]
    for h in homes:
        assert min(distance(h.hex, p.hex) for p in ports) <= 8


def test_any_fleet_can_dock_at_a_free_port(world: World, balance: Balance) -> None:
    a, _ = _players(world)
    port = world.free_ports()[0]
    fleet = _merchant(world, a)
    assert (
        ords.validate(
            world, balance, a, {"type": "move", "fleet": fleet.id, "to": [{"island": port.id}]}
        )
        == []
    )


def test_buying_from_the_mainland_company(world: World, balance: Balance) -> None:
    a, _ = _players(world)
    player = world.players[a]
    port = world.free_ports()[0]
    bank_before = player.bank_gold
    _submit(
        world,
        balance,
        a,
        {
            "type": "post_order",
            "port": port.id,
            "side": "buy",
            "resource": "timber",
            "qty": 50,
            "price": 10,
        },
    )
    run_tide(world, balance)
    company_price = mul(balance.base_value["timber"], fp(1.5))  # 4.5
    assert world.port_storage[(port.id, a)]["timber"] == fp(50)
    rent = fp(1)  # 50 units of Free Port storage at 2 gold per 100 units
    assert player.bank_gold == bank_before - mul(fp(50), company_price) - rent
    assert not world.market_orders  # filled and removed
    assert world.company_drift[f"{port.id}:timber"] > 1000  # timber got pricier


def test_selling_to_the_mainland_company(world: World, balance: Balance) -> None:
    a, _ = _players(world)
    player = world.players[a]
    port = world.free_ports()[0]
    world.port_storage[(port.id, a)] = {"stone": fp(100)}
    bank_before = player.bank_gold
    _submit(
        world,
        balance,
        a,
        {
            "type": "post_order",
            "port": port.id,
            "side": "sell",
            "resource": "stone",
            "qty": 100,
            "price": 1,
        },
    )
    run_tide(world, balance)
    value = mul(fp(100), mul(balance.base_value["stone"], fp(0.6)))  # 180
    assert player.bank_gold == bank_before + value - mul(value, fp(0.03))
    assert world.port_storage.get((port.id, a), {}).get("stone", 0) == 0


def test_player_to_player_trade_at_resting_price(world: World, balance: Balance) -> None:
    a, b = _players(world)
    port = world.free_ports()[0]
    world.port_storage[(port.id, a)] = {"iron": fp(40)}
    _submit(
        world,
        balance,
        a,
        {
            "type": "post_order",
            "port": port.id,
            "side": "sell",
            "resource": "iron",
            "qty": 40,
            "price": 16,
        },
    )
    run_tide(world, balance)  # rests (Company buys iron at only 9)
    assert len(world.market_orders) == 1
    b_bank = world.players[b].bank_gold
    a_bank = world.players[a].bank_gold
    _submit(
        world,
        balance,
        b,
        {
            "type": "post_order",
            "port": port.id,
            "side": "buy",
            "resource": "iron",
            "qty": 20,
            "price": 20,
        },
    )
    run_tide(world, balance)
    # B buys from A (cheaper than the Company's 22.5) at A's resting price of 16.
    # Storage rent: A pays on 40 iron last Tide... and 20 escrowed iron is not in storage.
    assert world.port_storage[(port.id, b)]["iron"] == fp(20)
    rent_b = mul(fp(20), fp(0.02))  # 20 units at 2 per 100
    assert world.players[b].bank_gold == b_bank - fp(20 * 16) - rent_b
    value = fp(20 * 16)
    assert world.players[a].bank_gold == a_bank + value - mul(value, fp(0.03))
    remaining = next(iter(world.market_orders.values()))
    assert remaining.qty == fp(20)


def test_unfilled_orders_expire_and_refund(world: World, balance: Balance) -> None:
    a, _ = _players(world)
    port = world.free_ports()[0]
    world.port_storage[(port.id, a)] = {"iron": fp(10)}
    _submit(
        world,
        balance,
        a,
        {
            "type": "post_order",
            "port": port.id,
            "side": "sell",
            "resource": "iron",
            "qty": 10,
            "price": 99,
        },
    )
    for _ in range(int(balance.market["exchange"]["order_lifetime"]) + 1):
        run_tide(world, balance)
    assert not world.market_orders
    assert world.port_storage[(port.id, a)]["iron"] == fp(10)


def test_company_prices(world: World, balance: Balance) -> None:
    port = world.free_ports()[0]
    buy, sell = market.company_prices(world, balance, port.id, "spice")
    assert buy == fp(18) and sell == fp(30)


def test_bank_deposit_by_courier_or_counting_house(world: World, balance: Balance) -> None:
    a, _ = _players(world)
    home = home_of(world, a)
    order = {"type": "deposit", "island": home.id, "amount": 100}
    # Courier from the Harbor: 3% fee.
    bank_before = world.players[a].bank_gold
    _submit(world, balance, a, order)
    run_tide(world, balance)
    assert world.players[a].bank_gold == bank_before + fp(97)
    # With a Counting House: 1% fee.
    bid = world.new_id()
    home.buildings[bid] = Building(bid, "counting_house")
    bank_before = world.players[a].bank_gold
    _submit(world, balance, a, order)
    run_tide(world, balance)
    assert world.players[a].bank_gold == bank_before + fp(99)


def test_bank_unreachable_without_harbor_or_counting_house(world: World, balance: Balance) -> None:
    a, _ = _players(world)
    home = home_of(world, a)
    for bid, b in list(home.buildings.items()):
        if b.type == "harbor":
            del home.buildings[bid]
    order = {"type": "deposit", "island": home.id, "amount": 100}
    assert any("reach the Bank" in e for e in ords.validate(world, balance, a, order))


def test_builds_can_draw_on_the_bank_through_a_counting_house(
    world: World, balance: Balance
) -> None:
    a, _ = _players(world)
    home = home_of(world, a)
    bid = world.new_id()
    home.buildings[bid] = Building(bid, "counting_house")
    home.treasury = 0
    home.pop = 0  # no commerce income this Tide
    _submit(world, balance, a, {"type": "build", "island": home.id, "building": "farm"})
    bank_before = world.players[a].bank_gold
    run_tide(world, balance)
    assert home.build_queue == [] or home.build_queue[0].started
    assert world.players[a].bank_gold < bank_before


def test_transfer(world: World, balance: Balance) -> None:
    a, b = _players(world)
    ba, bb = world.players[a].bank_gold, world.players[b].bank_gold
    _submit(world, balance, a, {"type": "transfer", "to": b, "amount": 100})
    run_tide(world, balance)
    assert world.players[a].bank_gold == ba - fp(100.5)
    assert world.players[b].bank_gold == bb + fp(100)


def test_freight_contract_lifecycle(world: World, balance: Balance) -> None:
    a, b = _players(world)
    port = world.free_ports()[0]
    home_a = home_of(world, a)
    world.port_storage[(port.id, a)] = {"ore": fp(100)}
    _submit(
        world,
        balance,
        a,
        {
            "type": "post_freight",
            "origin": port.id,
            "dest": home_a.id,
            "goods": {"ore": 100},
            "reward": 40,
            "deadline": 20,
        },
    )
    run_tide(world, balance)
    contract = next(iter(world.contracts.values()))
    assert contract.state == "open"
    assert contract.collateral == fp(500)  # 100 ore x base value 5

    hauler = _merchant(world, b)
    _teleport(hauler, port)
    b_bank = world.players[b].bank_gold
    _submit(
        world, balance, b, {"type": "accept_freight", "contract": contract.id, "fleet": hauler.id}
    )
    run_tide(world, balance)  # accepted and picked up in the same Tide (already docked)
    assert contract.state == "loaded"
    assert world.players[b].bank_gold == b_bank - fp(500)

    _teleport(hauler, home_a)  # pretend it sailed there
    ore_before = home_a.storage.get("ore", 0)
    run_tide(world, balance)
    assert contract.state == "delivered"
    assert home_a.storage.get("ore", 0) == ore_before + fp(100)
    assert world.players[b].bank_gold == b_bank + fp(40)


def test_freight_expires_and_refunds(world: World, balance: Balance) -> None:
    a, _ = _players(world)
    port = world.free_ports()[0]
    home_a = home_of(world, a)
    world.port_storage[(port.id, a)] = {"ore": fp(10)}
    a_bank = world.players[a].bank_gold
    _submit(
        world,
        balance,
        a,
        {
            "type": "post_freight",
            "origin": port.id,
            "dest": home_a.id,
            "goods": {"ore": 10},
            "reward": 5,
            "deadline": 2,
        },
    )
    for _ in range(3):
        run_tide(world, balance)
    contract = next(iter(world.contracts.values()))
    assert contract.state == "expired"
    assert world.port_storage[(port.id, a)]["ore"] == fp(10)
    # Reward refunded; only storage rent was spent (10 units for 1 Tide = 0.2 gold).
    assert world.players[a].bank_gold == a_bank - fp(0.2)
