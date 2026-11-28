# Simulation report: seed 42, 200 Tides

- Captains: 40 NPC Captains ({'builder': 13, 'diplomat': 4, 'trader': 15, 'warlord': 5, 'corsair': 3}), 0 scripted bots
- World: 120 islands, 7 Free Ports
- Balance version: `74015f054fd4`
- Run time: 4.0s (20 ms per Tide)

## Over time

| Tide | pop | avg_happiness | buildings | hall_l2_plus | gold_total | freight_delivered_total | wars | warships | islands_taken_total | departed_total |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1640 | 59.1 | 200 | 0 | 35831 | 0 | 0 | 40 | 0 | 0 |
| 10 | 2000 | 61 | 310 | 0 | 32648 | 0 | 0 | 40 | 0 | 0 |
| 25 | 2839 | 61 | 327 | 0 | 41603 | 0 | 0 | 40 | 0 | 0 |
| 50 | 3136 | 61 | 342 | 2 | 65405 | 13 | 0 | 40 | 0 | 0 |
| 100 | 3598 | 61 | 378 | 24 | 111386 | 32 | 0 | 43 | 0 | 0 |
| 150 | 3875 | 61 | 385 | 30 | 158073 | 48 | 1 | 49 | 0 | 0 |
| 200 | 4552 | 61 | 399 | 33 | 218173 | 69 | 0 | 54 | 0 | 0 |

## Gold flows (whole run)

- Commerce income: 426116
- Upkeep paid: 117856 (unpaid: 0)
- Mainland Company paid players: 197393
- Players paid the Company: 253357
- Exchange fees: 6316
- Gold in the world: 35831 at Tide 1 -> 218173 at Tide 200

## Trade

- Exchange fills: 1495 with the Company, 86 between captains (5% player-to-player)
- Freight: 69 delivered, 0 late, 24 expired
- Last traded prices (min-max across ports, vs base value):
  - food: 1.20-1.20 (base 2)
  - timber: 1.71-4.50 (base 3)
  - stone: 1.71-4.50 (base 3)
  - ore: 2.64-3.00 (base 5)
  - fiber: 2.40-2.40 (base 4)
  - resin: 3.00-7.50 (base 5)
  - spice: 18.00-18.00 (base 20)
  - planks: 4.80-12.00 (base 8)
  - canvas: 6.00-15.00 (base 10)
  - iron: 22.50-22.50 (base 15)
  - tools: 17.10-45.00 (base 30)
  - arms: 30.00-30.00 (base 20)
  - cannon: 90.00-90.00 (base 60)

## Conflict

- Wars declared: 6; peace made: 6; wars still active: 0
- Battles: 5 (ships lost: 0)
- Raids: 3 (1 succeeded)
- Islands taken: 0; NPC Captains driven out: 0
- Warships afloat at the end: 54
- Colonies founded: 0

## NPC Captains at the end

- Home pop (min / median / max): 62 / 116 / 260
- Wealth in gold (min / median / max): 205 / 3542 / 8680
- Hall levels: {1: 7, 2: 17, 3: 16}
- Buildings: {'farm': 85, 'housing': 70, 'harbor': 40, 'fishery': 39, 'counting_house': 32, 'quarry': 30, 'lumber_camp': 16, 'mine': 13, 'barracks': 13, 'sawmill': 13, 'hemp_field': 10, 'smelter': 10, 'shipyard': 8, 'weavery': 7, 'resin_tapper': 6, 'warehouse': 5, 'market': 1, 'spice_grove': 1}
- Tides with any starving island: 0
- NPCs with no plan last Tide: 3

