# 07 · Combat, Raids & Colonization

## 7.1 When does combat happen?

Combat happens only between parties that are **hostile**:
- their factions are at **War** (see [08](08-factions-and-diplomacy.md)), or
- one side is **Brotherhood** (pirates), or
- one side is the **Deep** (NPCs), or
- one side has a standing **Plunder** order and the other is an **unprotected independent** (this generates Infamy).

A **contact** (see [06](06-ships-and-fleets.md)) becomes a battle if:
1. at least one side's stance or mission would engage, **and**
2. the engaging side has **detected** the other (any fidelity), **or** they are in the same hex at the end of movement. Two fleets in the same hex always find each other.

Fleets that both want to avoid a fight simply pass each other: there is no contact, and neither stops. After an escape or a surrender, the same pair of fleets ignore each other for one Tide, so they can part ways. *(Playtest run-002 W4: otherwise they froze each other in place every Tide.)*

The non-engaging side can attempt to **evade before battle**:

```
evade_chance = clamp(0.30 + 0.15 × (evader_speed − pursuer_speed) + stance_bonus, 0.05, 0.90)
stance_bonus: Evasive +0.20, Run Silent +0.30, Aggressive −0.20
```

## 7.2 Sea battle resolution

A battle lasts up to **3 rounds per Tide**. If both sides are still present and neither has withdrawn, the battle **continues next Tide**, and neither fleet can move. Each round:

**1. Firepower per ship**
```
fire = guns
     × (0.5 + 0.5 × hull%)            // damaged ships fire less
     × crew_factor                     // see 06, min 0.4
     × stance_mod                      // Aggressive 1.10, Evasive 0.80, Boarding 0.80
     × faction_mod                     // e.g. Kingdom +15%, see 08
     × veterancy_mod                   // +5% per rank
     × uniform_random(0.85, 1.15)
```

**2. Damage allocation.** Each side's total fire is spread across enemy ships in proportion to **signature** (bigger ships draw more fire). There is a +25% weight on ships already below 50% hull (finishing).

**3. Apply damage.** Hull points are lost 1:1 with fire. Check critical hits ([06](06-ships-and-fleets.md) 6.4).

**4. Sinking and capture.** At 0 hull, a ship sinks, and 50% of its crew pop is lost (the rest are rescued and return home). A ship at ≤ 20% hull may **strike its colours** if the enemy is in Boarding stance (see 7.3).

**5. Withdrawal check.** If a side's cumulative hull loss in this battle exceeds its stance threshold, it attempts to withdraw:
```
withdraw_chance = clamp(0.50 + 0.15 × (own_slowest_speed − enemy_fastest_speed) + stance_bonus + veterancy, 0.10, 0.95)
```
If it succeeds, the fleet breaks off and moves 1 hex away from the enemy. If it fails, combat continues.

**Why numbers matter** (concept board: "More ships in a fleet = higher probability of victory"): damage is spread over many hulls while each ship's guns keep firing, so bigger fleets lose a smaller share of their strength per round. This produces Lanchester-like returns to concentration.

### Worked example
3 Frigates (90 guns, 480 hull) vs 5 Brigantines (50 guns, 450 hull), both Balanced:
- R1: Frigates deal ~90 and Brigs lose about 1 ship's worth. Brigs deal ~50, spread over 3 frigates.
- After R2, the Brigs have lost ~40% of hull and attempt to withdraw. Brig speed 4 vs Frigate speed 4 → 50%.
- Expected result: the Frigates win, losing ~20% of hull. Equal-cost forces (1,800g vs 1,500g) favour the bigger ships, which is intended: capital investment pays off, but Brigs are cheaper and faster.

### Battle reports

Each participant receives a round-by-round report: ships on each side, damage dealt and taken, sinkings, captures, withdrawals, loot. Reports to the losing side list enemy ships at **Sighting** fidelity at best, unless they win or capture an enemy ship.

## 7.3 Boarding and seizing ships

