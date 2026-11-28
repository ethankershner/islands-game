# Simulation report: seed 1234, 200 Tides

- Captains: 40 NPC Captains ({'diplomat': 5, 'trader': 6, 'builder': 18, 'warlord': 6, 'corsair': 5}), 0 scripted bots
- World: 120 islands, 7 Free Ports
- Balance version: `eb2bcfdf2c75`
- Run time: 6.5s (32 ms per Tide)

## Over time

| Tide | pop | avg_happiness | buildings | hall_l2_plus | gold_total | freight_delivered_total | wars | warships | islands_taken_total | departed_total | faction_treasury |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1640 | 59.5 | 201 | 0 | 36487 | 0 | 0 | 40 | 0 | 0 | 59 |
| 10 | 2007 | 60.8 | 295 | 0 | 31282 | 0 | 0 | 40 | 0 | 0 | 762 |
| 25 | 2804 | 60.8 | 316 | 0 | 38012 | 0 | 0 | 40 | 0 | 0 | 2591 |
| 50 | 3093 | 60.8 | 334 | 1 | 60316 | 11 | 0 | 40 | 0 | 0 | 4333 |
| 100 | 3708 | 60.8 | 375 | 22 | 95900 | 30 | 0 | 42 | 0 | 0 | 5515 |
| 150 | 4321 | 60.8 | 389 | 26 | 131919 | 47 | 0 | 53 | 0 | 0 | 6484 |
| 200 | 5126 | 60.5 | 392 | 29 | 182468 | 61 | 0 | 62 | 0 | 0 | 7650 |

## Gold flows (whole run)

- Commerce income: 453037
- Upkeep paid: 117010 (unpaid: 0)
- Mainland Company paid players: 192143
- Players paid the Company: 292901
- Exchange fees: 6102
- Gold in the world: 36487 at Tide 1 -> 182468 at Tide 200

## Trade

- Exchange fills: 1687 with the Company, 77 between captains (4% player-to-player)
- Freight: 61 delivered, 0 late, 64 expired
- Last traded prices (min-max across ports, vs base value):
  - food: 0.98-1.20 (base 2)
  - timber: 1.80-4.50 (base 3)
  - stone: 1.48-4.50 (base 3)
  - ore: 2.85-3.00 (base 5)
  - fiber: 2.33-2.40 (base 4)
  - resin: 3.00-7.50 (base 5)
  - spice: 18.00-18.00 (base 20)
  - planks: 4.66-12.00 (base 8)
  - canvas: 6.00-15.00 (base 10)
  - iron: 22.50-22.50 (base 15)
  - tools: 18.18-45.00 (base 30)
  - arms: 30.00-30.00 (base 20)
  - cannon: 90.00-90.00 (base 60)

## Conflict

- Wars declared: 3; peace made: 2; wars still active: 0
- Battles: 0 (ships lost: 0)
- Raids: 15 (14 succeeded)
- Islands taken: 0; NPC Captains driven out: 0
- Warships afloat at the end: 62
- Colonies founded: 0

## NPC Captains at the end

- Home pop (min / median / max): 26 / 120 / 224
- Wealth in gold (min / median / max): 1002 / 3146 / 11083
- Hall levels: {1: 11, 2: 14, 3: 15}
- Buildings: {'farm': 89, 'housing': 80, 'fishery': 39, 'harbor': 39, 'counting_house': 29, 'quarry': 28, 'barracks': 18, 'lumber_camp': 14, 'hemp_field': 11, 'shipyard': 11, 'sawmill': 9, 'mine': 6, 'smelter': 4, 'weavery': 4, 'resin_tapper': 4, 'warehouse': 4, 'spice_grove': 2, 'market': 1}
- Tides with any starving island: 0
- NPCs with no plan last Tide: 0

