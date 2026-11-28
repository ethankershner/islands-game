# Simulation report: seed 42, 200 Tides

- Captains: 40 NPC Captains ({'trader': 19, 'builder': 21}), 0 scripted bots
- World: 120 islands, 4 Free Ports
- Balance version: `f8792fb1a321`
- Run time: 2.6s (13 ms per Tide)

## Over time

| Tide | pop | avg_happiness | buildings | hall_l2_plus | gold_total | gold_bank | open_orders | freight_delivered_total |
|---|---|---|---|---|---|---|---|---|
| 1 | 1640 | 60 | 200 | 0 | 34684 | 20000 | 0 | 0 |
| 10 | 2000 | 60.5 | 333 | 0 | 32635 | 17467 | 5 | 0 |
| 25 | 2582 | 60.5 | 355 | 0 | 35588 | 15419 | 8 | 1 |
| 50 | 3101 | 60.5 | 360 | 0 | 54244 | 31523 | 12 | 15 |
| 100 | 3332 | 60.5 | 376 | 24 | 90003 | 65323 | 12 | 47 |
| 150 | 3720 | 60.5 | 389 | 35 | 123939 | 103144 | 10 | 66 |
| 200 | 4359 | 60.5 | 404 | 38 | 189856 | 167265 | 6 | 84 |

## Gold flows (whole run)

- Commerce income: 437035
- Upkeep paid: 123516 (unpaid: 0)
- Mainland Company paid players: 178330
- Players paid the Company: 262536
- Exchange fees: 6362
- Gold in the world: 34684 at Tide 1 -> 189856 at Tide 200

## Trade

- Exchange fills: 1262 with the Company, 156 between captains (11% player-to-player)
- Freight: 84 delivered, 0 late, 59 expired
- Last traded prices (min-max across ports, vs base value):
  - food: 1.20-1.20 (base 2)
  - timber: 1.80-4.50 (base 3)
  - stone: 1.75-4.50 (base 3)
  - ore: 2.97-3.00 (base 5)
  - fiber: 2.40-2.40 (base 4)
  - resin: 3.00-3.00 (base 5)
  - spice: 18.00-18.00 (base 20)
  - planks: 4.66-4.80 (base 8)
  - canvas: 6.00-6.00 (base 10)
  - iron: 9.00-9.00 (base 15)
  - tools: 43.20-45.00 (base 30)

## NPC Captains at the end

- Home pop (min / median / max): 59 / 109 / 220
- Wealth in gold (min / median / max): 906 / 4551 / 10757
- Hall levels: {1: 2, 2: 21, 3: 17}
- Buildings: {'farm': 79, 'housing': 65, 'fishery': 40, 'harbor': 40, 'counting_house': 40, 'quarry': 32, 'lumber_camp': 15, 'sawmill': 15, 'mine': 15, 'hemp_field': 14, 'smelter': 14, 'resin_tapper': 11, 'weavery': 10, 'market': 7, 'warehouse': 5, 'spice_grove': 2}
- Tides with any starving island: 2
- NPCs with no plan last Tide: 1

