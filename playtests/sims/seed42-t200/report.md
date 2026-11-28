# Simulation report: seed 42, 200 Tides

- Captains: 40 NPC Captains ({'builder': 13, 'diplomat': 4, 'trader': 15, 'warlord': 5, 'corsair': 3}), 0 scripted bots
- World: 120 islands, 7 Free Ports
- Balance version: `eb2bcfdf2c75`
- Run time: 6.2s (31 ms per Tide)

## Over time

| Tide | pop | avg_happiness | buildings | hall_l2_plus | gold_total | freight_delivered_total | wars | warships | islands_taken_total | departed_total | faction_treasury |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1640 | 59.1 | 200 | 0 | 35772 | 0 | 0 | 40 | 0 | 0 | 45 |
| 10 | 2000 | 61 | 310 | 0 | 31988 | 0 | 0 | 40 | 0 | 0 | 571 |
| 25 | 2839 | 61 | 327 | 0 | 39802 | 0 | 0 | 40 | 0 | 0 | 1912 |
| 50 | 3136 | 61 | 342 | 2 | 61537 | 13 | 0 | 40 | 0 | 0 | 4670 |
| 100 | 3592 | 61 | 379 | 25 | 99711 | 32 | 0 | 44 | 0 | 0 | 5466 |
| 150 | 3863 | 61 | 386 | 29 | 139017 | 46 | 1 | 50 | 0 | 0 | 6340 |
| 200 | 4819 | 61 | 389 | 32 | 179978 | 66 | 1 | 54 | 0 | 0 | 7337 |

## Gold flows (whole run)

- Commerce income: 428184
- Upkeep paid: 118494 (unpaid: 0)
- Mainland Company paid players: 200360
- Players paid the Company: 276636
- Exchange fees: 6462
- Gold in the world: 35772 at Tide 1 -> 179978 at Tide 200

## Trade

- Exchange fills: 1516 with the Company, 76 between captains (5% player-to-player)
- Freight: 66 delivered, 0 late, 24 expired
- Last traded prices (min-max across ports, vs base value):
  - food: 1.20-1.20 (base 2)
  - timber: 1.75-4.50 (base 3)
  - stone: 1.71-4.50 (base 3)
  - ore: 2.73-3.00 (base 5)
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

- Wars declared: 10; peace made: 9; wars still active: 1
- Battles: 6 (ships lost: 2)
- Raids: 17 (12 succeeded)
- Islands taken: 0; NPC Captains driven out: 0
- Warships afloat at the end: 54
- Colonies founded: 0

## NPC Captains at the end

- Home pop (min / median / max): 26 / 120 / 291
- Wealth in gold (min / median / max): 552 / 3672 / 8569
- Hall levels: {1: 8, 2: 17, 3: 15}
- Buildings: {'farm': 93, 'housing': 74, 'fishery': 38, 'harbor': 38, 'counting_house': 32, 'quarry': 24, 'barracks': 20, 'lumber_camp': 14, 'mine': 11, 'sawmill': 10, 'shipyard': 8, 'smelter': 7, 'resin_tapper': 6, 'hemp_field': 6, 'weavery': 4, 'warehouse': 3, 'spice_grove': 1}
- Tides with any starving island: 0
- NPCs with no plan last Tide: 2

