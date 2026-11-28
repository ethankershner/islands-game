# Simulation report: seed 7, 200 Tides

- Captains: 40 NPC Captains ({'builder': 11, 'trader': 14, 'warlord': 8, 'corsair': 4, 'diplomat': 3}), 0 scripted bots
- World: 120 islands, 7 Free Ports
- Balance version: `74015f054fd4`
- Run time: 4.0s (20 ms per Tide)

## Over time

| Tide | pop | avg_happiness | buildings | hall_l2_plus | gold_total | freight_delivered_total | wars | warships | islands_taken_total | departed_total |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1640 | 60 | 200 | 0 | 36571 | 0 | 0 | 40 | 0 | 0 |
| 10 | 2012 | 61.9 | 291 | 0 | 33639 | 0 | 0 | 40 | 0 | 0 |
| 25 | 2827 | 61.9 | 312 | 0 | 43811 | 1 | 0 | 40 | 0 | 0 |
| 50 | 3211 | 61.9 | 332 | 0 | 73850 | 9 | 0 | 40 | 0 | 0 |
| 100 | 3697 | 61.9 | 372 | 22 | 123336 | 28 | 0 | 46 | 0 | 0 |
| 150 | 4202 | 61.9 | 388 | 28 | 165239 | 39 | 0 | 56 | 0 | 0 |
| 200 | 4704 | 61.9 | 401 | 33 | 234655 | 52 | 0 | 59 | 0 | 0 |

## Gold flows (whole run)

- Commerce income: 469345
- Upkeep paid: 115344 (unpaid: 0)
- Mainland Company paid players: 195677
- Players paid the Company: 279328
- Exchange fees: 6142
- Gold in the world: 36571 at Tide 1 -> 234655 at Tide 200

## Trade

- Exchange fills: 1420 with the Company, 72 between captains (5% player-to-player)
- Freight: 52 delivered, 1 late, 24 expired
- Last traded prices (min-max across ports, vs base value):
  - food: 1.20-1.20 (base 2)
  - timber: 1.71-4.50 (base 3)
  - stone: 1.71-4.50 (base 3)
  - ore: 3.00-3.00 (base 5)
  - fiber: 2.40-6.00 (base 4)
  - resin: 7.50-7.50 (base 5)
  - spice: 18.00-18.00 (base 20)
  - planks: 4.80-12.00 (base 8)
  - canvas: 6.00-15.00 (base 10)
  - iron: 22.50-22.50 (base 15)
  - tools: 18.00-45.00 (base 30)
  - arms: 30.00-30.00 (base 20)
  - cannon: 90.00-90.00 (base 60)

## Conflict

- Wars declared: 0; peace made: 0; wars still active: 0
- Battles: 0 (ships lost: 0)
- Raids: 0 (0 succeeded)
- Islands taken: 0; NPC Captains driven out: 0
- Warships afloat at the end: 59
- Colonies founded: 0

## NPC Captains at the end

- Home pop (min / median / max): 79 / 120 / 220
- Wealth in gold (min / median / max): 606 / 3758 / 11179
- Hall levels: {1: 7, 2: 18, 3: 15}
- Buildings: {'farm': 90, 'housing': 72, 'fishery': 40, 'harbor': 40, 'counting_house': 28, 'quarry': 25, 'lumber_camp': 21, 'sawmill': 13, 'hemp_field': 12, 'shipyard': 12, 'barracks': 12, 'weavery': 8, 'mine': 7, 'smelter': 6, 'market': 5, 'warehouse': 4, 'resin_tapper': 3, 'spice_grove': 3}
- Tides with any starving island: 0
- NPCs with no plan last Tide: 1

