# Simulation report: seed 1234, 200 Tides

- Captains: 40 NPC Captains ({'builder': 22, 'trader': 18}), 0 scripted bots
- World: 120 islands, 4 Free Ports
- Balance version: `f8792fb1a321`
- Run time: 2.3s (12 ms per Tide)

## Over time

| Tide | pop | avg_happiness | buildings | hall_l2_plus | gold_total | gold_bank | open_orders | freight_delivered_total |
|---|---|---|---|---|---|---|---|---|
| 1 | 1640 | 60 | 200 | 0 | 34964 | 20000 | 0 | 0 |
| 10 | 2000 | 61.5 | 337 | 0 | 31945 | 15674 | 13 | 0 |
| 25 | 2631 | 61.5 | 354 | 0 | 35194 | 14356 | 7 | 2 |
| 50 | 3040 | 61.5 | 360 | 0 | 51515 | 30463 | 9 | 21 |
| 100 | 3337 | 61.5 | 381 | 27 | 96130 | 76344 | 8 | 52 |
| 150 | 3752 | 61.5 | 392 | 36 | 128802 | 108290 | 4 | 85 |
| 200 | 4637 | 61.5 | 409 | 37 | 181196 | 160199 | 3 | 114 |

## Gold flows (whole run)

- Commerce income: 437461
- Upkeep paid: 124518 (unpaid: 0)
- Mainland Company paid players: 195805
- Players paid the Company: 281571
- Exchange fees: 6393
- Gold in the world: 34964 at Tide 1 -> 181196 at Tide 200

## Trade

- Exchange fills: 1350 with the Company, 108 between captains (7% player-to-player)
- Freight: 114 delivered, 1 late, 33 expired
- Last traded prices (min-max across ports, vs base value):
  - food: 1.20-1.20 (base 2)
  - timber: 4.50-4.50 (base 3)
  - stone: 1.76-4.50 (base 3)
  - ore: 2.61-3.00 (base 5)
  - fiber: 2.40-2.40 (base 4)
  - resin: 2.76-3.00 (base 5)
  - spice: 18.00-18.00 (base 20)
  - planks: 4.75-12.00 (base 8)
  - canvas: 5.82-6.00 (base 10)
  - tools: 45.00-45.00 (base 30)

## NPC Captains at the end

- Home pop (min / median / max): 59 / 101 / 253
- Wealth in gold (min / median / max): 511 / 3412 / 12220
- Hall levels: {1: 3, 2: 18, 3: 19}
- Buildings: {'farm': 89, 'housing': 61, 'fishery': 40, 'harbor': 40, 'counting_house': 40, 'quarry': 35, 'hemp_field': 16, 'mine': 15, 'lumber_camp': 14, 'sawmill': 14, 'resin_tapper': 11, 'smelter': 9, 'market': 7, 'weavery': 7, 'spice_grove': 6, 'warehouse': 5}
- Tides with any starving island: 2
- NPCs with no plan last Tide: 2

