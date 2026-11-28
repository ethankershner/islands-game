# 01 · Overview

## 1.1 Vision

An ocean world that **feels real because it moves slowly**. Every voyage takes days, every war is declared in advance, and every lost ship took real time to build. The game is about **people organizing**: forming governments, keeping promises, breaking them, and sharing or hiding what they know. The island-and-ship simulation gives those politics something to be about.

## 1.2 Design pillars

Every feature should serve at least one pillar. A feature that serves none should be cut.

1. **Slow and consequential.** The world advances once a day. Decisions are few but weighty. Losses hurt, and they hurt for a while.
2. **Interdependence by design.** No island and no player is self-sufficient. Shipbuilding needs goods from several islands, so cooperation is necessary, not optional.
3. **Politics is the endgame.** Faction governance, diplomacy and reputation produce the long-term stories. The game supplies structures, such as votes, treaties and taxes, and players fill them with intent.
4. **Information is a weapon.** You never see everything. What you know, who told you, and whether they lied all matter as much as fleet size.
5. **Respect the player's time.** About 15 minutes a day is enough to play well. Nothing important requires being online at a particular moment. Standing orders and automation carry you through busy days.

## 1.3 Target audience

- **Primary:** adults aged 25–50 who used to play deep strategy games (grand strategy, 4X, EVE Online, Diplomacy, browser strategy games like Neptune's Pride) and no longer have time for long sessions.
- **Secondary:** social and community players who enjoy roleplay, politics and organizing (Discord-heavy groups).
- **Realistically, at first:** a small group of friends and curious strangers. This is a free, non-commercial, experimental hobby project (see [14](14-scope-roadmap-business.md)), so it must be fun with **5 humans**. NPC Captains fill the rest of the world.
- **Not for:** players who want twitch action, constant moment-to-moment engagement, or a solo campaign.

## 1.4 Platform and session shape

- **Platform:** web (desktop and mobile browsers), installable as a PWA with push notifications.
- **Typical session:** 10–20 minutes once a day, after the Tide. Optional short check-ins for diplomacy and chat.
- **One world:** there is a single, permanent, shared world for every player. There are no separate servers or shards.
- **Population:** from **5 humans to a few hundred**. The world starts full of **NPC Captains**, who play by the same rules as humans. As more humans join, the NPCs naturally decline (see [10](10-npcs-and-threats.md)). If humans outgrow the starting map, the Storm opens new land (see [03](03-world-and-the-storm.md)).

## 1.5 Core loop

```
     ┌──────────────────────────────────────────────────────────┐
     │                                                          │
     ▼                                                          │
 GROW your islands ──► PRODUCE raw & refined goods              │
     │                        │                                 │
     │              (you are missing some)                      │
     │                        ▼                                 │
     │            TRADE (ship goods, exposed at sea)            │
     │            or JOIN a faction to pool resources           │
     │                        │                                 │
     │                        ▼                                 │
     │            BUILD ships, forts, colonies, Wonders         │
     │                        │                                 │
     │                        ▼                                 │
     │            PROJECT POWER: escort, blockade, raid,        │
     │            colonize, occupy, gather intel                │
     │                        │                                 │
     │                        ▼                                 │
     └──────────── consequences (losses, gains, treaties,  ─────┘
                   reputation, new rivals, Deep attention)
```

**Each Tide:** read the Dispatch → react (adjust orders, negotiate) → set orders → wait.
**Each week (Storm Turning):** the map changes, new players arrive, the frontier moves.
**Each Age (13 weeks):** history is recorded, titles are awarded, and a world event shifts the balance.

## 1.6 A typical day (player story)

> 07:40. Mara opens her Dispatch over coffee. Her merchantman reached the Free Port of Saltreach, sold 80 Spice and loaded 120 Ore for her faction's foundry. A friendly scout reported a "large fleet, 5–8 ships, heading northeast" two hexes from her colony. The report came from a Company captain who has lied before.
>
> 07:46. She sends her sloop to verify. She switches the merchantman's return route to stay out of open water, and puts the colony's garrison on alert.
>
> 07:50. In the faction hall, her Commonwealth is voting on whether to accept a Kingdom's offer of an alliance against the Brotherhood. She votes yes and adds a note.
>
> 07:55. Done. At 04:00 tomorrow the Tide resolves, and she finds out whether the fleet was real.

## 1.7 What makes it different

1. **Daily-tick online strategy** with simultaneous resolution. Nobody gains an edge by being online at 3 a.m.
2. **A living world from day one.** NPC Captains trade, ally, scheme and fight under the same rules as humans, so the game is playable with a handful of people. As humans arrive, the NPCs fade into the background.
3. **One world that grows with its players.** Everyone shares the same ocean, and the Storm reveals fresh frontier land if the human population outgrows the map.
4. **Governments with real mechanics.** Monarchy, corporation, commonwealth and pirate brotherhood each have different rules for voting, taxes, succession and bonuses.
5. **Forgeable intelligence.** Lying is a supported, first-class mechanic.
6. **Logistics you can see.** Every trade is a real ship on a real route that can be intercepted.

## 1.8 Tone and setting

An **age-of-sail fantasy archipelago**, roughly 1650–1750 in technology: cannons, sail, no steam. It has a light layer of myth, mainly the Storm and the Deep. The tone is grounded and political, with some wonder at the edges. Avoid parody pirates. Pirates here are a political choice, not a costume.
