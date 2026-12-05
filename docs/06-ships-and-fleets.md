# 06 · Ships & Fleets

## 6.1 Ship classes

| Class | Role | Speed (hex/Tide) | Hull | Guns | Cargo | Marines cap | Signature | Sight (range / quality) | Crew | Shipyard |
|-------|------|-----------------|------|------|-------|-------------|-----------|------------------------|------|----------|
| **Sloop** | Scout, courier, light raider | 5 | 40 | 4 | 20 | 10 | 1 | 4 / 10 | 8 | L1 |
| **Merchantman** | Bulk trade | 3 | 60 | 2 | 150 | 10 | 3 | 2 / 4 | 12 | L1 |
| **Settler's Barque** | Colonization | 3 | 70 | 0 | 300 + 40 colonists | 0 | 3 | 2 / 4 | 15 | L1 |
| **Brigantine** | Escort, raider, general purpose | 4 | 90 | 10 | 60 | 30 | 2 | 3 / 6 | 20 | L2 |
| **Corsair** *(Brotherhood only)* | Raider, boarder | 5 | 110 | 16 | 50 | 50 | 1.5 | 4 / 8 | 30 | L2 |
| **Frigate** | Main warship | 4 | 160 | 30 | 40 | 60 | 3 | 3 / 6 | 40 | L2 |
| **Bomb Ketch** | Siege ship: mortars (bombard 30) against forts and towns in a blockade | 3 | 120 | 6 | 30 | 20 | 2 | 2 / 4 | 30 | L2 |
| **Galleon** | Armed heavy transport, treasure ship | 3 | 220 | 30 | 200 | 80 | 5 | 2 / 4 | 50 | L3 |
| **Ship of the Line** | Capital ship, fortress-breaker | 2 | 400 | 70 | 30 | 120 | 6 | 2 / 4 | 90 | L3 |

## 6.2 Construction

| Class | Planks | Canvas | Resin | Iron | Cannon | Gold | Build time (Tides) | Upkeep (gold/Tide) |
|-------|--------|--------|-------|------|--------|------|-------------------|--------------------|
| Sloop | 40 | 20 | 10 | 5 | 2 | 100 | 3 | 2 |
| Merchantman | 80 | 30 | 15 | 10 | 1 | 200 | 4 | 4 |
| Settler's Barque | 100 | 40 | 20 | 10 | 0 | 250 | 5 | 5 |
| Brigantine | 90 | 40 | 20 | 15 | 5 | 300 | 5 | 6 |
| Corsair | 110 | 45 | 25 | 25 | 8 | 400 | 5 | 8 |
| Frigate | 150 | 60 | 30 | 40 | 15 | 600 | 7 | 12 |
| Bomb Ketch | 120 | 40 | 25 | 40 | 10 | 500 | 6 | 9 |
| Galleon | 250 | 80 | 45 | 50 | 15 | 900 | 9 | 18 |
| Ship of the Line | 350 | 100 | 60 | 100 | 35 | 1,500 | 12 | 30 |

- The client's **shipwright** lists every class with its role, stats and cost, greys out what the Shipyard's level can't build yet, and marks the goods the island is short of.
- All materials must be in the Shipyard island's storage when construction **starts**. They are consumed up front.
- One ship is built per Shipyard at a time. A Shipyard L2 builds 25% faster, and L3 builds 50% faster.
- **Crew** is taken from the island's pop when the ship launches. If pop is short, the ship launches **undermanned** (see 6.4).
- The upkeep above is in gold. Crews (and colonists aboard) also eat **0.5 Food per head per Tide**, drawn from the **home island first**, and only from the hold if home can't cover it. *(Changed in M3: eating from the hold first consumed a colony's Founding Kit on the way.)*

## 6.3 Fleets

- A **fleet** is 1–20 ships sharing orders. It moves at the speed of its slowest ship.
- Fleets can be **split or merged** in port (taking 1 Tide). Merging or splitting at sea is not supported yet.
- **Allied fleets**, from players whose factions have an Alliance, or members of the same faction, can be put into a **joint fleet** under one commander. All owners keep ownership of their ships.
- **Faction ships** are owned by the faction treasury and assigned to officers (see [08](08-factions-and-diplomacy.md)).