- A side in **Boarding** stance with marines aboard can capture enemy ships that are at ≤ 20% hull.
- For each such ship, at the end of each round:
```
capture_chance = attacker_marines_nearby / (attacker_marines_nearby + defender_crew × 0.5 + defender_marines)
```
- Brotherhood +20% capture chance.
- A captured ship keeps its hull and cargo. It needs a **prize crew** from the attacker (minimum 25% crew, taken from the attacker's marines/crew) and sails with the attacker's fleet. It cannot fight until repaired and fully crewed at a friendly port.
- A captured merchant's cargo becomes **stolen goods** (see [05](05-trade.md)).

## 7.4 Plunder (stealing trade goods)

- A fleet on a **Plunder** mission that beats a merchant fleet, or forces it to strike, takes cargo up to its own free cargo capacity. The rest is lost or dumped.
- A merchant that **surrenders without a fight** (it can be set via a conditional order: "if intercepted by superior force, surrender cargo") gives up 50% of its cargo, and the ship is released. This option preserves ships and lives for traders.

## 7.5 Island defence

| Component | Source | Strength |
|-----------|--------|----------|
| **Coastal guns** | Fort L1/L2/L3 | 10 / 25 / 50 guns. They fire like a ship that has 999 hull and never sinks. Guns are reduced by damage, and recover 20% per Tide. |
| **Docked ships** | Ships docked in the Harbor | Fight alongside the Fort, and cannot withdraw |
| **Militia** | Automatic: 20% of pop | Strength 0.5 each |
| **Soldiers** | Trained at a Barracks: 1 pop + 1 Arms, 2 Tides | Strength 1.0 each. Upkeep 0.5 gold per Tide. |
| **Terrain** | Island terrain | ×1.0 / ×1.15 / ×1.30 |
| **Fort bonus** | Fort present | ×1.2 garrison |
| **Faction bonus** | Kingdom | ×1.25 garrison |

**Marines** (offensive troops) are trained at a Barracks for 1 pop + 1 Arms each and loaded onto ships up to their marine capacity. Strength 1.0 each. Brotherhood marines have strength 1.2.

## 7.6 Raids

A raid is a **Raid** mission against an enemy island, carried out by a fleet carrying marines.

**Phase A – Approach:** the island's Fort and docked ships fight the raiding fleet in **one sea-combat round**. If the raider withdraws, the raid fails.

**Phase B – Landing:** a ground battle between the landed marines (A) and the defence total (D):
```
P(attacker wins) = A² / (A² + D²)
attacker losses = marines × (D / (A + D)) × uniform(0.6, 1.0)
defender losses = garrison × (A / (A + D)) × uniform(0.6, 1.0)
```
Militia losses come out of pop.

**Phase C – Results if the attacker wins:**

| Effect | Amount |
|--------|--------|
| Loot goods | 30% of each stored good, limited by the fleet's free cargo. Goods in a Warehouse are 50% protected. |
| Loot gold | 30% of the island treasury (the Bank is untouchable) |
| Pop loss | 10–20% of pop |
| Buildings | Each building has a 15% chance to lose 1 level (L1 → destroyed) |
| Status | **Ravaged** for 3 Tides: −25% production, −20 happiness |
| Repeated raids | Within 5 Tides of a previous raid, the island is **Stripped**: loot drops to 10% |

**If the defender wins:** the surviving marines re-embark, and the raid fails.

**Home Islands** have no special protection once the owner's Harbor Charter ends (see [11](11-players-onboarding-endgame.md)).

## 7.7 Occupation

An enemy island can be **occupied** when:
1. its pop is **at or below the occupation threshold** for its size (Islet 15 / Small 25 / Medium 40 / Large 60), usually after repeated raids,
2. there is no defending garrison (all soldiers dead and militia beaten in a landing battle this Tide), and
3. its owner is **not** under a Harbor Charter.

Occupying a player's **last** island **eliminates** them. They can then respawn (see [11](11-players-onboarding-endgame.md) 11.4a).

**Process:**
- The attacker issues **Occupy** with ≥ 10 marines landed. The marines become an **occupying garrison**.
- **Occupation progress:** 3 consecutive Tides of control. Each Tide, the occupier must keep the garrison alive and keep a fleet within 2 hexes, **or** progress resets.
- The defender (or their allies) can **relieve** the island by landing troops (resolved as a land battle) or by defeating the occupying fleet. Only soldiers and marines fight the garrison; the cowed militia does not. A failed relief costs the relievers casualties.
- Raiders fill their holds with the most valuable goods per unit first.
- **On completion:** ownership transfers. The pop stays, with **Unrest** for 10 Tides (−30% production). Buildings remain. The island counts toward the new owner's Governance capacity.

## 7.8 Blockades

A fleet on a **Blockade** mission at an enemy island's hex holds a blockade (`rules/blockade.py`; numbers in `combat.yaml` `blockade`). It is the slow way to take an island too big to storm: close the harbour, starve it, and land when it gives in.

**Every Tide of a blockade:**
1. **The island is cut off.** Its Exchange is closed and all production falls 15% (supplies cut off). From the 3rd Tide the **fishing stops**, and farm output falls **10% more every Tide** (to −60%). Food stores drain; once they are gone, people starve and leave. Happiness falls 5 a Tide past the 3rd (up to −40).
2. **The guns duel.** The island's **fort** and the defender's **docked ships** fire on the blockaders, and the blockaders fire back: half at the docked ships, the rest (plus any **Bomb Ketch** mortars) at the fort. A fort has `guns × 25` strength. As it is battered, it fires less, and at 0% it is **silenced**. It repairs 10% a Tide once the blockade ends.
3. **Relief fleets fight.** A defending fleet that sails in meets the blockaders in an ordinary sea battle (7.2). While a battle is fought at the island the blockade is **contested** and makes no progress.
4. **Siege progress** (0–100) climbs **+1** a Tide, **+4** more while the island has no food, **+2** while it is in unrest, and **+1** per 20 bombard aboard. It climbs at **half speed** while the fort is above 50% strength.
5. **Surrender at 100.** The blockader with the most marines aboard (≥ 10) **lands and takes the island** (as an occupation does: unrest for 10 Tides). If nobody can land, the island pays a **tribute** once (30% of its treasury and food) and holds out at the end of its strength until someone brings marines.

**Breaking a blockade.** Blockaders that have lost more hull than their stance allows (Aggressive 70%, Balanced 40%, Evasive 15%) **break off** and sail clear. A blockade also ends when its fleet is sunk, leaves, or peace is made.

**How it ends:** *surrendered* (taken by the blockader), *fell* (taken by someone else first), *broken* (the blockaders were sunk or driven off, or limped away below 60% hull), or *lifted* (they sailed away in good order, or peace).

**The record.** Every blockade keeps a per-Tide log: each ship's hull, the fort, siege progress, the island's food, people and happiness, both sides' strength, and what happened. Parties to it (and their factions) can follow it, and so can anyone whose lookouts watch the island. The client shows it as a **blockade view**: a progress bar to surrender, who is winning and why, charts of progress, strength and the island's food, and a ship-by-Tide **damage grid** you can click to read any Tide. Blockaded islands carry a dashed red ring on the chart.

*Tuning (staged world, seed 42):* a fort of 6 × guns was silenced in a single Tide and a fresh home fell in 12 Tides, too fast for a daily game. At 25 × guns and these progress rates, a starving island holds out about 17–20 Tides, and a well-stocked one holds much longer.

## 7.9 Colonization

Uninhabited islands inside the Storm Wall can be colonized. **Colonization is expensive and dangerous** (from the concept board).

### Requirements
- A **Settler's Barque** carrying:
  - **40 colonists** (taken from pop),
  - a **Founding Kit**: 100 Planks, 20 Tools, 150 Food,
  - a **charter fee** paid from the Bank: `200 gold × (1 + 0.25 × islands_already_owned)`.
- The target island is not within 2 hexes of another player's island, unless that player is an ally and consents.

### Process
1. The Barque arrives and issues **Colonize** (it must survive the arrival Tide).
2. **Founding:** 5 Tides. During Founding:
   - the island has **no defence** (no militia, no Fort),
   - **any hostile fleet with ≥ 5 marines** that lands cancels the colony. Colonists are killed or captured (+5 pop to the attacker's nearest island) and the Kit is plundered,
   - the colony is shown on the map to everyone within 6 hexes, with no detection roll needed. **Settling is loud.**
3. **Completion:** the island becomes an Outpost with pop 40, Governor's Hall L1, a free Harbor L1, and the remaining Founding Kit goods in storage. The Barque is consumed, and its materials are counted as part of the Harbor.

### Risk reduction
Players are expected to bring escorts, colonize near friends, or have the faction protect the colony. The design intends colonization to be a **group activity**.
