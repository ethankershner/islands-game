# Simulation report: seed 1234, 200 Tides

- Captains: 40 NPC Captains ({'diplomat': 5, 'trader': 6, 'builder': 18, 'warlord': 6, 'corsair': 5}), 0 scripted bots
- World: 120 islands, 7 Free Ports
- Balance version: `74015f054fd4`
- Run time: 4.2s (21 ms per Tide)

## Over time

| Tide | pop | avg_happiness | buildings | hall_l2_plus | gold_total | freight_delivered_total | wars | warships | islands_taken_total | departed_total |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1640 | 59.5 | 201 | 0 | 36540 | 0 | 0 | 40 | 0 | 0 |
| 10 | 2007 | 60.8 | 295 | 0 | 31892 | 0 | 0 | 40 | 0 | 0 |
| 25 | 2804 | 60.8 | 316 | 0 | 39706 | 0 | 0 | 40 | 0 | 0 |
| 50 | 3093 | 60.8 | 334 | 1 | 65279 | 11 | 0 | 40 | 0 | 0 |
| 100 | 3684 | 60.8 | 372 | 21 | 109718 | 30 | 0 | 42 | 0 | 0 |
| 150 | 4230 | 60.6 | 384 | 25 | 163706 | 48 | 0 | 54 | 0 | 0 |
| 200 | 4967 | 60.6 | 393 | 29 | 219296 | 63 | 1 | 60 | 0 | 0 |

## Gold flows (whole run)

- Commerce income: 448327
- Upkeep paid: 116422 (unpaid: 0)
- Mainland Company paid players: 195884
- Players paid the Company: 273689
- Exchange fees: 6145
- Gold in the world: 36540 at Tide 1 -> 219296 at Tide 200

## Trade

- Exchange fills: 1711 with the Company, 71 between captains (4% player-to-player)
- Freight: 63 delivered, 0 late, 60 expired
- Last traded prices (min-max across ports, vs base value):
  - food: 0.98-1.20 (base 2)
  - timber: 1.80-4.50 (base 3)
  - stone: 1.51-1.80 (base 3)
  - ore: 2.79-3.00 (base 5)
  - fiber: 2.38-2.40 (base 4)
  - resin: 7.28-7.50 (base 5)
  - spice: 18.00-18.00 (base 20)
  - planks: 4.75-12.00 (base 8)
  - canvas: 6.00-15.00 (base 10)
  - iron: 22.50-22.50 (base 15)
  - tools: 44.10-45.00 (base 30)
  - arms: 30.00-30.00 (base 20)
  - cannon: 90.00-90.00 (base 60)

## Conflict

- Wars declared: 4; peace made: 2; wars still active: 1
- Battles: 0 (ships lost: 0)
- Raids: 2 (1 succeeded)
- Islands taken: 0; NPC Captains driven out: 0
- Warships afloat at the end: 60
- Colonies founded: 0

## NPC Captains at the end

- Home pop (min / median / max): 57 / 120 / 220
- Wealth in gold (min / median / max): 752 / 3260 / 10361
- Hall levels: {1: 11, 2: 15, 3: 14}
- Buildings: {'farm': 92, 'housing': 79, 'fishery': 40, 'harbor': 40, 'quarry': 30, 'counting_house': 29, 'barracks': 17, 'lumber_camp': 15, 'shipyard': 11, 'sawmill': 9, 'hemp_field': 8, 'mine': 6, 'resin_tapper': 5, 'smelter': 3, 'spice_grove': 3, 'market': 2, 'warehouse': 2, 'weavery': 2}
- Tides with any starving island: 0
- NPCs with no plan last Tide: 1

