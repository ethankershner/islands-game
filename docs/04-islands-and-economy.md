# 04 · Islands & Economy

## 4.1 Resources

### Raw resources (gathered)

| Resource | Gathered by | Base value (gold) | Main uses |
|----------|-------------|-------------------|-----------|
| **Food** | Farm (fertility), Fishery (fishing grounds) | 2 | Feeds pop and crews. Needed for colonization. |
| **Timber** | Lumber Camp | 3 | Construction, Planks, Smelter fuel |
| **Stone** | Quarry | 3 | Construction, Forts |
| **Ore** | Mine | 5 | Iron |
| **Fiber** | Hemp Field | 4 | Canvas |
| **Resin** | Resin Tapper | 5 | Ship sealing (pitch). Used directly in shipbuilding. |
| **Spice** | Spice Grove | 20 | Luxury. Boosts growth and happiness. High-value export. |

### Refined goods (processed)

| Good | Building | Recipe (per batch) | Base value |
|------|----------|-------------------|------------|
| **Planks** | Sawmill | 20 Timber → 10 Planks | 8 |
| **Canvas** | Weavery | 15 Fiber → 8 Canvas | 10 |
| **Iron** | Smelter | 12 Ore + 6 Timber → 6 Iron | 15 |
| **Tools** | Workshop | 4 Iron + 4 Planks → 4 Tools | 30 |
| **Arms** | Armory | 4 Iron + 2 Planks → 4 Arms | 30 |
| **Cannon** | Foundry | 12 Iron → 2 Cannon | 60 |

1 Cannon item arms a ship with **2 guns**.

### Special

| Item | Source | Use |
|------|--------|-----|
| **Gold** | Commerce (pop), trade, plunder | The currency |
| **Deepglass** | Defeating the Deep, Deep ruins | Wonders, elite upgrades (see [10](10-npcs-and-threats.md)) |

### Production chain overview

```
Timber ─┬──────────────► Construction
        ├─► Sawmill ─► Planks ─┬─► Ships, Buildings
        │                      ├─► Workshop ─► Tools ─► Upgrades, Shipyards, Colonies
Ore ────┴─► Smelter ─► Iron ───┼─► Armory ─► Arms ─► Soldiers, Marines
                               ├─► Foundry ─► Cannon ─► Ships, Forts
Fiber ──► Weavery ─► Canvas ───┴─► Ships
Resin ─────────────────────────────► Ships, Repair
Stone ─────────────────────────────► Buildings, Forts
Food ──────────────────────────────► Pop, Crews, Colonies
Spice ─────────────────────────────► Growth bonus, Export
```

## 4.2 Population

- **Unit:** 1 pop = 1 household (in flavour, about 20 people).
- **Food:** each pop eats **0.5 Food per Tide**. Ship crews eat 0.5 Food per crew member per Tide, taken from their home island first, then from the ship's hold.
- **Housing cap:** Governor's Hall base housing (by island size) plus Housing buildings.
- **Growth per Tide:**

| Condition | Change |
|-----------|--------|
| Food surplus ≥ 10% of consumption and pop < cap | **+3%** (minimum +1) |
| … and Spice consumed (0.05 Spice per pop, taken from storage automatically if available) | **+1% extra**, and +10 happiness |
| Food surplus 0–10% | +0% |
| Food deficit | **−5%** of pop starves, plus unrest |
| Pop > housing cap | −2% (emigration) |

- **Workers:** pop is assigned to buildings automatically by the player's **priority list**, with a default order: Food → Raw → Refined → Military. A building with fewer workers than it needs produces in proportion. Idle pop still produce commerce.
- **Happiness (0–100, default 60):** affected by taxes, Spice, recent raids, occupation and Faction policies.
  - Below 40: production −10%.
  - Below 20: **unrest**, meaning production −25%, a 5% chance per Tide of a riot (one random building loses a level), and pop does not grow.
  - Above 80: production +5%.

## 4.3 Buildings

The **Governor's Hall** exists on every settled island and uses no slot. Its level limits the levels of all other buildings on the island.

### Building list (Level 1)

