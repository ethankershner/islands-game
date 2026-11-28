# 03 · World & the Storm

## 3.1 The map

- **Grid:** flat-top hexagonal grid in axial coordinates (q, r). Each hex is open sea, an island, a reef/shoal, or Storm.
- **Scale:** islands are typically 3–6 hexes apart. A merchantman (speed 3) crosses a typical gap in 1–2 Tides, which is about 1–2 real days. A voyage across a whole region takes about a week.
- **Shape:** the world starts as a roughly circular **Core** around the origin. **Reaches**, which are wedge- or ring-shaped sectors, are added outward as the Storm expands.
- **Starting world:** the Core is generated at world creation, sized for the world's **seats** (see [10](10-npcs-and-threats.md) 10.0). For 40 seats, that is about 5 Reaches' worth: roughly 120 islands and 5 Free Ports. Every seat starts as an **NPC Captain** with a home island, already trading and organized into NPC factions. **About 10 extra open spawn islands** for the first humans are scattered among them. More open up as NPCs decline. **The world is alive on day one, even if only 5 humans play.**
- **Charting:** every player sees the geography (islands, reefs, Free Ports) inside the Storm Wall. Fleets are hidden by fog of war (see [09](09-intelligence.md)).

## 3.2 Islands

Every island has the following attributes:

| Attribute | Values | Effect |
|-----------|--------|--------|
| **Size** | Islet / Small / Medium / Large | Building slots and base housing |
| **Deposits** | 1–3 raw resources, each with a **richness** of 0.6–1.5 | Which gatherers can be built, and their output multiplier |
| **Fertility** | 0.0–1.5 | Farm output multiplier (0 means no farms) |
| **Fishing grounds** | yes/no, richness 0.6–1.3 | Whether a Fishery can be built |
| **Harbor quality** | Poor / Fair / Good | Docking capacity and repair speed |
| **Terrain** | Flat / Hilly / Cliffs | Defense modifier: +0% / +15% / +30% garrison strength |
| **Ownership** | Uninhabited / player / faction / NPC (Free Port, Deep-ruined) | — |

