# Simulation report: seed 42, 200 Tides

- Captains: 40 NPC Captains ({'trader': 16, 'builder': 11, 'corsair': 7, 'warlord': 6}), 0 scripted bots
- World: 120 islands, 7 Free Ports
- Balance version: `5aac48d3b26f`
- Run time: 4.5s (22 ms per Tide)

## Over time

| Tide | pop | avg_happiness | buildings | hall_l2_plus | gold_total | freight_delivered_total | wars | warships | islands_taken_total | departed_total |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1640 | 60 | 200 | 0 | 36634 | 0 | 0 | 40 | 0 | 0 |
| 10 | 1995 | 60.5 | 293 | 0 | 32644 | 0 | 0 | 40 | 0 | 0 |
| 25 | 2566 | 60.5 | 312 | 0 | 42008 | 1 | 0 | 40 | 0 | 0 |
| 50 | 2991 | 60.5 | 329 | 1 | 63706 | 12 | 0 | 40 | 0 | 0 |
| 100 | 3485 | 60.5 | 366 | 20 | 102727 | 30 | 0 | 45 | 0 | 0 |
| 150 | 3737 | 60.5 | 380 | 26 | 158932 | 43 | 2 | 55 | 0 | 0 |
| 200 | 4113 | 60.5 | 389 | 31 | 215585 | 58 | 2 | 62 | 0 | 0 |

## Gold flows (whole run)

- Commerce income: 418087
- Upkeep paid: 124272 (unpaid: 0)
- Mainland Company paid players: 193638
- Players paid the Company: 244984
- Exchange fees: 6071
- Gold in the world: 36634 at Tide 1 -> 215585 at Tide 200

## Trade

- Exchange fills: 1441 with the Company, 75 between captains (5% player-to-player)
- Freight: 58 delivered, 0 late, 14 expired
- Last traded prices (min-max across ports, vs base value):
  - food: 1.20-1.20 (base 2)
  - timber: 1.71-4.50 (base 3)
  - stone: 1.71-4.50 (base 3)
  - ore: 2.82-3.00 (base 5)
  - fiber: 2.40-2.40 (base 4)
  - resin: 3.00-7.50 (base 5)
  - spice: 18.00-18.00 (base 20)
  - planks: 4.80-12.00 (base 8)
  - canvas: 6.00-15.00 (base 10)
  - iron: 9.00-22.50 (base 15)
  - tools: 43.65-45.00 (base 30)
  - arms: 30.00-30.00 (base 20)
  - cannon: 90.00-90.00 (base 60)

## Conflict

- Wars declared: 8; peace made: 6; wars still active: 2
- Battles: 0 (ships lost: 0)
- Raids: 6 (2 succeeded)
- Islands taken: 0; NPC Captains driven out: 0
- Warships afloat at the end: 62
- Colonies founded: 0

## NPC Captains at the end

- Home pop (min / median / max): 62 / 106 / 203
- Wealth in gold (min / median / max): 426 / 5888 / 12742
- Hall levels: {1: 9, 2: 23, 3: 8}
- Buildings: {'farm': 88, 'housing': 62, 'fishery': 39, 'harbor': 39, 'quarry': 28, 'counting_house': 27, 'lumber_camp': 17, 'barracks': 14, 'shipyard': 13, 'mine': 12, 'smelter': 11, 'sawmill': 9, 'hemp_field': 9, 'resin_tapper': 9, 'weavery': 5, 'market': 4, 'spice_grove': 2, 'warehouse': 1}
- Tides with any starving island: 0
- NPCs with no plan last Tide: 2

