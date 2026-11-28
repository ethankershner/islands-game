# Simulation report: seed 1234, 200 Tides

- Captains: 40 NPC Captains ({'warlord': 10, 'builder': 16, 'trader': 14}), 0 scripted bots
- World: 120 islands, 7 Free Ports
- Balance version: `5aac48d3b26f`
- Run time: 2.8s (14 ms per Tide)

## Over time

| Tide | pop | avg_happiness | buildings | hall_l2_plus | gold_total | freight_delivered_total | wars | warships | islands_taken_total | departed_total |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1640 | 60 | 201 | 0 | 36233 | 0 | 0 | 40 | 0 | 0 |
| 10 | 2000 | 60.2 | 300 | 0 | 32405 | 0 | 0 | 40 | 0 | 0 |
| 25 | 2566 | 60.2 | 315 | 0 | 40128 | 5 | 0 | 40 | 0 | 0 |
| 50 | 3062 | 60.2 | 335 | 3 | 62131 | 17 | 0 | 40 | 0 | 0 |
| 100 | 3480 | 60.2 | 370 | 22 | 108756 | 42 | 0 | 44 | 0 | 0 |
| 150 | 3980 | 60.2 | 388 | 28 | 147184 | 67 | 0 | 51 | 0 | 0 |
| 200 | 4576 | 60.2 | 400 | 32 | 197247 | 93 | 0 | 54 | 0 | 0 |

## Gold flows (whole run)

- Commerce income: 451751
- Upkeep paid: 123216 (unpaid: 0)
- Mainland Company paid players: 197399
- Players paid the Company: 286769
- Exchange fees: 6105
- Gold in the world: 36233 at Tide 1 -> 197247 at Tide 200

## Trade

- Exchange fills: 1520 with the Company, 43 between captains (3% player-to-player)
- Freight: 93 delivered, 3 late, 23 expired
- Last traded prices (min-max across ports, vs base value):
  - food: 1.20-1.20 (base 2)
  - timber: 1.80-4.50 (base 3)
  - stone: 1.78-4.50 (base 3)
  - ore: 2.97-3.00 (base 5)
  - fiber: 2.28-6.00 (base 4)
  - resin: 3.00-7.50 (base 5)
  - spice: 18.00-18.00 (base 20)
  - planks: 4.80-12.00 (base 8)
  - canvas: 6.00-15.00 (base 10)
  - iron: 9.00-22.50 (base 15)
  - tools: 45.00-45.00 (base 30)
  - arms: 30.00-30.00 (base 20)
  - cannon: 90.00-90.00 (base 60)

## Conflict

- Wars declared: 0; peace made: 0; wars still active: 0
- Battles: 0 (ships lost: 0)
- Raids: 0 (0 succeeded)
- Islands taken: 0; NPC Captains driven out: 0
- Warships afloat at the end: 54
- Colonies founded: 0

## NPC Captains at the end

- Home pop (min / median / max): 57 / 117 / 260
- Wealth in gold (min / median / max): 679 / 4354 / 10511
- Hall levels: {1: 8, 2: 16, 3: 16}
- Buildings: {'farm': 85, 'housing': 71, 'fishery': 40, 'harbor': 40, 'quarry': 33, 'counting_house': 30, 'hemp_field': 15, 'lumber_camp': 15, 'sawmill': 12, 'shipyard': 10, 'barracks': 9, 'mine': 9, 'smelter': 7, 'weavery': 7, 'market': 7, 'resin_tapper': 7, 'warehouse': 2, 'spice_grove': 1}
- Tides with any starving island: 0
- NPCs with no plan last Tide: 1

