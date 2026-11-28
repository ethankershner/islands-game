# Tidewatch: Game Design Document

> **Working title:** *Tidewatch*. This is a placeholder until a name is chosen (see [Open Questions](15-open-questions.md)).
> **Status:** Draft v0.1, for review. All numbers are **starting balance values**. They are meant to be tuned through simulation and playtesting, not treated as final.
> **Source:** Expanded from the original concept board (`islandsgame_concept.excalidraw`).

## One-paragraph pitch

*Tidewatch* is a slow, persistent, browser-based multiplayer strategy game set in a single shared ocean full of islands, one world for every player. Each island has only a few resources, and nobody can build a fleet alone, so players **trade, form factions, and fight** for control of the sea. The world advances once per real day, at **the Tide**. Players use the time between Tides to plan, negotiate, scheme and lie. Players can be busy professionals who have only 15 minutes a day and still take part in a deep, consequential world. **NPC Captains** fill the world so that it's playable with as few as 5 humans, and they fade into the background as more people join. **The Storm**, a wall around the playable area, pulls back to reveal new islands if the human population outgrows the map. *Tidewatch* is a free, non-commercial, experimental hobby project.

## How to read this document

| # | Document | What it covers |
|---|----------|----------------|
| 01 | [Overview](01-overview.md) | Vision, design pillars, audience, platform, core loop, a typical day |
| 02 | [Time & the Tide](02-time-and-the-tide.md) | The daily tick, orders, resolution order, standing orders |
| 03 | [World & the Storm](03-world-and-the-storm.md) | Map, islands, procedural generation, the Storm, hazards, Free Ports |
| 04 | [Islands & Economy](04-islands-and-economy.md) | Resources, buildings, population, production chains, gold, the Bank |
| 05 | [Trade](05-trade.md) | The Exchange, freight contracts, Free Ports, black markets |
| 06 | [Ships & Fleets](06-ships-and-fleets.md) | Ship types, construction, crews, movement, upkeep, repair |
| 07 | [Combat, Raids & Colonization](07-combat-raids-colonization.md) | Sea battles, raids, occupation, blockades, colonizing |
| 08 | [Factions & Diplomacy](08-factions-and-diplomacy.md) | Faction types, governance, Faction Points, treaties, Wonders |
| 09 | [Intelligence](09-intelligence.md) | Fog of war, detection, reports, sharing, selling and forging intel |
| 10 | [NPCs & Threats](10-npcs-and-threats.md) | **NPC Captains** (computer players), the Deep (sea raiders), NPC institutions |
| 11 | [Players, Onboarding & Endgame](11-players-onboarding-endgame.md) | New players, protection, inactivity, Ages, long-term goals |
| 12 | [UI / UX](12-ui-ux.md) | Screens, the Daily Dispatch, notifications, art and audio direction |
| 13 | [Technical Design](13-technical-design.md) | Architecture, tick engine, data model, determinism, scaling, anti-cheat |
| 14 | [Scope, Roadmap & Project Goals](14-scope-roadmap-business.md) | Hobby-project goals, MVP, milestones, health signals, risks |
| 15 | [Open Questions](15-open-questions.md) | Decisions made in this draft that need sign-off |

Developers should read 01–02 first. **The Tide model shapes every other system.**

## Glossary

| Term | Meaning |
|------|---------|
| **Tide** | The once-per-day world update. All orders resolve at the Tide. 1 Tide = 1 in-game week. |
| **Storm Turning** | Every 7 Tides, the Storm Wall expands if new players need room. It never contracts. |
| **Storm Wall** | The impassable storm around the playable ocean. |
| **Reach** | A procedurally generated sector of ocean, revealed when the Storm expands. |
| **Charter Waters** | A newly revealed Reach, reserved for 14 Tides so that only the players who spawned there can claim land in it. |
| **Hex** | One tile of the sea map grid. Movement and detection are measured in hexes. |
| **Pop** | Population, counted in households. Pop works buildings, crews ships and pays commerce. |
| **Home Island** | A player's first island (or their respawn island). It has no special protection after the Harbor Charter ends. |
| **Elimination / Respawn** | Losing your last island eliminates you. You can then respawn with a fresh island elsewhere. |
| **Free Port** | An NPC-run neutral port. Combat is not allowed there. It has a market and storage. |
| **The Exchange** | The world-wide order book for goods. Orders are tied to specific ports. |
| **Freight Contract** | A player-posted job to carry goods from A to B for pay. |
| **The Tidewater Bank** | A neutral NPC bank. Gold held there cannot be raided. |
| **FP** | Faction Points. Earned by contributing to your faction, spent on influence and favors. |
| **Infamy** | A reputation penalty for treaty-breaking and predatory behaviour. |
| **NPC Captain** | A computer-controlled player that follows the same rules as humans. Fills the world when few humans play. |
| **Seat** | One captain's place in the starting world. The world starts with every seat filled by an NPC. |
| **Vigor** | A world-wide value that lowers NPC ambition as more humans join |
| **Opinion** | An NPC's memory of how a player or faction has treated it (−100 to +100) |
| **The Deep** | NPC sea-folk raiders who pressure dominant factions. |
| **Deepglass** | A rare resource dropped by the Deep. Used for Wonders. |
| **Dispatch** | The report each player receives after every Tide. |
| **Age** | A 13-week (91-Tide) chapter of a world's history, with titles and a Chronicle. |
