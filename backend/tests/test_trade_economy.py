"""Trade between captains (trade assessment 2026-12-05): the war ban, faction fees, the
Company's scarce goods, the trade ledger, blockaded harbours, and NPC market makers."""

from __future__ import annotations

from test_blockade import _setup
from test_raids import _home
from test_trade import _players, _submit

from tidewatch.balance import Balance
from tidewatch.engine.runner import step
from tidewatch.engine.tide import run_tide
from tidewatch.fixed import fp, mul
from tidewatch.model import Faction, World
from tidewatch.npc import planner
from tidewatch.rules import diplomacy, market, tradelog
from tidewatch.rules import orders as ords
from tidewatch.worldgen import generate_world


def _sell(
    world: World, balance: Balance, pid: int, port: int, res: str, qty: int, price: float
) -> None:
    order = {
        "type": "post_order",
        "port": port,
        "side": "sell",
        "resource": res,
        "qty": qty,
        "price": price,
    }
    _submit(world, balance, pid, order)


def _buy(
    world: World, balance: Balance, pid: int, port: int, res: str, qty: int, price: float
) -> None:
    order = {
        "type": "post_order",
        "port": port,
        "side": "buy",
        "resource": res,
        "qty": qty,
        "price": price,
    }
    _submit(world, balance, pid, order)


def test_captains_at_war_do_not_trade(world: World, balance: Balance) -> None:
    a, b = _players(world)
    port = world.free_ports()[0]
    world.wars[diplomacy.war_key(a, b)] = {"since": 0, "declared_by": a}
    world.port_storage[(port.id, a)] = {"iron": fp(20)}
    _sell(world, balance, a, port.id, "iron", 20, 16)
    _buy(world, balance, b, port.id, "iron", 20, 20)
    run_tide(world, balance)
    assert not any(f[4] == b and f[5] == a for f in world.trade_log[-1]["fills"])
    assert any(o.player == a and o.qty == fp(20) for o in world.market_orders.values())


def test_faction_members_pay_half_the_fee(world: World, balance: Balance) -> None:
    a, b = _players(world)
    world.factions[900] = Faction(900, "Test League", "commonwealth", members=[a, b])
    world.players[a].faction = world.players[b].faction = 900
    port = world.free_ports()[0]
    world.port_storage[(port.id, a)] = {"iron": fp(20)}
    _sell(world, balance, a, port.id, "iron", 20, 16)
    run_tide(world, balance)
    before = world.players[a].bank_gold
    _buy(world, balance, b, port.id, "iron", 20, 20)
    run_tide(world, balance)
    value = fp(20 * 16)
    assert world.players[a].bank_gold == before + value - mul(value, fp(0.015))


def test_the_company_sells_refined_goods_dear_and_few(world: World, balance: Balance) -> None:
    port = world.free_ports()[0]
    _, tools = market.company_prices(world, balance, port.id, "tools")
    _, timber = market.company_prices(world, balance, port.id, "timber")
    assert tools == mul(balance.base_value["tools"], fp(2.0))
    assert timber == mul(balance.base_value["timber"], fp(1.5))
    assert market.company_volume(balance, "tools") < market.company_volume(balance, "timber")
    a, _ = _players(world)
    world.players[a].bank_gold = fp(10_000)
    _buy(world, balance, a, port.id, "tools", 100, 100)
    run_tide(world, balance)
    got = world.port_storage[(port.id, a)]["tools"]
    assert got == market.company_volume(balance, "tools")


def test_the_ledger_splits_company_and_captain_trade(world: World, balance: Balance) -> None:
    a, b = _players(world)
    port = world.free_ports()[0]
    world.port_storage[(port.id, a)] = {"iron": fp(20)}
    _sell(world, balance, a, port.id, "iron", 20, 16)
    run_tide(world, balance)
    _buy(world, balance, b, port.id, "iron", 20, 20)
    _buy(world, balance, b, port.id, "timber", 10, 10)
    run_tide(world, balance)
    s = tradelog.summary(world, 10)
    assert s["captains"] == 20 * 16
    assert s["company_sold"] == 45  # 10 timber at 4.5
    assert s["captain_share"] == 100 * 320 // 365
    assert s["flows"][0]["seller"] == a and s["flows"][0]["buyer"] == b
    iron = next(g for g in s["goods"] if g["resource"] == "iron")
    assert iron["captains"] == 20 and iron["buyers"][0]["id"] == b


def test_no_goods_move_through_a_blockaded_harbour(balance: Balance) -> None:
    w, a, b = _setup(balance, {"frigate": 2})
    run_tide(w, balance)
    target = _home(w, b)
    ship = next(f for f in w.fleets_of(b) if f.docked_island == target.id and f.ships)
    errors = ords.validate(
        w, balance, b, {"type": "unload", "fleet": ship.id, "goods": {"food": 1}}
    )
    assert errors and "blockaded" in errors[0]
    run_tide(w, balance)  # still blockaded
    for f in w.fleets_of(a):
        f.mission = None
    run_tide(w, balance)
    assert (
        ords.validate(w, balance, b, {"type": "unload", "fleet": ship.id, "goods": {"food": 1}})
        == []
    )


def test_npcs_make_markets_near_base_value(balance: Balance) -> None:
    w = generate_world(7, balance, players=0, npcs=6)
    p = next(p for p in w.players.values() if p.npc)
    n = planner.plan(w, balance, p.id)
    assert n is not None
    port = w.free_ports()[0]
    ask0, bid0 = planner._ask(n, port, "iron"), planner._bid(n, port, "iron")
    c_buy, c_sell = market.company_prices(w, balance, port.id, "iron")
    assert c_buy < bid0 < ask0 < c_sell  # inside the Company's spread, both sides
    n.memory["asks"] = {"iron": 9}
    n.memory["bids"] = {"iron": 9}
    assert planner._ask(n, port, "iron") <= c_buy  # unsold long enough: the Company takes it
    assert planner._bid(n, port, "iron") == c_sell  # unfilled long enough: buy from the Company


def test_an_npc_world_trades_between_captains(balance: Balance) -> None:
    w = generate_world(5, balance, players=0, npcs=20)
    for _ in range(60):
        step(w, balance)
    s = tradelog.summary(w, 60)
    assert s["captains"] > 0 and (s["captain_share"] or 0) >= 10, s["captain_share"]
    assert (
        sum(1 for i in w.islands.values() for x in i.buildings.values() if x.type == "smelter") >= 3
    )


def test_warlike_smelters_cast_cannon_and_the_rest_make_tools(balance: Balance) -> None:
    w = generate_world(7, balance, players=0, npcs=6)
    p = next(p for p in w.players.values() if p.npc)
    n = planner.plan(w, balance, p.id)
    assert n is not None
    n.archetype = "warlord"
    assert planner._specialty(n) == "foundry"
    n.archetype = "builder"
    assert planner._specialty(n) == "workshop"
    recipe = balance.buildings["foundry"].process
    assert recipe is not None
    iron = recipe.inputs["iron"] * balance.base_value["iron"]
    cannon = recipe.outputs["cannon"] * balance.base_value["cannon"]
    assert cannon >= iron  # casting cannon doesn't destroy value


def test_merchants_load_the_most_valuable_goods_first(balance: Balance) -> None:
    goods = {"stone": fp(300), "tools": fp(40)}
    assert planner._fit(goods, fp(100), balance.base_value) == {"tools": fp(40), "stone": fp(60)}
