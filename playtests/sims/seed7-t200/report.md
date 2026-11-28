# Simulation report: seed 7, 200 Tides

- Captains: 40 NPC Captains ({'builder': 11, 'trader': 14, 'warlord': 8, 'corsair': 4, 'diplomat': 3}), 0 scripted bots
- World: 120 islands, 7 Free Ports
- Balance version: `eb2bcfdf2c75`
- Run time: 6.2s (31 ms per Tide)

## Over time

| Tide | pop | avg_happiness | buildings | hall_l2_plus | gold_total | freight_delivered_total | wars | warships | islands_taken_total | departed_total | faction_treasury |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1640 | 60 | 200 | 0 | 36526 | 0 | 0 | 40 | 0 | 0 | 38 |
| 10 | 2012 | 61.9 | 291 | 0 | 33077 | 0 | 0 | 40 | 0 | 0 | 555 |
| 25 | 2827 | 61.9 | 312 | 0 | 42191 | 1 | 0 | 40 | 0 | 0 | 1972 |
| 50 | 3211 | 61.9 | 332 | 0 | 69512 | 9 | 0 | 40 | 0 | 0 | 4438 |
| 100 | 3683 | 61.9 | 371 | 24 | 110738 | 27 | 0 | 46 | 0 | 0 | 6099 |
| 150 | 4231 | 61.9 | 389 | 29 | 143573 | 40 | 0 | 55 | 0 | 0 | 7408 |
| 200 | 4854 | 61.9 | 397 | 31 | 201030 | 58 | 1 | 65 | 0 | 0 | 7786 |

## Gold flows (whole run)

- Commerce income: 472094
- Upkeep paid: 115536 (unpaid: 0)
- Mainland Company paid players: 195351
- Players paid the Company: 296889
- Exchange fees: 6202
- Gold in the world: 36526 at Tide 1 -> 201030 at Tide 200

## Trade

- Exchange fills: 1437 with the Company, 74 between captains (5% player-to-player)
- Freight: 58 delivered, 0 late, 21 expired
- Last traded prices (min-max across ports, vs base value):
  - food: 1.14-1.20 (base 2)
  - timber: 1.71-4.50 (base 3)
  - stone: 1.71-4.50 (base 3)
  - ore: 2.97-3.00 (base 5)
  - fiber: 2.40-6.00 (base 4)
  - resin: 3.00-7.50 (base 5)
  - spice: 18.00-18.00 (base 20)
  - planks: 4.80-12.00 (base 8)
  - canvas: 6.00-15.00 (base 10)
  - iron: 9.00-22.50 (base 15)
  - tools: 42.75-45.00 (base 30)
  - arms: 30.00-30.00 (base 20)
  - cannon: 90.00-90.00 (base 60)

## Conflict

- Wars declared: 1; peace made: 0; wars still active: 1
- Battles: 2 (ships lost: 0)
- Raids: 5 (3 succeeded)
- Islands taken: 0; NPC Captains driven out: 0
- Warships afloat at the end: 65
- Colonies founded: 0

## NPC Captains at the end

- Home pop (min / median / max): 54 / 120 / 220
- Wealth in gold (min / median / max): 839 / 4116 / 12646
- Hall levels: {1: 9, 2: 15, 3: 16}
- Buildings: {'farm': 89, 'housing': 77, 'fishery': 40, 'harbor': 39, 'counting_house': 28, 'quarry': 25, 'lumber_camp': 21, 'barracks': 15, 'sawmill': 12, 'shipyard': 11, 'hemp_field': 9, 'mine': 7, 'smelter': 6, 'market': 5, 'weavery': 4, 'warehouse': 3, 'resin_tapper': 3, 'spice_grove': 3}
- Tides with any starving island: 0
- NPCs with no plan last Tide: 2

