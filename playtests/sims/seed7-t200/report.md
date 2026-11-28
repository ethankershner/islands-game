# Simulation report: seed 7, 200 Tides

- Captains: 40 NPC Captains ({'builder': 14, 'warlord': 4, 'trader': 11, 'diplomat': 5, 'corsair': 1, 'schemer': 5}), 0 scripted bots
- World: 120 islands, 7 Free Ports
- Balance version: `aa10f18ff29d`
- Run time: 10.1s (50 ms per Tide)

## Over time

| Tide | pop | avg_happiness | buildings | hall_l2_plus | gold_total | freight_delivered_total | wars | warships | islands_taken_total | departed_total | faction_treasury |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1640 | 60 | 200 | 0 | 35476 | 0 | 0 | 40 | 0 | 0 | 38 |
| 10 | 2014 | 62.3 | 318 | 0 | 30699 | 0 | 0 | 40 | 0 | 0 | 529 |
| 25 | 2867 | 62.3 | 339 | 0 | 39680 | 1 | 0 | 40 | 0 | 0 | 1890 |
| 50 | 3248 | 62.6 | 348 | 0 | 63763 | 14 | 0 | 40 | 0 | 0 | 4290 |
| 100 | 3719 | 62.6 | 380 | 28 | 109195 | 28 | 0 | 42 | 0 | 0 | 6070 |
| 150 | 4140 | 62.6 | 391 | 35 | 135112 | 42 | 0 | 47 | 0 | 0 | 7441 |
| 200 | 4690 | 62.6 | 402 | 36 | 211303 | 60 | 0 | 51 | 0 | 0 | 7684 |

## Gold flows (whole run)

- Commerce income: 461505
- Upkeep paid: 115134 (unpaid: 0)
- Mainland Company paid players: 208371
- Players paid the Company: 281563
- Exchange fees: 6864
- Gold in the world: 35476 at Tide 1 -> 211303 at Tide 200

## Trade

- Exchange fills: 1426 with the Company, 111 between captains (7% player-to-player)
- Freight: 60 delivered, 0 late, 38 expired
- Last traded prices (min-max across ports, vs base value):
  - food: 1.20-1.20 (base 2)
  - timber: 1.75-4.50 (base 3)
  - stone: 1.71-4.50 (base 3)
  - ore: 2.85-3.00 (base 5)
  - fiber: 2.28-2.40 (base 4)
  - resin: 3.00-7.50 (base 5)
  - spice: 18.00-18.00 (base 20)
  - planks: 4.80-12.00 (base 8)
  - canvas: 6.00-6.00 (base 10)
  - iron: 22.50-22.50 (base 15)
  - tools: 18.00-45.00 (base 30)
  - arms: 30.00-30.00 (base 20)
  - cannon: 90.00-90.00 (base 60)

## Conflict

- Wars declared: 0; peace made: 0; wars still active: 0
- Battles: 0 (ships lost: 0)
- Raids: 0 (0 succeeded)
- Islands taken: 0; NPC Captains driven out: 0
- Warships afloat at the end: 51
- Colonies founded: 0

## NPC Captains at the end

- Home pop (min / median / max): 66 / 118 / 266
- Wealth in gold (min / median / max): 1525 / 4598 / 13033
- Hall levels: {1: 4, 2: 17, 3: 19}
- Buildings: {'farm': 84, 'housing': 68, 'fishery': 40, 'harbor': 40, 'counting_house': 35, 'quarry': 26, 'lumber_camp': 21, 'sawmill': 16, 'hemp_field': 16, 'weavery': 9, 'mine': 9, 'smelter': 6, 'shipyard': 5, 'barracks': 5, 'resin_tapper': 5, 'warehouse': 5, 'watchtower': 5, 'market': 4, 'spice_grove': 3}
- Tides with any starving island: 0
- NPCs with no plan last Tide: 1

