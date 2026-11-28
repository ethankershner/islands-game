# Simulation report: seed 1234, 200 Tides

- Captains: 40 NPC Captains ({'trader': 15, 'builder': 12, 'diplomat': 5, 'warlord': 5, 'schemer': 1, 'corsair': 2}), 0 scripted bots
- World: 120 islands, 7 Free Ports
- Balance version: `aa10f18ff29d`
- Run time: 8.3s (41 ms per Tide)

## Over time

| Tide | pop | avg_happiness | buildings | hall_l2_plus | gold_total | freight_delivered_total | wars | warships | islands_taken_total | departed_total | faction_treasury |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1640 | 59.5 | 201 | 0 | 35887 | 0 | 0 | 40 | 0 | 0 | 59 |
| 10 | 2007 | 60.8 | 308 | 0 | 31739 | 0 | 0 | 40 | 0 | 0 | 762 |
| 25 | 2801 | 60.8 | 332 | 0 | 39025 | 2 | 0 | 40 | 0 | 0 | 2656 |
| 50 | 3183 | 60.8 | 348 | 1 | 63502 | 10 | 0 | 40 | 0 | 0 | 4364 |
| 100 | 3706 | 60.8 | 381 | 26 | 100403 | 33 | 0 | 44 | 0 | 0 | 5533 |
| 150 | 4121 | 60.8 | 391 | 33 | 149022 | 51 | 0 | 50 | 0 | 0 | 6341 |
| 200 | 4712 | 60.8 | 403 | 35 | 208411 | 69 | 0 | 55 | 0 | 0 | 7395 |

## Gold flows (whole run)

- Commerce income: 460849
- Upkeep paid: 117140 (unpaid: 0)
- Mainland Company paid players: 197748
- Players paid the Company: 276151
- Exchange fees: 6040
- Gold in the world: 35887 at Tide 1 -> 208411 at Tide 200

## Trade

- Exchange fills: 1460 with the Company, 39 between captains (3% player-to-player)
- Freight: 69 delivered, 1 late, 13 expired
- Last traded prices (min-max across ports, vs base value):
  - food: 1.20-1.20 (base 2)
  - timber: 1.80-4.50 (base 3)
  - stone: 1.51-4.50 (base 3)
  - ore: 2.91-3.00 (base 5)
  - fiber: 2.33-2.40 (base 4)
  - resin: 3.00-7.50 (base 5)
  - spice: 18.00-18.00 (base 20)
  - planks: 4.80-12.00 (base 8)
  - canvas: 6.00-15.00 (base 10)
  - iron: 22.50-22.50 (base 15)
  - tools: 45.00-45.00 (base 30)
  - arms: 12.12-30.00 (base 20)
  - cannon: 90.00-90.00 (base 60)

## Conflict

- Wars declared: 2; peace made: 1; wars still active: 0
- Battles: 0 (ships lost: 0)
- Raids: 8 (4 succeeded)
- Islands taken: 0; NPC Captains driven out: 0
- Warships afloat at the end: 55
- Colonies founded: 0

## NPC Captains at the end

- Home pop (min / median / max): 34 / 120 / 212
- Wealth in gold (min / median / max): 703 / 4561 / 10848
- Hall levels: {1: 5, 2: 16, 3: 19}
- Buildings: {'farm': 90, 'housing': 73, 'fishery': 40, 'harbor': 40, 'counting_house': 33, 'quarry': 31, 'hemp_field': 16, 'lumber_camp': 15, 'barracks': 12, 'mine': 11, 'smelter': 9, 'sawmill': 9, 'shipyard': 7, 'weavery': 5, 'market': 3, 'resin_tapper': 3, 'spice_grove': 3, 'warehouse': 2, 'watchtower': 1}
- Tides with any starving island: 0
- NPCs with no plan last Tide: 0

