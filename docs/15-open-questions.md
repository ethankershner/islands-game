# 15 · Open Questions & Decisions for Review

These are decisions this draft **made on your behalf** to fill gaps in the concept, plus questions that are still open. Each has a recommendation. Go through them together before development starts.

## Decided in review

| # | Topic | Decision | Notes | Where |
|---|-------|----------|-------|-------|
| D1 | **World lifetime** | **Permanent.** The world never resets. History builds up in Ages. | Was A3 | [11](11-players-onboarding-endgame.md) |
| D2 | **The Storm** | **Expand-only.** The Storm reveals new Reaches when new players need room, and never contracts. New Reaches are Charter Waters (reserved for newcomers) for 14 Tides. Departed players' land is recycled through abandonment. | Rejected: full expand/contract, fixed map with new worlds, seasons | [03](03-world-and-the-storm.md) |
| D3 | **Number of worlds** | **One world for everyone.** No servers, shards, or world selection. A single global Tide time (UTC). | The first playtest runs in a throwaway world. | [01](01-overview.md), [02](02-time-and-the-tide.md), [13](13-technical-design.md) |
| D4 | **Project type** | **Free, non-commercial, experimental hobby project.** No monetization. Simple, cheap single-server tech. | Replaces the old monetization decision (A12) | [14](14-scope-roadmap.md), [13](13-technical-design.md) |
| D5 | **Small player counts** | **Playable with 5 humans.** The world starts with every seat filled by an **NPC Captain** playing by human rules. | — | [10](10-npcs-and-threats.md) 10.0 |
| D6 | **NPC cycling** | **Natural decline.** NPCs are never deleted. As humans join, NPC Vigor drops (less expansion and aggression). NPCs don't respawn, their home islands can be occupied, and they can be absorbed by diplomacy or taken over politically. | Rejected: graceful retirement, humans inheriting NPCs, no cycling | [10](10-npcs-and-threats.md) 10.0 |
| D11 | **Home islands are Medium** | Spawn islands are Medium (9 slots). Governor's Hall L2 and L3 each add +1 slot. | Decided autonomously: Small home islands (6 slots) filled up by Tide 3 in the M1 run | [03](03-world-and-the-storm.md), [04](04-islands-and-economy.md) |
| D12 | **Growth from stored food** | Pop also grows when food flow is ≥ 0 and at least 4 Tides of food are stored, not only on a 10% surplus | Decided autonomously: in the M1 run food piled up while growth stopped | [04](04-islands-and-economy.md) 4.2 |
| D13 | **Docking vs trading** | Any peaceful fleet can dock at an island with a Harbor. Visitors can only store goods or trade at a *trading port* (a Free Port, or a Harbor + Market). | Decided autonomously: freight deliveries to homes without Markets were impossible | [04](04-islands-and-economy.md), [05](05-trade.md) |
| D14 | **Commerce 0.6 gold/pop, stronger Bank fee** | Commerce was cut from 1 to 0.6 gold per pop. The Bank storage fee is now 0.5% above 5,000 gold. | Tuned from 200-Tide NPC simulations: gold grew 11x with nothing to spend it on. It still grows ~5x until M3 adds sinks (warships, colonies). | `data/balance/CHANGELOG.md` |
| D15 | **Free Port density and spawn priority** | At least 1 Free Port per 8 captains. Humans spawn closest to a Free Port (3 hexes in tests). NPCs take the far spawns. | Playtest run-001 F0: homes were up to 25 hexes from a Free Port | [03](03-world-and-the-storm.md) |
| D16 | **Courier banking** | Deposit/withdraw from any own island with a Harbor (3% fee). A Counting House cuts it to 1% and still lets construction draw on the Bank. | Playtest run-001 F3: trade ran on Bank gold that new players couldn't top up | [04](04-islands-and-economy.md) 4.5 |
| D17 | **Wars before factions** | M3 has **player-to-player** war and peace: declarations take a full Tide, and peace needs both sides to offer it. M4 turns "player" into "faction", with a player outside any faction counting as a faction of one. | Lets combat be built and tested before diplomacy | [08](08-factions-and-diplomacy.md) 8.4 |
| D18 | **Crews eat from home first** | Crews and colonists draw food from their home island, then from the hold | Decided autonomously: the old order ate the Founding Kit on the way | [06](06-ships-and-fleets.md) 6.2 |
| D19 | **Arms base value 20** | Arms base value cut from 30 to 20, in line with the recipe cost of about 19 | Decided autonomously: marines were unaffordable for NPCs in M3 simulations | `data/balance/CHANGELOG.md` |
| D20 | **Contacts need intent** | Hostile fleets only stop for each other when at least one side wants to fight. After an escape or surrender, the pair ignore each other for a Tide. | Playtest run-002 W4: fleets froze each other in place indefinitely | [07](07-combat-raids-colonization.md) 7.1 |
| D21 | **NPCs make room to defend** | An NPC at war with no Barracks and a full island demolishes a low-value building to build one | Playtest run-002 W3: one Sloop took an NPC's only island because it had no defenders | [10](10-npcs-and-threats.md) |
| D22 | **NPCs defer to qualified humans** | An NPC Monarch steps aside for a human member with at least 50 FP (configurable), not on joining alone | Playtest run-003 D2: joining made you King at once | [10](10-npcs-and-threats.md), `factions.yaml` |
| D23 | **Joining ends personal treaties** | Treaties signed as an independent end when you join a faction, because the faction speaks for you | Playtest run-003 D3 | [08](08-factions-and-diplomacy.md) |
| D24 | **Commonwealth founding window** | A Commonwealth must reach 3 members within 10 Tides, or it dissolves and refunds the founder | Fills a gap in docs/08 8.2 | `factions.yaml` |
| D25 | **Messages are instant** | `tidewatch send` delivers at once (communication never waits for the Tide, docs/02 2.2) | — | [02](02-time-and-the-tide.md) |
| D7 | **NPC intelligence** | **Rules only:** deterministic utility AI with canned message templates. No LLM. | Rejected: LLM voice, LLM decision-making | [10](10-npcs-and-threats.md) 10.0 |
| D8 | **Elimination** | **Players can be eliminated** (they lose their last island, Home Island included) and can then **respawn**. They keep Bank gold, surviving ships, faction and history. Respawn is 10+ hexes from whoever eliminated them, with a 7-Tide Harbor Charter. There are anti-farming limits. | Was A6 (unconquerable Home Island) | [11](11-players-onboarding-endgame.md) 11.4a, [07](07-combat-raids-colonization.md) |
| D9 | **Local agent playtesting** | Before any human playtest, run local games where **Claude agents play as human captains** (with personas, using only what a human would see), keep journals, and feed a report → adjust → re-run loop. It starts at M2 and is the gate before the friends playtest. | — | [14](14-scope-roadmap.md) 14.4, [13](13-technical-design.md) 13.7 |
| D10 | **Tech stack** | **Python backend** (FastAPI, SQLite/SQLAlchemy, uv), **TypeScript frontend** (React, PixiJS). Game rules exist **only in Python**. The client gets order previews from the server and uses types generated from the OpenAPI schema. | Rejected: TypeScript end to end (shared rules in the browser). Python chosen for simulation and analysis tooling. | [13](13-technical-design.md) 13.1 |

