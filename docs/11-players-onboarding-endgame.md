# 11 · Players, Onboarding & Endgame

## 11.1 Joining the world

There is **one world**. Everyone who signs up joins it. There is no world or server selection.

1. **Sign up:** the player picks a captain name and a preferred language. Language is used for chat channels and faction-finder filtering, not for placing them on the map.
2. **Spawn:** the player is placed on an open spawn island at the **next Tide**. The game prefers islands near a Free Port and near a mix of NPC Captains (at least one friendly-leaning Trader or Diplomat within 8 hexes), so there is someone to deal with from day one. Meanwhile the player can do the **tutorial sandbox** (11.3).
3. **Queue (rare):** only if no spawn island is free does the player join the **arrival queue**, and they spawn at the next Storm Turning when new Reaches open (see [03](03-world-and-the-storm.md)). The wait is at most 7 days, and they can read the Chronicle and chat in a "Harbor" lobby channel while waiting.
4. **Joining with friends:** a group of up to 8 players who sign up together spawns in the same Reach, within 6 hexes of each other.
5. **First faction:** if the player doesn't found or join a human faction, NPC factions nearby send recruitment offers in their first week, so even a solo human in a world of NPCs has political options.

## 11.2 Starting package

| Item | Amount |
|------|--------|
| Home Island | **Medium** (9 slots, 4 free at start), fertility ≥ 0.8, fishing grounds ≥ 0.8, +1 of {Timber, Stone} + 1 random deposit |
| Buildings | Governor's Hall L1, Housing L1, Farm L1, **Fishery L1**, Harbor L1, 1 gatherer for a local deposit (5 of 6 slots) |
| Pop | 40 (cap 70) |
| Goods | 200 Timber, 200 Stone, 100 Food, 50 Planks |
| Gold | 500 in island treasury + 500 in Bank |
| Ships | 1 Sloop, 1 Merchantman |
| Nearby | A Free Port within 8 hexes |

**Food check:** the Farm (≥ 20 Food) and the Fishery (≥ 14.4 Food) produce at least 34.4 Food per Tide. Pop eats 20, and the starting ships' 20 crew eat 10, for 30 in total. That leaves a surplus of at least 4.4 (about 15%), enough to grow. (The Fishery was added to fix a starvation bug found in review.)

This is enough to join or start a faction and begin earning money (concept board). Founding a Commonwealth (1,000g, 3 founders) is possible for a group that joins together.

## 11.3 Tutorial and first week

