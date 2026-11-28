# Simulation report: seed 1234, 200 Tides

- Captains: 40 NPC Captains ({'builder': 22, 'trader': 18}), 0 scripted bots
- World: 120 islands, 7 Free Ports
- Balance version: `d24a26b8ad7f`
- Run time: 2.2s (11 ms per Tide)

## Over time

| Tide | pop | avg_happiness | buildings | hall_l2_plus | gold_total | gold_bank | open_orders | freight_delivered_total |
|---|---|---|---|---|---|---|---|---|
| 1 | 1640 | 60 | 201 | 0 | 34873 | 20000 | 0 | 0 |
| 10 | 2000 | 60.8 | 330 | 0 | 31784 | 16624 | 7 | 0 |
| 25 | 2583 | 60.8 | 352 | 0 | 36170 | 14824 | 13 | 1 |
| 50 | 3055 | 60.8 | 361 | 2 | 55431 | 33519 | 7 | 19 |
| 100 | 3418 | 60.8 | 382 | 30 | 87879 | 68610 | 2 | 59 |
| 150 | 3957 | 60.8 | 397 | 35 | 121561 | 99803 | 6 | 94 |
| 200 | 4862 | 60.5 | 408 | 39 | 156623 | 135087 | 7 | 132 |

## Gold flows (whole run)

- Commerce income: 465956
- Upkeep paid: 124823 (unpaid: 0)
- Mainland Company paid players: 183580
- Players paid the Company: 313814
- Exchange fees: 5697
- Gold in the world: 34873 at Tide 1 -> 156623 at Tide 200

## Trade

- Exchange fills: 1418 with the Company, 48 between captains (3% player-to-player)
- Freight: 132 delivered, 3 late, 31 expired
- Last traded prices (min-max across ports, vs base value):
  - food: 1.20-1.20 (base 2)
  - timber: 1.80-4.50 (base 3)
  - stone: 1.80-4.50 (base 3)
  - ore: 2.85-3.00 (base 5)
  - fiber: 2.28-2.40 (base 4)
  - resin: 3.00-3.00 (base 5)
  - spice: 18.00-18.00 (base 20)
  - planks: 4.80-12.00 (base 8)
  - canvas: 6.00-6.00 (base 10)
  - tools: 45.00-45.00 (base 30)

## NPC Captains at the end

- Home pop (min / median / max): 57 / 120 / 253
- Wealth in gold (min / median / max): 568 / 2710 / 10109
- Hall levels: {1: 1, 2: 22, 3: 17}
- Buildings: {'farm': 83, 'housing': 66, 'fishery': 40, 'harbor': 40, 'counting_house': 40, 'quarry': 35, 'hemp_field': 18, 'lumber_camp': 15, 'sawmill': 15, 'mine': 12, 'smelter': 10, 'resin_tapper': 10, 'market': 9, 'weavery': 8, 'warehouse': 4, 'spice_grove': 3}
- Tides with any starving island: 0
- NPCs with no plan last Tide: 5

