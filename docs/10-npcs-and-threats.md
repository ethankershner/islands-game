# 10 · NPCs & Threats

## 10.0 NPC Captains

**Goal:** the game must be fun with **as few as 5 human players**. NPC Captains are computer-controlled players who fill the world, so that there is always someone to trade with, ally with, betray and fight. As more humans arrive, NPCs **naturally decline**: they stop growing and are out-competed, raided, occupied or absorbed. They are never deleted. (Decision: see [15](15-open-questions.md).)

### Seats

- The world is created with a fixed number of **seats**, for example **40**. That is how many captains the starting map supports.
- At world creation, **every seat is filled by an NPC Captain**. Each human who joins is placed on an open spawn island as normal. Seats are only used to measure how "full" the world is.
- **NPC Vigor** is a world-wide value that controls how ambitious NPCs are:

```
vigor = clamp(1 − active_humans / seats, 0.15, 1.0)
```

| Humans (of 40 seats) | Vigor | NPC behaviour |
|----------------------|-------|---------------|
| 0–8 | 1.0–0.8 | Fully active: expand, colonize, build fleets, start wars |
| 8–20 | 0.8–0.5 | Still active, but slower to expand. No new colonies below 0.5. |
| 20–34 | 0.5–0.15 | Defensive: hold what they have, trade, defend. No wars of conquest. |
| 34+ | 0.15 (floor) | Passive minor powers: trade partners and targets |

Vigor only changes the NPC AI's **strategy weights** (how much it spends on expansion and military, and how willing it is to go to war). It never gives NPCs extra resources or other cheats.

### No cheating

- NPCs play by **exactly the same rules** as humans. They submit orders through the same order system, those orders are validated in the same way, and they pay the same costs.
- NPCs only use information they could legitimately have: their own intel, their allies' shared vision, and what they're told. **Fog of war applies to them too.**
- The NPC AI is the same code as the **balance-testing bots** in the simulation harness (see [13](13-technical-design.md)), so it is built once and used twice.

### How NPCs decline (natural decline)

| Mechanism | Rule |
|-----------|------|
| **No respawn** | This is the key difference from humans. An eliminated human can respawn (see [11](11-players-onboarding-endgame.md) 11.4a), but an NPC that loses all its islands **leaves the world for good**. Its seat is not refilled. |
| **No Harbor Charter** | NPCs never get new-player protection |
| **Lower Vigor** | As humans join, NPCs build fewer warships, stop colonizing, and avoid starting wars. Rival humans gradually overtake them. |
| **Absorption by diplomacy** | A weakened or low-Vigor NPC may accept a human faction's **annexation offer**: it cedes islands for gold, or **joins the human faction as a member** (it pays tax and contributes goods, and votes with the leadership). |
| **Faction takeover** | Humans can join NPC-led factions. Whenever a faction's rules pick a leader (Kingdom succession, Company board election, Commonwealth officer vote, Brotherhood captain vote), **NPCs always defer to a human candidate who qualifies.** So humans can take over NPC factions politically. |

**Result:** with 5 humans, the world is mostly NPCs and feels busy. With 40+ humans, NPCs survive only as small, passive minor powers, or as members inside human factions.

### What NPCs do in war (M3)

- **Everyone:** at war, NPCs build a Barracks and a Fort and train soldiers. Their merchants
  switch to Evasive and surrender cargo rather than fight. They seek peace after a while
  (sooner when losing, or when peaceful by nature), and accept peace offers.
- **Warlords:** build a Shipyard (later level 2, and level 3 at Hall L3), warships and
  marines, and merge their warships into a war fleet. They lay down the biggest ship the yard
  and purse allow: a ship of the line for a rich, aggressive captain with a great yard,
  frigates once they can afford two, brigantines otherwise, and one bomb ketch for a fleet at
  war. When strong enough (Vigor ≥ 0.5), they declare war on a weaker captain within 14
  hexes, raid them, and occupy islands whose population falls low enough.
  An island too big to storm, with a fort or against three ships or more, is **blockaded**
  instead, as is any target when the fleet has no marines. The fleet holds the blockade
  until it falls below half hull, the island changes hands, or peace comes. A siege that
  reaches 100% with no marines aboard takes its tribute and goes home for marines.
