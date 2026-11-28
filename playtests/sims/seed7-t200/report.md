# Simulation report: seed 7, 200 Tides

- Captains: 40 NPC Captains ({'builder': 21, 'trader': 19}), 0 scripted bots
- World: 120 islands, 4 Free Ports
- Balance version: `f8792fb1a321`
- Run time: 2.4s (12 ms per Tide)

## Over time

| Tide | pop | avg_happiness | buildings | hall_l2_plus | gold_total | gold_bank | open_orders | freight_delivered_total |
|---|---|---|---|---|---|---|---|---|
| 1 | 1640 | 60 | 200 | 0 | 34824 | 20000 | 0 | 0 |
| 10 | 2000 | 61 | 336 | 0 | 31724 | 15805 | 11 | 0 |
| 25 | 2643 | 61 | 358 | 0 | 36603 | 16050 | 8 | 3 |
| 50 | 3117 | 61 | 360 | 0 | 56192 | 35778 | 9 | 17 |
| 100 | 3247 | 61 | 378 | 27 | 104358 | 83955 | 3 | 43 |
| 150 | 3667 | 61 | 392 | 37 | 136451 | 112968 | 5 | 69 |
| 200 | 4278 | 61 | 404 | 38 | 200072 | 178395 | 8 | 100 |

## Gold flows (whole run)

- Commerce income: 440932
- Upkeep paid: 123931 (unpaid: 0)
- Mainland Company paid players: 193905
- Players paid the Company: 264818
- Exchange fees: 6674
- Gold in the world: 34824 at Tide 1 -> 200072 at Tide 200

## Trade

- Exchange fills: 1298 with the Company, 146 between captains (10% player-to-player)
- Freight: 100 delivered, 0 late, 42 expired
- Last traded prices (min-max across ports, vs base value):
  - food: 1.20-1.20 (base 2)
  - timber: 1.80-4.50 (base 3)
  - stone: 1.80-4.23 (base 3)
  - ore: 3.00-3.00 (base 5)
  - fiber: 2.40-2.40 (base 4)
  - resin: 3.00-3.00 (base 5)
  - spice: 18.00-18.00 (base 20)
  - planks: 4.80-4.80 (base 8)
  - canvas: 5.82-6.00 (base 10)
  - tools: 18.18-45.00 (base 30)

## NPC Captains at the end

- Home pop (min / median / max): 58 / 99 / 220
- Wealth in gold (min / median / max): 542 / 4531 / 13815
- Hall levels: {1: 2, 2: 22, 3: 16}
- Buildings: {'farm': 78, 'housing': 62, 'fishery': 40, 'harbor': 40, 'counting_house': 40, 'lumber_camp': 25, 'sawmill': 25, 'quarry': 24, 'hemp_field': 16, 'mine': 12, 'smelter': 11, 'market': 9, 'weavery': 9, 'resin_tapper': 6, 'spice_grove': 4, 'warehouse': 3}
- Tides with any starving island: 5
- NPCs with no plan last Tide: 0

