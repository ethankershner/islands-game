# Simulation report: seed 42, 200 Tides

- Captains: 40 NPC Captains ({'warlord': 7, 'trader': 11, 'builder': 15, 'diplomat': 1, 'corsair': 3, 'schemer': 3}), 0 scripted bots
- World: 120 islands, 7 Free Ports
- Balance version: `58fa884ee9ca`
- Run time: 11.4s (57 ms per Tide)

## Over time

| Tide | pop | avg_happiness | buildings | hall_l2_plus | gold_total | freight_delivered_total | wars | warships | islands_taken_total | departed_total | faction_treasury |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1640 | 59.1 | 200 | 0 | 34642 | 0 | 0 | 40 | 0 | 0 | 45 |
| 10 | 2000 | 60.9 | 338 | 0 | 32148 | 0 | 0 | 40 | 0 | 0 | 577 |
| 25 | 2845 | 60.9 | 357 | 0 | 35162 | 0 | 0 | 40 | 0 | 0 | 2009 |
| 50 | 3110 | 60.9 | 360 | 1 | 55605 | 7 | 0 | 40 | 0 | 0 | 4711 |
| 100 | 3344 | 60.9 | 378 | 30 | 94716 | 25 | 0 | 40 | 0 | 0 | 5539 |
| 150 | 3651 | 60.9 | 395 | 38 | 119577 | 43 | 0 | 48 | 0 | 0 | 6355 |
| 200 | 4028 | 60.6 | 403 | 38 | 150384 | 60 | 1 | 62 | 0 | 0 | 7258 |

## Gold flows (whole run)

- Commerce income: 415061
- Upkeep paid: 118680 (unpaid: 677)
- Mainland Company paid players: 226392
- Players paid the Company: 311644
- Exchange fees: 7200
- Gold in the world: 34642 at Tide 1 -> 150384 at Tide 200

## Trade

- Exchange fills: 1528 with the Company, 75 between captains (5% player-to-player)
- Freight: 60 delivered, 0 late, 46 expired
- Last traded prices (min-max across ports, vs base value):
  - food: 1.16-1.20 (base 2)
  - timber: 1.82-4.50 (base 3)
  - stone: 1.78-4.50 (base 3)
  - ore: 2.46-3.00 (base 5)
  - fiber: 2.40-2.40 (base 4)
  - resin: 3.00-7.50 (base 5)
  - spice: 18.00-18.00 (base 20)
  - planks: 4.80-12.00 (base 8)
  - canvas: 6.00-15.00 (base 10)
  - iron: 9.00-22.50 (base 15)
  - tools: 43.20-45.00 (base 30)
  - arms: 30.00-30.00 (base 20)
  - cannon: 90.00-90.00 (base 60)

## Conflict

- Wars declared: 2; peace made: 1; wars still active: 1
- Battles: 0 (ships lost: 0)
- Raids: 0 (0 succeeded)
- Islands taken: 0; NPC Captains driven out: 0
- Warships afloat at the end: 62
- Colonies founded: 0

## NPC Captains at the end

- Home pop (min / median / max): 21 / 94 / 191
- Wealth in gold (min / median / max): 424 / 3087 / 9490
- Hall levels: {1: 2, 2: 23, 3: 15}
- Buildings: {'farm': 80, 'housing': 64, 'fishery': 40, 'harbor': 40, 'counting_house': 40, 'quarry': 29, 'lumber_camp': 17, 'mine': 15, 'sawmill': 14, 'hemp_field': 11, 'shipyard': 10, 'barracks': 10, 'smelter': 9, 'resin_tapper': 9, 'weavery': 5, 'market': 3, 'watchtower': 3, 'warehouse': 2, 'spice_grove': 2}
- Tides with any starving island: 0
- NPCs with no plan last Tide: 0

