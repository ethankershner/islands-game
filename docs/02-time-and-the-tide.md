# 02 · Time & the Tide

The Tide is the central technical and design decision. Every other system is defined in terms of Tides.

## 2.1 Time scale

| Real time | Game time | Name |
|-----------|-----------|------|
| 1 day | 1 week | **Tide** |
| 7 days | 7 weeks | **Storm Turning** (Storm Wall update) |
| 91 days (13 weeks) | ~1.75 years | **Age** |

- The world has one fixed **Tide Time** in UTC, the same for every player. Because there is one world for everyone, players in different time zones get their Dispatch at different local times. This is acceptable because the orders model gives no advantage to being online at any particular moment. Pick the exact time during the friends playtest, based on where players actually are. As a starting point, 08:00 UTC is early morning in Europe and late night in the Americas.
- The game calendar is shown as *"Week 14, Year 3 of the Second Age"*. It is flavour only. There are no seasons in the MVP.

## 2.2 Orders model

The game uses **simultaneous, order-based resolution** (in the style of the board game Diplomacy).

- During the day, players issue and edit **orders** for islands, fleets, the Exchange, and faction actions.
- At Tide Time, **all orders lock** and the server resolves the whole world in one deterministic pass (see 2.4).
- Being online at any particular moment gives no advantage. The last order submitted before lock is the one that counts.

### Order categories

| Category | Examples | When it takes effect |
|----------|----------|------------------|
| **Island orders** | Build/upgrade a building, set worker priorities, train soldiers, load/unload cargo | Next Tide |
| **Fleet orders** | Move along a route, patrol, escort, blockade, raid, occupy, change stance, split/merge | Next Tide (movement continues over several Tides) |
| **Market orders** | Post/cancel buy or sell orders, post/accept freight contracts | Matched at the next Tide |
| **Bank** | Deposit, withdraw, transfer gold | Next Tide |
| **Faction / diplomacy** | Vote, propose a treaty, declare war, set taxes, appoint officers | Varies (see [08](08-factions-and-diplomacy.md)). War declarations take a full Tide to take effect. |
| **Instant (non-simulation)** | Chat, mail, sharing intel reports, signing a treaty draft | Immediately. These never change the physical world state. |

**Rule:** nothing that changes the physical world (positions, goods, pop, buildings, ownership) happens between Tides. Only communication happens instantly.

## 2.3 Standing orders and automation

Pillar 5 ("Respect the player's time") depends on these. All are available from launch.

- **Multi-Tide routes:** a fleet can be given a route with several waypoints and actions at each, for example *"sail to Saltreach → sell 80 Spice → buy 120 Ore → return home → unload"*.
- **Repeat routes:** a trade route can loop indefinitely until cancelled, or until a condition is met.
- **Conditional reactions** (simple IF/THEN rules, up to 3 per fleet):
  - *If a hostile fleet is detected within N hexes → flee to / hold / engage / return to nearest friendly port.*
  - *If hull is below X% → return to nearest shipyard for repair.*
  - *If cargo is full → return home.*
- **Island automation:**
  - Build queue (up to 3 items).
  - Auto-sell surplus above a threshold at a minimum price.
  - Auto-buy food when below a threshold.
  - Auto-train garrison to a target number.
- **Vacation mode:** see [11](11-players-onboarding-endgame.md).

## 2.4 Tide resolution order

Shortly **before** lock, the NPC Captain AI runs and submits each NPC's orders through the normal order system (see [10](10-npcs-and-threats.md) 10.0). From then on, NPC orders are treated exactly like human ones.

The tick engine processes phases in this fixed order. Each phase is deterministic given the world state, the locked orders, and a seeded RNG (see [13](13-technical-design.md)).

| Phase | Name | What happens |
|-------|------|--------------|
| 0 | **Lock & snapshot** | Freeze all orders. Snapshot the world state for audit and replay. |
| 1 | **Diplomacy** | Announce newly submitted war declarations. Activate wars announced at the previous Tide. Apply signed treaties, peace deals and faction membership changes. |
| 2 | **Governance** | Close faction votes, apply results (officers, tax rates, policies). |
| 3 | **Movement** | Move all fleets, player and NPC, along their routes in **sub-steps**: each Tide is split into 12 sub-steps, and fleets advance in proportion to speed. Record any sub-step in which hostile fleets share a hex or cross paths as a **contact**. |
| 4 | **Detection** | Make detection rolls for every observer–target pair in range, using positions at the end of movement plus contacts. Generate intel reports. |
| 5 | **Sea combat** | Resolve battles at every contact where at least one side is hostile and chooses to engage (or cannot avoid it). See [07](07-combat-raids-colonization.md). |
| 6 | **Island actions** | Resolve raids, assaults, occupation progress, blockade effects, and colony founding, in that order. |
| 7 | **Cargo & trade** | Load/unload at ports, deliver freight contracts, clear the Exchange (match orders per port), process the Free Port NPC market. |
| 8 | **Production** | Each island: assign workers → gather raw goods → process refined goods (in recipe order) → store, capped by storage. |
| 9 | **Construction** | Advance building, ship and training queues. Complete finished items. |
| 10 | **Population** | Food consumption, growth or starvation, unrest, migration. |
| 11 | **Economy** | Commerce gold, taxes to factions, upkeep (ships, buildings, garrisons), bank fees, FP decay. |
| 12 | **World NPCs** | The Deep pick targets and post omens. Free Port price updates. NPC Vigor is recalculated. (NPC Captains planned before lock, see above.) |
| 13 | **Storm** | Only on Storm Turning Tides: if more room is needed, expand the Storm Wall and generate new Reaches, then spawn queued players (see [03](03-world-and-the-storm.md)). |
| 14 | **Reports** | Write the Dispatch for each player, battle reports, and Chronicle entries. Send notifications. |

**Order of operations matters for design:**
- Movement happens before combat, so an intercepting fleet must actually reach the target.
- Combat happens before trade, so a merchant sunk on the way never delivers.
- Production happens after raids, so a raid disrupts that Tide's output.
- Upkeep happens after production, so a player can pay upkeep from the Tide's income.

## 2.5 Missed Tides and failure handling

- If the tick fails, the world **pauses**. No Tide is skipped silently. Orders stay open until the Tide resolves, and players are told about the delay.
- If a Tide is delayed by more than 6 hours, the next Tide is pushed back by the same amount so that the gap between Tides stays at least 18 hours.

## 2.6 Alternative paces (later)

The engine runs at any Tide interval. This allows:
- **Test worlds (internal only):** 1 Tide every 5–10 minutes, for QA and balance simulation. These are private copies, not separate worlds for players.
- **Faster player worlds are out of scope.** There is one world for everyone (see [15](15-open-questions.md)).