- **Corsairs:** pick a rich captain within 14 hexes (Vigor ≥ 0.3), hunt their shipping
  near their Free Port, and raid their islands when carrying marines. Until the Brotherhood
  faction exists (M4), they wage ordinary wars.
- **Expansion (`npc/colonize.py`):** while Vigor is 0.5 or more and no enemy island lies within
  12 hexes of home (a distant war doesn't stop it), an NPC whose
  home is Hall L2 or nearly full plans a colony: it builds a Shipyard (a full island at
  its top Hall level demolishes a peacetime leftover to make room), picks the best open
  island within 10 hexes (size, deposits, land and fishing, minus distance and rival
  flags), builds a Settler's Barque, embarks 40 colonists, loads the Founding Kit (buying
  what it lacks), and sails. One colony at a time; Builders want up to 5 islands,
  Warlords 2 and Corsairs 1 (they take islands by force instead), +1 if greedy. Colonies then build for themselves from their own stores.
- **When wars start (`npc.yaml` `war`).** Players shouldn't wait more than a month for a war,
  so NPC wars start in the first month (Tide 15 at the earliest; across five 30-NPC seeds the
  first war came between Tides 18 and 23):
  - Warlords and Corsairs start with a brigantine, a merchantman and 20 marines.
  - They declare on a target when their side's war fleet beats the target's estimate × 0.9.
  - At aggression 0.6 or more they break a non-aggression pact to do it, and take the infamy.
  - A warlike vassal of a Kingdom urges the Monarch, who decides (the council of war).
  - After a peace, no NPC redeclares on the same side for 30 Tides (a truce).
  - Commonwealth votes on war (see NPC politics below).
- **Warships (`npc.yaml` `war.start_buildings`).** Warlords and Corsairs start with a
  Shipyard; otherwise they waited for Hall L2 to build one. At war:
  - a warship's goods are bid for before any other want;
  - a warlord doesn't use its slipway for a Settler's Barque;
  - a warlike island without a Shipyard builds one at Hall L1, demolishing a low-value
    building to make room once it has its Barracks.
- **Hunger comes first.** An island eating more than it grows, with less than
  `food_reserve_tides` of food left, buys `food_import_tides` of the shortfall. Food, and the
  timber for a new farm or fishery, are bid for first, at the Company's price, at the nearest
  Free Port. A raid can burn the farm and fishery in one go.
- **Known limitations:**
  - NPCs still rarely take an island.
  - Warships are sloops: a level-2 Shipyard needs Hall L2, which few warlords reach.
  - A home far from a Free Port that loses its farms may not recover: the food is eaten by
    the crew on the voyage home.

### NPC politics (M4)

