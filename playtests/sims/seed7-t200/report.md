# Simulation report: seed 7, 200 Tides

- Captains: 40 NPC Captains ({'builder': 12, 'corsair': 4, 'trader': 15, 'warlord': 9}), 0 scripted bots
- World: 120 islands, 7 Free Ports
- Balance version: `5aac48d3b26f`
- Run time: 4.4s (22 ms per Tide)

## Over time

| Tide | pop | avg_happiness | buildings | hall_l2_plus | gold_total | freight_delivered_total | wars | warships | islands_taken_total | departed_total |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1640 | 60 | 200 | 0 | 36704 | 0 | 0 | 40 | 0 | 0 |
| 10 | 1998 | 60.8 | 283 | 0 | 33724 | 0 | 0 | 40 | 0 | 0 |
| 25 | 2599 | 60.8 | 304 | 0 | 41495 | 0 | 0 | 40 | 0 | 0 |
| 50 | 3131 | 60.8 | 328 | 0 | 65549 | 9 | 0 | 40 | 0 | 0 |
| 100 | 3664 | 60.8 | 367 | 21 | 108193 | 32 | 0 | 44 | 0 | 0 |
| 150 | 4152 | 60.8 | 384 | 26 | 152348 | 50 | 0 | 56 | 0 | 0 |
| 200 | 4570 | 60.8 | 399 | 31 | 202842 | 66 | 0 | 63 | 0 | 0 |

## Gold flows (whole run)

- Commerce income: 459255
- Upkeep paid: 122688 (unpaid: 0)
- Mainland Company paid players: 170212
- Players paid the Company: 272180
- Exchange fees: 5489
- Gold in the world: 36704 at Tide 1 -> 202842 at Tide 200

## Trade

- Exchange fills: 1460 with the Company, 80 between captains (5% player-to-player)
- Freight: 66 delivered, 0 late, 18 expired
- Last traded prices (min-max across ports, vs base value):
  - food: 1.20-1.20 (base 2)
  - timber: 1.80-4.50 (base 3)
  - stone: 1.78-4.50 (base 3)
  - ore: 3.00-3.00 (base 5)
  - fiber: 2.40-2.40 (base 4)
  - resin: 7.50-7.50 (base 5)
  - spice: 18.00-18.00 (base 20)
  - planks: 4.80-12.00 (base 8)
  - canvas: 6.00-15.00 (base 10)
  - iron: 9.00-22.50 (base 15)
  - tools: 44.10-45.00 (base 30)
  - arms: 30.00-30.00 (base 20)
  - cannon: 90.00-90.00 (base 60)

## Conflict

- Wars declared: 5; peace made: 5; wars still active: 0
- Battles: 0 (ships lost: 0)
- Raids: 2 (2 succeeded)
- Islands taken: 0; NPC Captains driven out: 0
- Warships afloat at the end: 63
- Colonies founded: 0

## NPC Captains at the end

- Home pop (min / median / max): 66 / 119 / 192
- Wealth in gold (min / median / max): 916 / 4922 / 9167
- Hall levels: {1: 9, 2: 18, 3: 13}
- Buildings: {'farm': 93, 'housing': 72, 'fishery': 40, 'harbor': 40, 'counting_house': 27, 'quarry': 22, 'lumber_camp': 21, 'barracks': 14, 'shipyard': 13, 'hemp_field': 10, 'sawmill': 9, 'mine': 9, 'smelter': 8, 'weavery': 6, 'market': 5, 'warehouse': 4, 'spice_grove': 3, 'resin_tapper': 3}
- Tides with any starving island: 0
- NPCs with no plan last Tide: 2

