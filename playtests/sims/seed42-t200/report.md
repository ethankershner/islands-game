# Simulation report: seed 42, 200 Tides

- Captains: 40 NPC Captains ({'warlord': 7, 'trader': 11, 'builder': 15, 'diplomat': 1, 'corsair': 3, 'schemer': 3}), 0 scripted bots
- World: 120 islands, 7 Free Ports
- Balance version: `aa10f18ff29d`
- Run time: 7.8s (39 ms per Tide)

## Over time

| Tide | pop | avg_happiness | buildings | hall_l2_plus | gold_total | freight_delivered_total | wars | warships | islands_taken_total | departed_total | faction_treasury |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1640 | 59.1 | 200 | 0 | 36142 | 0 | 0 | 40 | 0 | 0 | 45 |
| 10 | 2000 | 60.9 | 302 | 0 | 34131 | 0 | 0 | 40 | 0 | 0 | 577 |
| 25 | 2829 | 60.9 | 319 | 0 | 38053 | 1 | 0 | 40 | 0 | 0 | 1982 |
| 50 | 3125 | 60.9 | 333 | 0 | 62841 | 9 | 0 | 40 | 0 | 0 | 4690 |
| 100 | 3606 | 60.9 | 377 | 21 | 94577 | 27 | 0 | 42 | 0 | 0 | 5481 |
| 150 | 4042 | 60.9 | 386 | 31 | 139672 | 43 | 0 | 50 | 0 | 0 | 6535 |
| 200 | 4468 | 60.9 | 395 | 31 | 202173 | 61 | 0 | 60 | 0 | 0 | 7653 |

## Gold flows (whole run)

- Commerce income: 436327
- Upkeep paid: 115462 (unpaid: 0)
- Mainland Company paid players: 202061
- Players paid the Company: 272330
- Exchange fees: 6629
- Gold in the world: 36142 at Tide 1 -> 202173 at Tide 200

## Trade

- Exchange fills: 1560 with the Company, 97 between captains (6% player-to-player)
- Freight: 61 delivered, 1 late, 47 expired
- Last traded prices (min-max across ports, vs base value):
  - food: 1.16-1.20 (base 2)
  - timber: 1.80-4.50 (base 3)
  - stone: 1.71-4.50 (base 3)
  - ore: 2.85-3.00 (base 5)
  - fiber: 2.40-2.40 (base 4)
  - resin: 3.00-7.50 (base 5)
  - planks: 4.80-12.00 (base 8)
  - canvas: 6.00-15.00 (base 10)
  - iron: 9.00-22.50 (base 15)
  - tools: 43.65-45.00 (base 30)
  - arms: 30.00-30.00 (base 20)
  - cannon: 90.00-90.00 (base 60)

## Conflict

- Wars declared: 1; peace made: 1; wars still active: 0
- Battles: 2 (ships lost: 0)
- Raids: 2 (0 succeeded)
- Islands taken: 0; NPC Captains driven out: 0
- Warships afloat at the end: 60
- Colonies founded: 0

## NPC Captains at the end

- Home pop (min / median / max): 62 / 120 / 193
- Wealth in gold (min / median / max): 1208 / 5399 / 10062
- Hall levels: {1: 9, 2: 15, 3: 16}
- Buildings: {'farm': 85, 'housing': 69, 'fishery': 40, 'harbor': 40, 'counting_house': 30, 'quarry': 29, 'lumber_camp': 17, 'barracks': 11, 'mine': 11, 'sawmill': 11, 'shipyard': 10, 'hemp_field': 10, 'smelter': 9, 'resin_tapper': 8, 'weavery': 4, 'warehouse': 4, 'watchtower': 3, 'market': 2, 'spice_grove': 2}
- Tides with any starving island: 0
- NPCs with no plan last Tide: 1