| Building | Slot | Workers | Cost | Build time (Tides) | Effect (L1) |
|----------|------|---------|------|-------------------|-------------|
| **Governor's Hall** | — | 0 | (starts at L1) | — | Base housing, storage 500 per resource, governs the island |
| **Housing** | ✓ | 0 | 30 Timber, 20 Stone, 50g | 2 | +40 housing |
| **Farm** | ✓ | 10 | 20 Timber, 30g | 1 | 25 Food × fertility |
| **Fishery** | ✓ | 8 | 25 Timber, 10 Fiber, 30g | 1 | 18 Food × fishing richness |
| **Lumber Camp** | ✓ | 8 | 10 Timber, 10 Stone, 30g | 1 | 20 Timber × richness |
| **Quarry** | ✓ | 8 | 20 Timber, 30g | 1 | 15 Stone × richness |
| **Mine** | ✓ | 10 | 30 Timber, 20 Stone, 60g | 2 | 12 Ore × richness |
| **Hemp Field** | ✓ | 8 | 15 Timber, 30g | 1 | 15 Fiber × richness |
| **Resin Tapper** | ✓ | 6 | 15 Timber, 30g | 1 | 10 Resin × richness |
| **Spice Grove** | ✓ | 8 | 30 Timber, 20 Stone, 80g | 3 | 6 Spice × richness |
| **Sawmill** | ✓ | 6 | 40 Timber, 30 Stone, 80g | 2 | 1 batch/Tide |
| **Weavery** | ✓ | 6 | 30 Planks, 10 Stone, 80g | 2 | 1 batch/Tide |
| **Smelter** | ✓ | 8 | 20 Planks, 60 Stone, 120g | 3 | 1 batch/Tide |
| **Workshop** | ✓ | 6 | 30 Planks, 30 Stone, 10 Iron, 150g | 3 | 1 batch/Tide |
| **Armory** | ✓ | 6 | 30 Planks, 40 Stone, 20 Iron, 150g | 3 | 1 batch/Tide |
| **Foundry** | ✓ | 10 | 40 Planks, 80 Stone, 40 Iron, 250g | 4 | 1 batch/Tide |
| **Harbor** | ✓ | 4 | 40 Timber, 30 Stone, 80g | 2 | Docks 4 ships, lets the island trade and load/unload. **Needed for any shipping.** Any peaceful fleet may dock at an island with a Harbor, but visitors can only store goods and trade where there is also a Market (a *trading port*). |
| **Shipyard** | ✓ | 12 | 60 Planks, 40 Stone, 10 Tools, 200g | 4 | Builds ships (one at a time). Repairs. Needs a Harbor. |
| **Warehouse** | ✓ | 2 | 30 Planks, 30 Stone, 60g | 2 | +1,000 storage per resource. Goods in a Warehouse are 50% protected from raid loot. |
| **Market** | ✓ | 4 | 30 Planks, 20 Stone, 100g | 2 | +50% commerce gold on this island. Lets the island host Exchange orders. |
| **Counting House** | ✓ | 2 | 20 Planks, 40 Stone, 150g | 2 | Access to the Tidewater Bank from this island |
| **Barracks** | ✓ | 4 | 30 Planks, 40 Stone, 100g | 2 | Trains Soldiers and Marines (see [07](07-combat-raids-colonization.md)) |
| **Fort** | ✓ | 6 | 20 Planks, 100 Stone, 10 Iron, 4 Cannon, 200g | 4 | 10 guns of coastal battery. +20% garrison strength. |
| **Watchtower** | ✓ | 2 | 20 Planks, 30 Stone, 60g | 2 | Detection observer, quality 8, range 4 (see [09](09-intelligence.md)) |

### Upgrades

| Level | Cost multiplier | Extra cost | Workers | Output | Requires Hall level |
|-------|----------------|------------|---------|--------|---------------------|
| L1 | ×1 | — | ×1 | ×1 | 1 |
| L2 | ×2 | +10 Tools | ×1.5 | ×1.8 | 2 |
| L3 | ×4 | +30 Tools | ×2 | ×2.5 | 3 |

Housing upgrades: L2 gives +80 housing and L3 gives +140. Fort: L2 has 25 guns, L3 has 50. Watchtower: L2 is quality 16 / range 5, L3 is quality 30 / range 6. Shipyard levels unlock ship classes. Harbor: L2 docks 8 ships, L3 docks 16.

### Governor's Hall upgrades