## A. Decisions taken in this draft (confirm or change)

| # | Topic | Draft decision | Alternatives | Where |
|---|-------|---------------|--------------|-------|
| A1 | **Time scale** | 1 real day = 1 Tide = 1 game **week** | 1 day = 1 game month (makes building and population faster in game terms, with the same real-time pace) | [02](02-time-and-the-tide.md) |
| A2 | **Turn model** | Simultaneous orders, resolved once a day at a fixed Tide time | A continuous slow real-time world (more immersive, but rewards being online and is harder to make fair) | [02](02-time-and-the-tide.md) |
| A3 | ~~World lifetime~~ | **Decided, see D1** | — | — |
| A4 | **Map** | Hex grid with discrete islands | Free-form continuous map (prettier, harder to reason about for players and engine) | [03](03-world-and-the-storm.md) |
| A5 | **Platform** | Web/PWA first | Native mobile first, or Steam desktop | [01](01-overview.md) |
| A6 | ~~Home Island can't be occupied~~ | **Decided, see D8** | — | — |
| A7 | **Deep included** | Yes, as the anti-snowball and PvE system (added after the first playtests) | Cut it and rely on overextension and politics only | [10](10-npcs-and-threats.md) |
| A8 | **Forged intel** | Fully allowed, indistinguishable, with a soft intel reputation | Allow forging but flag "unverified" more strongly. Or no forging, only withholding. | [09](09-intelligence.md) |
| A9 | **Pirates permanently at war** | Yes, Brotherhood is at war with everyone except truced pirates | Pirates may sign NAPs with "corrupt" factions (privateering / letters of marque) | [08](08-factions-and-diplomacy.md) |
| A10 | **Islands owned by players, not factions** | Players own islands. Factions own the treasury, warehouses and faction ships. | Factions own territory directly | [08](08-factions-and-diplomacy.md) |
| A11 | **Bank protects gold fully** | Yes, with fees and a storage fee on large balances | Bank raids, or Bank failure events | [04](04-islands-and-economy.md) |
| A12 | ~~Monetization~~ | **Decided, see D4** (none) | — | — |
| A14 | **Starting seats** | The world starts with **40 seats** (40 NPC Captains, about 120 islands) | Fewer (20) for a tighter, faster-to-build world, or more (60+) for a bigger sandbox | [10](10-npcs-and-threats.md), [03](03-world-and-the-storm.md) |
| A15 | **NPCs clearly labelled** | Yes, an NPC icon everywhere | Hide who is an NPC (more immersive, but can feel deceptive) | [12](12-ui-ux.md) |
| A16 | **NPCs defer to humans for leadership** | Yes, in every faction type | NPCs compete for leadership normally | [10](10-npcs-and-threats.md) |
| A13 | **Working title** | *Tidewatch* | Ebb & Empire, Letters of Marque, Stormbound, Leeward… | [README](README.md) |