- **Tutorial sandbox** (offline, accelerated): a private 1-island scenario with 1-minute Tides that teaches orders, production, trade, a scripted pirate raid, and reading the Dispatch. It takes about 15 minutes.
- **The Harbormaster's Ledger:** a checklist of 10 first-week goals with small rewards (gold, goods), for example *build a Sawmill, complete a Free Port trade, accept a freight contract, join or found a faction, deliver goods to a faction-mate, upgrade the Hall*.
- **Faction finder:** recruitment listings from factions (filtered to the player's Reach, faction type, language, activity level). Factions can post "Recruiting" with terms (tax rate, perks).

## 11.4 New-player protection: the Harbor Charter

- **14 Tides** of protection from the moment of spawn:
  - the player's islands and ships cannot be raided, attacked or plundered by players. The Deep still exist, but baseline Deep groups avoid protected islands,
  - attacking a protected player is impossible. Ships simply cannot engage them,
  - protection **ends early** if the player attacks anyone, or joins the Brotherhood.
- After protection ends, the **Home Island has no special protection.** It can be raided and occupied like any other island. (Decision: players can be eliminated, see [15](15-open-questions.md).)

## 11.4a Elimination and respawn

Design intent: **losing everything is possible, and it's not the end.** High stakes make wars matter, and respawning keeps eliminated players in the game.

### Elimination
- A player is **eliminated** when they own **no islands**, usually because their last island was occupied.
- **What they keep:**
  - their **Bank balance** (the Bank is never raided),
  - any **ships** still afloat (they keep sailing, but have no home port),
  - their **faction membership**, FP and Infamy,
  - their treaties, Opinions held by NPCs, and Chronicle history.
- **What they lose:** all islands, the buildings and goods on them, and their island pop.
- The elimination is recorded in the Chronicle ("Captain X was driven from the sea by Y").

### Respawn
An eliminated player chooses between:
1. **Respawn:** at the next Tide, they are placed on an open spawn island with a **respawn package** (11.2's starting package, minus the starting ships if they still have ships afloat).
   - **Placement:** at least **10 hexes** from any island of the faction or player that eliminated them. The game prefers a spot near their own faction-mates, if they have any.
   - **Protection:** a fresh **Harbor Charter for 7 Tides** (half the new-player length). It ends early if they attack.
2. **Stay homeless:** keep sailing with their surviving ships and no island. They can still trade, haul, plunder, colonize or occupy their way back. They can choose to respawn at any later Tide.

### Anti-abuse
- **Respawn farming:** if a player is eliminated again within **30 Tides** of their last respawn, the next respawn package has **no goods and no gold**, and no Harbor Charter. This stops friends from repeatedly "eliminating" each other to harvest starting packages.
- Islands that are within their Harbor Charter can't be attacked, so a respawned player can't be eliminated again immediately.

## 11.5 Activity, vacation and inactivity

| State | Trigger | Effect |
|-------|---------|--------|
| **Active** | Issued orders or logged in within 3 Tides | Normal |
| **Idle** | 3–13 Tides without login | Standing orders keep running. Repeat routes continue. No new decisions. |
| **Vacation** | Player-activated. 21 Tides per calendar year max, minimum 3 Tides per activation. Takes effect next Tide. | All islands and docked ships are protected from attack but **frozen**: no production, no growth, no upkeep. Fleets at sea must be docked first. Can't be activated during an active war in which the player fought within the last 3 Tides. |
| **Abandoned** | 14 Tides without login | Islands are run by a caretaker AI (keeps food and production, no building). Faction membership is suspended (no tax, no votes). Ships go home and dock. The islands are raidable as normal. |
| **Reclaimed** | 30 Tides without login | Non-home islands become **abandoned settlements** (NPC) that can be occupied by anyone (the threshold is ignored). The Home Island stays reserved for a further 60 Tides, then becomes an abandoned settlement too. |
| **Returning** | Login after Abandoned/Reclaimed | Everything still owned is returned. If they own no islands, they are eliminated and can **respawn** (11.4a). |

## 11.6 Endgame and long-term goals

The world is **persistent**. There is no wipe. Long-term motivation comes from several layers:

1. **Personal:** grow an island network. Earn ship veterancy, wealth and titles.
2. **Faction:** gain territory, build Wonders, win wars, and rise in the **Dominance** rankings.
3. **Political:** hold office, write charters, broker the treaties that shape the world.
4. **Historical:** appear in the **Chronicle**.

### The Chronicle
An automatically written history of the world, which anyone can read and which is searchable:
- war declarations, peace treaties, treaty breaches,
- major battles (≥ 10 ships or ≥ 1,000 total hull involved),
- island captures, faction foundings and dissolutions, Wonder completions, Deep Tides,
- officials elected, monarchs crowned or deposed.

Players can add **annotations** ("The Treachery of Saltreach"). Annotations are moderated.

### Ages (every 13 weeks / 91 Tides)
At the end of each Age:
- **Age Titles** are awarded: *Sovereign of the Age* (most Dominance), *Merchant Prince* (most trade value), *Admiral of the Age* (most enemy hull sunk), *Founder* (most colonies), *Warden* (most Deep defeated), and *Silver Tongue* (best intel reputation with ≥ 30 checked reports). Titles are permanent cosmetic badges on the profile.
- An **Age snapshot** is saved to the Chronicle: the map, territories, and rankings.
- An **Age Event** is chosen for the next Age, which changes the rules to keep the world fresh. Examples:
  - *Age of Storms:* squalls ×3, but the Storm expands by an extra Reach.
  - *Age of Plenty:* production +15%, Deep threat +50%.
  - *Age of Silence:* detection −20%, intel market fees waived.
  - *The Rising:* the Deep strike every faction above 5% Dominance.
- Each faction's Wonder limit (2 per Age) resets.

**Decided:** the world is permanent and never resets (see [15](15-open-questions.md)).