| Level | Cost | Build time | Governance capacity* |
|-------|------|-----------|---------------------|
| L2 | 100 Planks, 150 Stone, 20 Tools, 500g | 6 Tides | +2, and **+1 building slot** |
| L3 | 200 Planks, 300 Stone, 60 Tools, 1500g | 10 Tides | +4, and **+1 more building slot** |

\* See Overextension (4.6).

### Demolition

Demolishing takes 1 Tide and refunds 25% of the materials. It frees the slot.

### Construction rules

- **One construction project at a time per island** (build, upgrade, demolish, or a Hall upgrade). Up to **3** projects can wait in the island's queue.
- **Costs are paid when a project starts**, not when it's queued. If the materials or gold aren't there when its turn comes, the project waits, and the Dispatch says what is missing.
- A queued **new building reserves its slot** straight away.
- Build times count the Tide in which the project starts. A 1-Tide building ordered today is finished at the next Tide and produces from the Tide after.
- A building being **upgraded keeps working** at its old level until the upgrade completes.
- Ships are built separately, in the **Shipyard queue**: one ship at a time per Shipyard, with up to 3 waiting.

## 4.4 Gold

### Sources
- **Commerce:** each pop produces **0.6 gold per Tide** (×1.5 with a Market on that island). This was tuned down from 1 after NPC simulations showed gold piling up, see `data/balance/CHANGELOG.md`.
- **Selling goods** on the Exchange or to the Mainland Company.
- **Freight contract payments.**
- **Plunder.**
- **Faction distributions** (dividends, salaries, Commonwealth equal shares).

### Sinks
- Building and ship construction.
- **Upkeep:** buildings cost **1 gold per Tide per level** (the Governor's Hall is free). Ships: see [06](06-ships-and-fleets.md). Soldiers: 0.5 gold per Tide each.
- Exchange fees, bank fees, Free Port services.
- Faction founding, treaties with tribute, colonization.

### Where gold lives
- **Island treasury:** gold stored on an island. It is usable immediately for that island's builds, but **lootable in raids** (30% per successful raid).
- **Bank account:** see 4.5. Not lootable.
- Island builds draw from the **island treasury first**, then from the player's bank account if the island has a Counting House. Otherwise the shortfall blocks the build.

## 4.5 The Tidewater Bank

The Tidewater Bank is a neutral NPC institution. It cannot be attacked and is present wherever there is a Counting House, plus at every Free Port.

| Feature | Rule |
|---------|------|
| **Deposit** | From the treasury of any of your islands with a **Harbor**, sent by courier (fee **3%**), or with a **Counting House** (fee 1%). Processed at the next Tide. *(The courier was added after playtest run-001: new players ran out of Bank gold after one purchase.)* |
| **Withdraw** | To the treasury of any of your islands with a Harbor (courier, 3%) or a Counting House (1%). Processed at the next Tide. |
| **Transfer** | Player ↔ player or player ↔ faction. Processed at the next Tide. Fee 0.5%. |
| **Safety** | Bank balances cannot be raided, seized or stolen. |
| **Storage fee** | 0.5% per Tide on balances above 5,000 gold. This is an anti-hoarding sink (tuned from 0.2% above 10,000). |
| **Faction treasuries** | Always held at the Bank. |
| **Loans** (post-MVP) | Collateralized by islands. Default means the Bank auctions the island's contents. |

Design intent: the Bank keeps a raid from wiping out a player's savings, so being raided is painful but recoverable. The 1% fees and the need for a Counting House make "bank everything instantly" a real trade-off.

## 4.6 Overextension (anti-sprawl)

Each player has a **Governance capacity** = 3 + bonuses from their Governor's Halls (+2 per L2 Hall, +4 per L3 Hall, on any of their islands, counted per island).

For each island owned beyond capacity, **every** island the player owns suffers −5% production and −5 happiness.

Faction policies and Wonders can raise capacity. This brake keeps any one player from sprawling unchecked and pushes large empires toward **factions**, where members each hold their own islands.

## 4.7 Storage

- The Governor's Hall stores **500 of each resource**. Each Warehouse level adds +1,000 (L1), +2,000 (L2) or +3,500 (L3).
- Production beyond capacity is lost, and the Dispatch shows a warning.
- Ship cargo holds and Free Port rented storage are separate.