- **NPC factions at world creation:** about 1 per 8 NPCs, grouped by neighbourhood. Kingdoms alternate with Commonwealths (a Commonwealth needs 3 or more members). About 25% of NPCs stay independent.
- **Monarchs** set taxes (15–25%), invite nearby independents (humans first), and declare wars and make peace for the Kingdom.
- **Commonwealth NPCs** propose taxes, peace, wars and accepting treaties, and vote by personality.
  On a war: Warlords, Corsairs and anyone with aggression above 0.6 vote yes. A member who likes
  the target votes no, as does a true dove (aggression below 0.3). The rest vote yes for a sure
  win (the Commonwealth's war fleet 1.5× the target's estimate) and otherwise **abstain**, leaving
  it to the hawks. Before abstaining existed, every war proposal failed 6 votes to 9 (seed 5).
  Every NPC ballot and proposal carries a remark in character ("War is our trade.", "Not my
  quarrel.", "Peace is good for trade."), and a vassal's call to war and the Monarch's answer
  go on the political record (docs/08).
- **Opinion** falls when someone declares war on the NPC or breaks a treaty with it. It rises while treaties hold, and drifts back toward 0.
- **Diplomats** (1 in 11 NPCs) often offer non-aggression pacts and alliances to neighbours they like. Others occasionally do.
- **Treaty offers** are answered by Opinion and archetype.
- **Canned messages:** NPCs send them for invites, treaty offers and answers, peace offers, and being declared upon.

### NPC personalities

Each NPC Captain gets one **archetype**, plus random trait values (aggression, greed, loyalty, honesty, each from 0 to 1). Together these are its strategy weights.

| Archetype | Plays like |
|-----------|-----------|
| **Trader** | Runs trade routes, posts and takes freight contracts, keeps a small escort |
| **Builder** | Grows islands, upgrades buildings, colonizes when Vigor allows |
| **Warlord** | Builds fleets, raids rivals, enforces its faction's wars |
| **Diplomat** | Seeks treaties and alliances, sells protection, brokers peace |
| **Schemer** | Trades intel, **sometimes forges reports** (if honesty is low), breaks treaties when it's profitable |
| **Corsair** | Plunders shipping. Founds or joins Brotherhoods. |

At world creation the NPCs are grouped into **4–6 NPC factions**, at least one of each faction type, plus a few NPC independents.

### NPC decision loop (rules-based)

NPCs use **rules only**: deterministic utility scoring, no machine learning and no LLM. Each Tide, before orders lock, every NPC runs:

1. **Assess:** its food, goods and gold balance, threats (intel within 6 hexes), opportunities (prices, weak neighbours, open freight contracts), and treaty obligations.
2. **Score candidate actions** with `utility = base_value × archetype_weight × trait_modifiers × vigor_modifier`. Candidates: build X, upgrade Y, trade route Z, raid W, colonize V, propose treaty U, accept or reject an offer, share or sell or forge intel.
3. **Choose** the best-scoring actions that fit its budget (gold, ships, workers), plus all **mandatory** actions: feed pop, repair damaged ships, defend islands under threat.
4. **Submit** them as normal orders.

NPC decisions use the world's seeded RNG, so they are **reproducible** in a replay.

### Talking to NPCs

- **Messages:** NPCs send and answer messages using **canned templates** chosen by context and personality. For example: *"Your fleet sails close to our waters, Captain. We suggest it doesn't stay."*
- **Treaties:** humans propose treaties with the normal treaty editor. The NPC accepts or rejects using a score based on:
  - relative strength,
  - its trade volume with the proposer,
  - the proposer's Infamy,
  - its **Opinion** of the proposer.
- **Opinion (−100 to +100):** each NPC keeps an Opinion of every human and faction it deals with.
  - It goes **up** when they honour trades and treaties, help against the Deep, or give gifts.
  - It goes **down** when they attack it or its allies, break treaties, or send intel that later proves false.
  - It drifts back toward 0 by 2% per Tide.
- **Labelling:** NPC Captains are **clearly marked as NPCs** in the UI (an icon on their name and banner). This is an experimental project, and players should know who they're dealing with.

## 10.1 The Deep

*Concept board: "Seafaring sea monster people that raid islands?! Can potentially increase in size/severity as faction size increases, as a check on larger factions."* This draft **includes** the Deep as a core system. See [15](15-open-questions.md) for the option to cut it.

### Fiction
The Deep are an ancient sea-folk who live below the Storm. They rise in **Deep Tides** to raid the surface, drawn by power and by broken oaths. They are not mindless. They sail coral-and-bone ships and can be beaten, but never negotiated with.

### Units

| Unit | Speed | Hull | Guns ("spines") | Marines | Signature | Notes |
|------|-------|------|-----------------|---------|-----------|-------|
| **Reaver** | 5 | 60 | 8 | 20 | 1 | Fast skirmisher |
| **Leviathan Barge** | 3 | 250 | 30 | 80 | 5 | Raid carrier |
| **Abyssal Behemoth** | 2 | 600 | 60 | 0 | 8 | Rare. Siege monster: Fort guns deal 50% damage to it. |

Deep units fight with the same combat rules ([07](07-combat-raids-colonization.md)). They never board or occupy. They **raid and withdraw**.

### Pressure model

Each faction (and each independent player, treated as a faction of one) has a **Dominance** score:

```
dominance = 0.5 × (faction_islands / world_settled_islands)
          + 0.5 × (faction_fleet_power / world_fleet_power)
fleet_power = Σ (guns + hull/5) over all ships
```

**Deep Threat** builds up each Tide:
```
T       = max(0.10, 1.5 / number_of_factions)  // 1.5× a "fair share" of the world, minimum 10%
threat += max(0, dominance − T) × 100         // pressure on factions well above their fair share
threat += max(0, infamy − 150) × 0.2          // drawn by broken oaths
threat += 0.5                                  // baseline for everyone
threat −= 3 (minimum 0)                        // natural decay
```

When **threat ≥ 100**, a **Deep Tide** is scheduled against that faction, and threat resets to 0.

**Why the threshold scales:** in a small world with, say, 6 factions (mostly NPC), each faction's fair share is about 17%, so a fixed 10% threshold would send the Deep after almost everyone. With the scaling threshold, only a faction holding more than ~25% of the world draws pressure. NPC factions count like any other.

### Deep Tide
1. **Omen (2 Tides of warning):** the target faction receives an omen: "The sea darkens near <island/area>." The target islands are chosen from the faction's outer or richest islands. The Omen is public to everyone within detection range, which is an opportunity for allies and rivals alike.
2. **Rising:** a Deep fleet spawns at the nearest Storm edge or Deep ruin. Its strength is **20% of the target faction's fleet power** (minimum: 2 Reavers + 1 Barge), with Behemoths appearing at 40%+ dominance.
3. **Raid:** it sails to the target (it is detectable like any fleet) and raids with the standard rules. It loots nothing (it destroys instead): building damage chance 25% instead of 15%, pop loss 15–25%.
4. **Return:** it sails back to the Storm and despawns.

### Rewards
- Each destroyed Deep unit drops **Deepglass**: Reaver 2, Barge 8, Behemoth 30. Anyone who takes part in the battle can collect it, so allies, rivals and mercenaries are all welcome.
- **Deep ruins** (0–2 per Reach) are islands that can't be settled. A fleet can **dredge** a ruin for 3 Tides to get 5–15 Deepglass, but each Tide of dredging adds +10 Deep threat to the dredger's faction.

### Baseline Deep activity
Every Storm Turning, 1–3 small Deep groups (1–2 Reavers) roam the storm edge of each Reach. They hit anyone, which keeps frontier play spicy and gives new players a PvE combat outlet.

### Design intent
- A **soft cap** on runaway factions: the bigger you are, the more you have to defend, and the more your rivals can profit from your trouble.
- A **cooperative** PvE target that gives rival factions reasons to fight side by side.
- The main source of Deepglass, which feeds Wonders, the endgame goal.

## 10.2 NPC institutions

| NPC | Role | Interactable? |
|-----|------|---------------|
| **Mainland Company** | Price floor and ceiling trader at Free Ports (see [05](05-trade.md)) | Trade only |
| **Tidewater Bank** | Gold custody, transfers (see [04](04-islands-and-economy.md)) | Banking only |
| **Free Ports** | Neutral hubs (see [03](03-world-and-the-storm.md)) | Trade, repair, storage |
| **Smuggler's Coves** | Black market (see [05](05-trade.md)) | Trade only, must be discovered |
| **Abandoned settlements** | Islands of departed players, run on a minimal AI (see [11](11-players-onboarding-endgame.md)) | Can be raided, occupied or (if empty) recolonized |

None of the NPC institutions can be attacked. They are the fixed points of the world.

## 10.3 Environmental hazards

See [03](03-world-and-the-storm.md) section 3.6: squalls, reefs, doldrums, storm edges.
