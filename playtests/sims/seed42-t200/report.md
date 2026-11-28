# Simulation report: seed 42, 200 Tides

- Captains: 40 NPC Captains ({'trader': 19, 'builder': 21}), 0 scripted bots
- World: 120 islands, 7 Free Ports
- Balance version: `d24a26b8ad7f`
- Run time: 2.2s (11 ms per Tide)

## Over time

| Tide | pop | avg_happiness | buildings | hall_l2_plus | gold_total | gold_bank | open_orders | freight_delivered_total |
|---|---|---|---|---|---|---|---|---|
| 1 | 1640 | 60 | 200 | 0 | 34684 | 20000 | 0 | 0 |
| 10 | 2000 | 60.5 | 337 | 0 | 30777 | 15800 | 7 | 0 |
| 25 | 2605 | 60.5 | 356 | 0 | 36717 | 16081 | 7 | 2 |
| 50 | 3059 | 60.5 | 360 | 1 | 55901 | 34575 | 12 | 23 |
| 100 | 3342 | 60.5 | 383 | 31 | 86376 | 65560 | 4 | 50 |
| 150 | 3777 | 60.5 | 398 | 35 | 120844 | 93502 | 12 | 80 |
| 200 | 4471 | 60.5 | 407 | 38 | 186990 | 165343 | 11 | 102 |

## Gold flows (whole run)

- Commerce income: 437263
- Upkeep paid: 125009 (unpaid: 0)
- Mainland Company paid players: 214153
- Players paid the Company: 289087
- Exchange fees: 7067
- Gold in the world: 34684 at Tide 1 -> 186990 at Tide 200

## Trade

- Exchange fills: 1469 with the Company, 94 between captains (6% player-to-player)
- Freight: 102 delivered, 1 late, 39 expired
- Last traded prices (min-max across ports, vs base value):
  - food: 1.20-1.20 (base 2)
  - timber: 4.50-4.50 (base 3)
  - stone: 1.80-4.50 (base 3)
  - ore: 2.79-3.00 (base 5)
  - fiber: 2.40-6.00 (base 4)
  - resin: 2.97-3.00 (base 5)
  - planks: 4.56-4.80 (base 8)
  - canvas: 5.70-6.00 (base 10)
  - iron: 9.00-9.00 (base 15)
  - tools: 17.46-45.00 (base 30)

## NPC Captains at the end

- Home pop (min / median / max): 62 / 119 / 220
- Wealth in gold (min / median / max): 227 / 4048 / 14424
- Hall levels: {1: 2, 2: 19, 3: 19}
- Buildings: {'farm': 83, 'housing': 63, 'fishery': 40, 'harbor': 40, 'counting_house': 40, 'quarry': 31, 'lumber_camp': 17, 'sawmill': 17, 'mine': 16, 'smelter': 14, 'hemp_field': 13, 'resin_tapper': 11, 'weavery': 10, 'market': 7, 'warehouse': 3, 'spice_grove': 2}
- Tides with any starving island: 0
- NPCs with no plan last Tide: 3

