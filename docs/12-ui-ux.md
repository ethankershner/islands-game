# 12 · UI / UX

## 12.1 UX principles

1. **The Dispatch is the front door.** The first thing a player sees after each Tide is a readable summary of what happened, not the map.
2. **Show the consequences of orders before the Tide.** Every order screen previews its projected outcome: arrival Tide, cargo value, upkeep impact, estimated battle odds based on known intel. Previews are computed by the server (see [13](13-technical-design.md) 13.1).
3. **Mobile-complete.** Every action can be done on a phone. Complex screens such as the treaty editor and route planner may be better on desktop, but they still work on mobile.
4. **Never hide time.** A Tide countdown is always visible. Every order shows when it resolves.
5. **Trust signals are visible.** Report provenance, intel reputation, treaty history and Infamy are shown wherever relevant.

## 12.2 Screen map

```
┌── Dispatch (home) ─────────────────────────────────────────┐
│  Tide summary · alerts · battle reports · market fills     │
│  faction news · Omens · Ledger goals                       │
└────────────────────────────────────────────────────────────┘
      │
      ├── Sea Chart (map)
      │     hex map · islands · own/allied fleets · intel markers (aged)
      │     route planner · Storm Wall + newly charted / Charter Waters overlay
      │     layers: ownership, resources, trade prices, threats
      │
      ├── Islands
      │     list → Island view: slots, buildings, workers, storage,
      │     treasury, garrison, build queue, automation rules
      │
      ├── Fleets
      │     list → Fleet view: ships, condition, cargo, stance,
      │     mission, route, conditional orders
      │
      ├── Exchange
      │     goods by port · order book · my orders · freight board ·
      │     intel market · price history charts
      │
      ├── Bank
      │     balance · transfers · fees · transaction history
      │
      ├── Faction Hall
      │     members · offices · treasury · warehouse · votes/proposals ·
      │     Favor Shop · Wonders · charter · faction chat · intel board
      │
      ├── Diplomacy
      │     relations table · treaties · treaty editor · war declarations ·
      │     protection contracts
      │
      ├── Intel Ledger
      │     own/received/forged reports · share/sell/forge · reputations
      │
      ├── Chronicle
      │     world history timeline · Age snapshots · titles
      │
      └── Messages
            direct mail · channels (world, Reach, faction, alliance, trade)
```

## 12.3 The Dispatch

Generated in Tide phase 14. It is ordered by importance:

1. **Critical:** your island raided, ship lost, war declared on you, Omen against you, starvation, vacation or protection expiring.
2. **Results:** battles (with a link to the full report), arrivals, deliveries, construction completed, market fills.
3. **Intel:** new sightings near your assets (shown as a mini-map).
4. **Faction:** votes opened or closed, new officers, treasury movements, faction-wide alerts.
5. **Economy:** income and expenses this Tide, a production summary, storage warnings.
6. **World:** Chronicle headlines, Storm Turning news.

Each item has a **one-tap action** where relevant ("Repair at nearest shipyard", "Re-run this trade route", "Respond to vote").

## 12.4 Notifications

- **Push / email digest:** one notification per Tide by default ("Your Dispatch is ready: 2 critical items").
- **Optional immediate pushes**, for instant events only: direct messages, faction calls to arms, treaty proposals.
- **Pre-Tide reminder** (optional): "Tide in 2 hours. 1 fleet has no orders."
- The player can mute anything.

## 12.5 Map interaction

- Pan/zoom on desktop and touch. The default zoom shows about 30 × 20 hexes.
- **Route planning:** tap a fleet → tap a destination, and the A* path is drawn with Tide markers (where the fleet will be at each Tide). Drag the path to add waypoints.
- **Intel markers:** a coloured icon by faction. Opacity fades with age. Fidelity is shown by icon detail. A provenance badge (eye = own, handshake = allied, envelope = received).
- **Threat overlay:** detection range circles for your own observers. An estimated danger heatmap built from recent intel.

## 12.6 Art direction

- **Theme:** a living nautical chart. The map is an inked, hand-drawn sea chart on parchment, with watercolour washes for ownership. Ships are small engraved icons. The Storm Wall is an animated swirl of ink.
- **Ships by class (built).** Every ship class has its own pixel sprite, sized by the ship: a
  9-pixel sloop, 15-pixel merchantmen, barques, brigantines and bomb ketches (the ketch has its
  mortar forward), a 13-pixel corsair with red lateen sails, a three-masted 19-pixel frigate, a
  21-pixel galleon with a stern castle and gold rail, and a 23-pixel ship of the line with two gun
  decks. On the chart and at the island's jetty a fleet is drawn as its **biggest ship**, with
  ×N for the rest. A Sighting also shows the biggest ship the lookout made out (`flagship` in the
  report); a Glimpse stays a cloud.
- **Ship details (built).** Click any ship (in a fleet card, a sighting, the shipwright, or the
  observer's Fleets tab, which opens when you tap a ship on the chart) for its portrait, what
  it's for (warship, trader, settler ship, siege ship or scout), its role, its numbers (guns,
  hull, speed, cargo, crew, marines, mortars, colonists, upkeep, shipyard level) and, where
  known, its condition and crew.
- **Politics view (built).** Each faction's card says how it decides, and lists its members,
  with NPC kind and temper (dovish to fierce) for the observer and each NPC's latest thinking.
  Below: the motions still on the table, then the record, filtered by votes, decrees, calls to war,
  members and (off by default) treasury grants. A vote shows its tally against the share needed
  and, unfolded, every member's ballot and remark.
- **Island view:** an illustrated vignette that changes with the buildings on the island (a 2.5D painted style with modular building sprites).
- **UI:** brass, leather and paper motifs, kept restrained. Readability comes first. Dark mode is supported (a "night chart").
- **The Deep:** a bioluminescent teal-and-black palette that contrasts with the warm parchment world.

## 12.7 Audio

- Ambient sea, gulls and rigging on map views. A tavern ambience in the Faction Hall.
- A short "tide bell" stinger when the Dispatch opens.
- Distinct audio cues per Dispatch category.
- Optional music: sparse folk-maritime instrumentation.

## 12.8 Accessibility and localization

- Colour-blind-safe faction palettes, plus pattern/hatching options on the map.
- Full keyboard navigation on desktop. Screen-reader labels on all controls and on the Dispatch.
- Text scaling to 200%.
- English only to start. Keep all strings in one place so that translations are possible later if the community wants them.

## 12.9 NPC Captains in the UI

- NPC Captains show a small **NPC icon** on their name, banner, fleets and messages everywhere.
- NPC messages use the same mail system as humans, written from templates in the NPC's voice.
- An NPC's **Opinion** of you is shown on its profile as a word (Hostile / Wary / Neutral / Friendly / Loyal), so players can see how they're regarded.
