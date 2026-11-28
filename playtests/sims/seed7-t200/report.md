# Simulation report: seed 7, 200 Tides

- Captains: 40 NPC Captains ({'builder': 14, 'warlord': 4, 'trader': 11, 'diplomat': 5, 'corsair': 1, 'schemer': 5}), 0 scripted bots
- World: 120 islands, 7 Free Ports
- Balance version: `58fa884ee9ca`
- Run time: 11.0s (55 ms per Tide)

## Over time

| Tide | pop | avg_happiness | buildings | hall_l2_plus | gold_total | freight_delivered_total | wars | warships | islands_taken_total | departed_total | faction_treasury |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1640 | 60 | 200 | 0 | 34726 | 0 | 0 | 40 | 0 | 0 | 38 |
| 10 | 2014 | 62.3 | 334 | 0 | 31512 | 0 | 0 | 40 | 0 | 0 | 529 |
| 25 | 2889 | 62.3 | 359 | 0 | 39248 | 1 | 0 | 40 | 0 | 0 | 1950 |
| 50 | 3248 | 62.6 | 360 | 1 | 62338 | 14 | 0 | 40 | 0 | 0 | 4385 |
| 100 | 3579 | 62.6 | 383 | 28 | 110229 | 29 | 0 | 41 | 0 | 0 | 6239 |
| 150 | 3971 | 62.6 | 392 | 35 | 139307 | 42 | 0 | 45 | 0 | 0 | 7602 |
| 200 | 4818 | 62.6 | 409 | 39 | 199656 | 57 | 0 | 49 | 0 | 0 | 7899 |

## Gold flows (whole run)

- Commerce income: 467404
- Upkeep paid: 116426 (unpaid: 0)
- Mainland Company paid players: 219590
- Players paid the Company: 298992
- Exchange fees: 6992
- Gold in the world: 34726 at Tide 1 -> 199656 at Tide 200

## Trade

- Exchange fills: 1393 with the Company, 69 between captains (5% player-to-player)
- Freight: 57 delivered, 0 late, 44 expired
- Last traded prices (min-max across ports, vs base value):
  - food: 1.14-1.20 (base 2)
  - timber: 1.89-4.50 (base 3)
  - stone: 1.71-4.50 (base 3)
  - ore: 3.00-3.00 (base 5)
  - fiber: 2.38-2.40 (base 4)
  - resin: 2.97-7.50 (base 5)
  - spice: 18.00-18.00 (base 20)
  - planks: 4.66-4.80 (base 8)
  - canvas: 5.70-15.00 (base 10)
  - iron: 22.50-22.50 (base 15)
  - tools: 44.10-45.00 (base 30)
  - cannon: 90.00-90.00 (base 60)

## Conflict

- Wars declared: 0; peace made: 0; wars still active: 0
- Battles: 0 (ships lost: 0)
- Raids: 0 (0 succeeded)
- Islands taken: 0; NPC Captains driven out: 0
- Warships afloat at the end: 49
- Colonies founded: 0

## NPC Captains at the end

- Home pop (min / median / max): 45 / 112 / 288
- Wealth in gold (min / median / max): 920 / 4199 / 12611
- Hall levels: {1: 1, 2: 18, 3: 21}
- Buildings: {'farm': 82, 'housing': 65, 'fishery': 40, 'harbor': 40, 'counting_house': 40, 'quarry': 27, 'lumber_camp': 21, 'sawmill': 20, 'hemp_field': 17, 'mine': 10, 'weavery': 9, 'market': 7, 'smelter': 7, 'resin_tapper': 6, 'shipyard': 5, 'warehouse': 5, 'watchtower': 5, 'spice_grove': 3}
- Tides with any starving island: 0
- NPCs with no plan last Tide: 2

