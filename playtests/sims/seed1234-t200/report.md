# Simulation report: seed 1234, 200 Tides

- Captains: 40 NPC Captains ({'trader': 15, 'builder': 12, 'diplomat': 5, 'warlord': 5, 'schemer': 1, 'corsair': 2}), 0 scripted bots
- World: 120 islands, 7 Free Ports
- Balance version: `58fa884ee9ca`
- Run time: 12.4s (62 ms per Tide)

## Over time

| Tide | pop | avg_happiness | buildings | hall_l2_plus | gold_total | freight_delivered_total | wars | warships | islands_taken_total | departed_total | faction_treasury |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1640 | 59.5 | 201 | 0 | 34837 | 0 | 0 | 40 | 0 | 0 | 59 |
| 10 | 2007 | 60.8 | 331 | 0 | 32201 | 0 | 0 | 40 | 0 | 0 | 762 |
| 25 | 2825 | 60.8 | 355 | 0 | 38533 | 2 | 0 | 40 | 0 | 0 | 2679 |
| 50 | 3164 | 60.8 | 362 | 2 | 61202 | 9 | 0 | 40 | 0 | 0 | 4402 |
| 100 | 3436 | 60.8 | 384 | 31 | 94493 | 29 | 0 | 43 | 0 | 0 | 5539 |
| 150 | 3745 | 60.8 | 399 | 40 | 111332 | 48 | 0 | 50 | 0 | 0 | 6219 |
| 200 | 4603 | 60.1 | 412 | 40 | 145211 | 68 | 2 | 56 | 0 | 0 | 7103 |

## Gold flows (whole run)

- Commerce income: 442978
- Upkeep paid: 121025 (unpaid: 908)
- Mainland Company paid players: 205607
- Players paid the Company: 315227
- Exchange fees: 6456
- Gold in the world: 34837 at Tide 1 -> 145211 at Tide 200

## Trade

- Exchange fills: 1442 with the Company, 49 between captains (3% player-to-player)
- Freight: 68 delivered, 0 late, 19 expired
- Last traded prices (min-max across ports, vs base value):
  - food: 1.18-1.20 (base 2)
  - timber: 1.80-4.50 (base 3)
  - stone: 1.80-4.50 (base 3)
  - ore: 2.70-3.00 (base 5)
  - fiber: 2.38-2.40 (base 4)
  - resin: 3.00-7.50 (base 5)
  - spice: 18.00-18.00 (base 20)
  - planks: 4.66-12.00 (base 8)
  - canvas: 6.00-15.00 (base 10)
  - iron: 22.50-22.50 (base 15)
  - tools: 18.00-45.00 (base 30)
  - arms: 30.00-30.00 (base 20)
  - cannon: 90.00-90.00 (base 60)

## Conflict

- Wars declared: 9; peace made: 7; wars still active: 2
- Battles: 2 (ships lost: 2)
- Raids: 0 (0 succeeded)
- Islands taken: 0; NPC Captains driven out: 0
- Warships afloat at the end: 56
- Colonies founded: 0

## NPC Captains at the end

- Home pop (min / median / max): 18 / 89 / 242
- Wealth in gold (min / median / max): 725 / 3077 / 9174
- Hall levels: {2: 19, 3: 21}
- Buildings: {'farm': 88, 'housing': 73, 'fishery': 40, 'harbor': 40, 'counting_house': 40, 'quarry': 30, 'barracks': 23, 'lumber_camp': 14, 'hemp_field': 13, 'sawmill': 11, 'mine': 10, 'shipyard': 7, 'smelter': 6, 'resin_tapper': 6, 'weavery': 4, 'market': 2, 'spice_grove': 2, 'warehouse': 2, 'watchtower': 1}
- Tides with any starving island: 0
- NPCs with no plan last Tide: 1