## B. Open questions (need your input)

1. **What is the "fantasy" level?** The draft uses low fantasy (the Storm, the Deep). Do you want pure historical age-of-sail, or more fantasy (magic, sea monsters as player tools)?
2. **How hardcore should losses be?** Is sinking permanent with crew loss (current draft), or should ships be "disabled" and need expensive recovery?
3. **How many faction types at launch?** The draft's MVP has Kingdom + Commonwealth. Is the Company or Brotherhood more important to you for the first playtest?
4. **Should players be able to customize faction governance** (e.g. a Kingdom with an elected monarch), or keep the four fixed rulesets for clarity?
5. **Should factions have a member cap?** Currently none, relying on soft brakes. A hard cap (e.g. 50) makes balance easier.
6. ~~Squall worlds (faster Tides)~~: **out of scope**, because there is one world (D3).
7. **Should combat have any active player input** (e.g. choosing tactics before a known battle), or stay purely order-based?
8. **What does "winning" an Age mean to you?** Is it only titles, or should there be bigger rewards (a statue on the map, renaming a region)?
9. **Is real-world social coordination (Discord) assumed, or should all coordination tools live in the game?** This affects how much faction tooling to build.
10. ~~Target population~~: **answered.** From 5 humans to a few hundred, with NPCs filling the world (D4, D5).
11. **Global Tide time:** with one world, someone always gets their Dispatch at an awkward local hour. Is a single fixed UTC time OK, or should we look at options such as two Tides a day at half the game-time step?

12. ~~Starting food bug~~: **fixed.** A Fishery was added to the starting buildings, and spawn islands now require fishing grounds ≥ 0.8 (see [11](11-players-onboarding-endgame.md) 11.2).

## C. Items deferred on purpose

- Spies and informants, loans, ship customization/upgrades, island specialization perks, seasonal weather, player-run banks, faction tech trees, native mobile apps, user-generated content (custom flags beyond the editor), LLM-voiced NPCs (an option to revisit later).
