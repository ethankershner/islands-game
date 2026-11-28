# Simulation report: seed 7, 200 Tides

- Captains: 40 NPC Captains ({'builder': 21, 'trader': 19}), 0 scripted bots
- World: 120 islands, 7 Free Ports
- Balance version: `d24a26b8ad7f`
- Run time: 2.2s (11 ms per Tide)

## Over time

| Tide | pop | avg_happiness | buildings | hall_l2_plus | gold_total | gold_bank | open_orders | freight_delivered_total |
|---|---|---|---|---|---|---|---|---|
| 1 | 1640 | 60 | 200 | 0 | 34754 | 20000 | 0 | 0 |
| 10 | 2000 | 60.8 | 331 | 0 | 31838 | 16006 | 7 | 0 |
| 25 | 2632 | 60.8 | 355 | 0 | 37087 | 16136 | 8 | 2 |
| 50 | 3164 | 60.8 | 360 | 0 | 55481 | 34214 | 3 | 22 |
| 100 | 3311 | 60.8 | 379 | 26 | 98916 | 78819 | 3 | 59 |
| 150 | 3810 | 60.8 | 395 | 35 | 123049 | 100820 | 9 | 88 |
| 200 | 4607 | 60.8 | 406 | 39 | 171654 | 144846 | 11 | 120 |

## Gold flows (whole run)

- Commerce income: 445109
- Upkeep paid: 124386 (unpaid: 0)
- Mainland Company paid players: 188328
- Players paid the Company: 289790
- Exchange fees: 6128
- Gold in the world: 34754 at Tide 1 -> 171654 at Tide 200

## Trade

- Exchange fills: 1406 with the Company, 91 between captains (6% player-to-player)
- Freight: 120 delivered, 0 late, 32 expired
- Last traded prices (min-max across ports, vs base value):
  - food: 1.16-1.20 (base 2)
  - timber: 1.80-4.50 (base 3)
  - stone: 1.71-4.50 (base 3)
  - ore: 2.85-3.00 (base 5)
  - fiber: 2.40-2.40 (base 4)
  - resin: 2.85-3.00 (base 5)
  - spice: 18.00-18.00 (base 20)
  - planks: 4.56-12.00 (base 8)
  - canvas: 5.70-6.00 (base 10)
  - tools: 18.00-45.00 (base 30)

## NPC Captains at the end

- Home pop (min / median / max): 66 / 113 / 220
- Wealth in gold (min / median / max): 128 / 3743 / 8570
- Hall levels: {1: 1, 2: 22, 3: 17}
- Buildings: {'farm': 82, 'housing': 67, 'fishery': 40, 'harbor': 40, 'counting_house': 40, 'quarry': 27, 'lumber_camp': 21, 'sawmill': 21, 'hemp_field': 17, 'weavery': 10, 'mine': 10, 'smelter': 9, 'market': 7, 'resin_tapper': 6, 'warehouse': 6, 'spice_grove': 3}
- Tides with any starving island: 0
- NPCs with no plan last Tide: 2