### Fleet stances

| Stance | Effect |
|--------|--------|
| **Aggressive** | Engages any hostile contact. Retreats only after 70% hull loss. +10% damage dealt. |
| **Balanced** (default) | Engages hostiles of equal or weaker estimated strength. Retreats after 40% hull loss. |
| **Evasive** | Avoids combat when possible (+20% withdrawal chance). Retreats after 15% hull loss. −20% damage dealt. |
| **Run Silent** | Signature ×0.6, speed −1. Implies Evasive. Cannot initiate combat. |
| **Boarding** | Attempts to capture rather than sink (see [07](07-combat-raids-colonization.md)). −20% gun damage, +capture chance. |

### Fleet missions (orders)

| Mission | Description |
|---------|-------------|
| **Move** | Follow waypoints |
| **Patrol** | Circle an area of radius ≤ 3. Intercepts detected hostiles inside the area. |
| **Escort** | Follow a named friendly fleet. Joins any battle that fleet is in. |
| **Intercept** | Move toward a detected target's projected position (based on the latest intel). |
| **Blockade** | Hold at an enemy island: it starves and its fort duels you, until it surrenders to your marines (see [07](07-combat-raids-colonization.md) 7.8). |
| **Raid / Assault / Occupy** | Island attacks (see [07](07-combat-raids-colonization.md)) |
| **Plunder** | Hunt merchant traffic in an area. Seizes cargo from beaten merchants. |
| **Colonize** | Settler's Barque only (see [07](07-combat-raids-colonization.md)) |
| **Trade Route** | Repeating load/sell/buy/unload loop (see [02](02-time-and-the-tide.md)) |

## 6.4 Ship condition

| Attribute | Effect |
|-----------|--------|
| **Hull %** | Gun effectiveness = 50% + 50% × hull%. At 0 hull the ship sinks. |
| **Crew %** | Below 100%: guns and speed are reduced in proportion (minimum 40%). Below 25%: the ship cannot sail. |
| **Damage states** (critical hits, ~10% chance per round for a ship taking > 15% hull in that round) | **Dismasted:** speed −50% until repaired. **Fire:** −10% hull per Tide until repaired at port (the crew contains it after 2 Tides). **Gun deck damage:** guns −30%. |
| **Veterancy** | +1 rank after each battle the ship survives (up to 3). Each rank gives +5% damage and +5% withdrawal chance. Lost if the ship is captured. |

## 6.5 Repair

- At a friendly **Shipyard**: 10% of hull restored per Tide. Costs 2 Planks + 1 Resin per 10 hull. Critical damage is cleared in 1 Tide.
- At a friendly **Harbor** without a Shipyard: 5% per Tide at the same cost. This does not clear Dismasted.
- At a **Free Port**: 10% per Tide at 150% cost.
- At sea: no repair. Fire burns out after 2 Tides.

## 6.6 Movement rules

- A ship's speed is the number of hexes it moves per Tide. Reefs, doldrums and storm edges cost extra (see [03](03-world-and-the-storm.md)).
- Paths are computed with A* over hexes, avoiding impassable terrain. The player can override them with manual waypoints.
- Movement happens in **12 sub-steps** per Tide (see [02](02-time-and-the-tide.md)). In each sub-step, a fleet advances `speed / 12` hexes (stored as a fractional position).
- A **contact** happens when hostile fleets occupy the same hex in the same sub-step, or swap hexes between sub-steps.
- A fleet that **enters a battle** stops moving for the rest of that Tide.
- **Docking:** a fleet that reaches a friendly Harbor docks automatically if there is capacity. Docked ships defend alongside the island's Fort.

## 6.7 Cargo

- Cargo capacity is in units, where 1 unit = 1 unit of any good. Gold carried at sea counts as 1 unit per 100 gold.
- Marines take marine capacity, not cargo.
- Colonists take 1 colonist slot each (Settler's Barque only).
- Cargo is **visible to detectors** only on a "Full" fidelity report (see [09](09-intelligence.md)).