| Size | Building slots | Base housing (from Governor's Hall) | Occupation threshold (pop) | Share of islands |
|------|---------------|-------------------------------------|----------------------------|-----------------|
| Islet | 4 | 20 | 15 | 30% |
| Small | 6 | 30 | 25 | 35% |
| Medium | 9 | 40 | 40 | 25% |
| Large | 12 | 50 | 60 | 10% |

## 3.3 Resource distribution rules (procedural generation)

These rules enforce **Pillar 2: Interdependence**.

1. **The shipbuilding set** is {Timber, Fiber, Resin, Ore}. No island may have more than **2** of these four.
2. **Spice** appears on only about 8% of islands, and never on Islets.
3. **Ore** appears on about 25% of islands, weighted toward Hilly terrain.
4. Every **Reach** must contain all 7 raw resources somewhere within it.
5. Every **Home Island** (spawn island) is **Medium**, and has fertility ≥ 0.8, fishing grounds with richness ≥ 0.8, plus at least one of {Timber, Stone}.
6. Within any 8-hex radius of a spawn point, all of {Timber, Stone, Fiber, Resin, Ore} must exist across the nearby islands, either uninhabited or Free Port–tradeable.

## 3.4 Reach generation

A **Reach** is the unit of procedural generation. One Reach is about **20–30 islands** and supports about **10 captains** (human or NPC) plus room to expand. Reaches are kept small so the world can grow in small steps that suit a small community.

The generation pipeline:
1. **Shape:** take the next wedge-shaped ring segment outside the current Storm boundary.
2. **Island placement:** Poisson-disc sampling, with a minimum gap of 3 hexes between islands and a mean of about 4.5.
3. **Sizes:** drawn from the distribution in 3.2. Large islands are pushed toward the Reach's centre so they become strategic prizes.
4. **Resources:** assigned by the rules in 3.3, using weighted random with constraint repair (regenerate until all constraints pass, at most 50 attempts, then relax rule 6).
5. **Features:** at least 1 **Free Port** per Reach, and at least 1 per 8 captains (including open spawns). Human players get the spawns closest to a Free Port, and NPC Captains take the farthest ones. 0–2 **Deep ruins** (Deepglass sites, see [10](10-npcs-and-threats.md)). 3–8 **reef clusters**, which are impassable to ships with speed ≤ 2 and give +1 evasion to small ships.
6. **Spawn points:** mark about 10 islands near the Reach's outer edge as available Home Islands, within 8 hexes of a Free Port where possible. Spawn islands are set to **Medium** size (9 slots). This was raised from Small after the M1 run showed 6 slots fill up by Tide 3.
7. **Naming:** generate island names from syllable tables in several language styles, so that Reaches have their own character.

Generation is **seeded** from `world_seed + reach_index` and must be reproducible.

## 3.5 The Storm Wall

The Storm is a ring of impassable weather around the playable ocean.

- **Visual:** a churning wall at the map's edge. The hexes inside it shimmer to show it is impassable.
- **Gameplay:** ships cannot enter Storm hexes.
- **The Storm only ever expands.** It never closes in on land that has been revealed. Once an island is part of the world, it stays part of the world. (Decision: expand-only, see [15](15-open-questions.md).)

### Storm Turning (every 7 Tides)

**Joining doesn't wait for the Storm.** While open spawn islands exist, a new human spawns at the next Tide (see [11](11-players-onboarding-endgame.md)). The Storm only matters once the world runs out of room.

At each Storm Turning the server checks whether the world needs more room. Only **humans** count. NPCs never trigger expansion.

```
queued_humans    = human accounts waiting because no spawn island was free
open_spawns      = unclaimed spawn islands in existing Reaches
                   (including recycled islands, see "Recycling land" below)
headroom         = max(3, 0.25 × humans who joined in the last 4 Turnings)   // room for the next wave

needed_spawns    = queued_humans + headroom − open_spawns
```

- **Expand:** if `needed_spawns > 0`, generate and reveal `ceil(needed_spawns / 10)` new Reaches (at most **2** per Turning). The Storm visibly pulls back, and queued humans spawn in the new Reaches.
- **Otherwise:** no new land is revealed.
- **In practice:** with 40 NPC seats and a handful of humans, the Storm may not move for months. It starts moving once humans arrive faster than declining NPCs free up land.
- **Announcement:** an expansion is announced in the Dispatch of every player when it happens, and the new Reach is marked on the map for 1 Storm Turning as "newly charted".

### Charter Waters (newcomer reservation)

A newly revealed Reach is **Charter Waters** for its first **14 Tides** (2 Storm Turnings):
- only players who **spawned in that Reach** can colonize or occupy islands there,
- everyone else can sail through, trade at its Free Port, and sign deals with the newcomers, but cannot claim land,
- the new players' normal Harbor Charter protection still applies (see [11](11-players-onboarding-endgame.md)).

This stops veterans from land-rushing every new Reach the moment it opens, and it gives each wave of new players two weeks to settle their own frontier.

### Recycling land

Because the Storm never shrinks, a world whose population falls could become sparse. That is handled without contraction:
- Islands lost by declining **NPC Captains** (see [10](10-npcs-and-threats.md)) become uninhabited or occupied land in the existing map.
- Islands of players who leave go through the abandonment process (see [11](11-players-onboarding-endgame.md)) and become **abandoned settlements**, which can be occupied or recolonized.
- Abandoned Small islands that meet the spawn rules (3.3, rule 5) are **restored as spawn islands**, so new players fill gaps in the existing map before any new Reach is generated.
- If a long population decline ever makes the map too sparse, the fix is an operations decision (for example, a one-off event that relocates Free Ports or concentrates new spawns), not an automatic system.

### Storm lore hook

The Storm is the reason the world exists the way it does. Ships cannot leave. The Mainland is a myth, reachable only through the neutral Mainland Company's trade. Later content could make the Storm's behaviour a mystery for players to solve.

## 3.6 Environmental hazards

These are deliberately light. They add texture without punishing anyone randomly.

| Hazard | Where | Effect |
|--------|-------|--------|
| **Reefs / shoals** | Clusters in each Reach | Impassable for speed ≤ 2 ships. Small ships hiding among reefs get −30% signature. |
| **Squalls** | Random, ~2% of sea hexes per Tide, telegraphed 1 Tide ahead | Fleets passing through take 0–10% hull damage. Detection there is halved. |
| **Doldrums** | Random patches lasting 3–5 Tides | −1 speed in those hexes. |
| **Storm edge** | Hexes next to the Storm Wall | −1 speed. 5% chance per Tide of a 10% hull hit. Higher Deep spawn rates. |

## 3.7 Free Ports

These are NPC neutral ports, one per Reach.

- **No combat** within 1 hex of a Free Port. Fleets inside this zone cannot be attacked or attack.
- **Services:** an Exchange node (a market), rented storage (2 gold per 100 units per Tide), ship repair (at 150% cost), and Mainland Company trade (see [05](05-trade.md)).
- **Access:** denied to players with **Infamy** above a threshold (see [08](08-factions-and-diplomacy.md)) and to the Brotherhood (pirate) faction. Pirates use Smuggler's Coves instead.
- **Cannot be owned, occupied or destroyed.**
- **Smuggler's Coves:** a hidden Free Port variant, 1 per 2 Reaches. Each starts unknown and is discovered through exploration or intel. It serves pirates and high-Infamy players and buys stolen goods.
