# 09 · Intelligence

*Concept board: "Probabilistic detection of enemy vessels/fleets, scales in proportion to fleet size. Certain kinds of vessels are better at reconnaissance. Players can choose to share this intrigue, sell it, or lie."*

## Implementation status (M5, backend)

**Built:**
- **Detection (Tide phase 4):** fleets, Watchtowers and settled islands detect, using the 9.2 formula, the three fidelities, extra-Sloop bonus, Run Silent, and the 2-hex limit for ships in harbour. Tuning lives in `data/balance/intel.yaml`.
- **Intel Ledgers:** own, allied (shared vision, computed), received and forged reports. Reports fade after 5 Tides. Server-only fields (true fleet ids on low-fidelity reports, the `forged` flag) are never sent to clients.
- **Fogged views:** a player's view shows other fleets only as `sightings`. Patrols and plunder missions chase only fleets their side has detected. NPC Captains judge other sides' strength from their own intel (`npc.estimates`): fleets seen, plus public island defences, plus a cautious guess for captains they haven't seen. They no longer read Bank balances.
- **Sharing and forging:** `tidewatch share` and `tidewatch forge` are instant, like messages.
- **Reputation (9.4):** checked against what the receiver saw at the same Tide, within 2 hexes and matching party. If the receiver watched the spot closely and saw nothing, the report counts as inconsistent.
- **Schemer NPCs:** they build Watchtowers and pass real sightings to friendly, non-allied captains. Dishonest ones (honesty below 0.35) bluff in wartime with a forged war fleet in their own colours a few hexes off the enemy's home.
- **Dispatch:** a new Intel section.

**Not built yet:**
- selling intel (needs an escrowed offer and accept flow),
- the reef, squall and Hideout signature modifiers,
- 9.5 sources,
- in the web client (`frontend/`), the map, sightings and Intel Ledger are done, but share and forge are CLI-only so far.

## 9.1 Fog of war

What each player can see:

| Always visible | Visible when detected | Never visible (unless captured/spied) |
|----------------|----------------------|----------------------------------------|
| Geography within the Storm Wall | Other players' fleets at sea | Exact cargo (except on Full reports) |
| Island ownership and faction | Ships docked at others' harbors (by Watchtower, range ≤ 2) | Bank balances |
| Your own and allied (shared vision) assets | Garrison estimates (Full report only) | Pending orders |
| Public diplomacy state, Chronicle | Construction in progress on islands (Full) | Faction internal votes/chat |

## 9.2 Detection

Each Tide (phase 4), for every **observer** and every **non-friendly fleet** within the observer's range:

```
P(detect) = clamp( (S × Q) / (S × Q + d²), 0.05, 0.98 )
S = fleet signature = Σ ship signatures × modifiers
Q = observer quality
d = hex distance (minimum 1). Same hex → automatically Full.
```

**Signature modifiers:**
- Run Silent ×0.6.
- Inside reefs ×0.7 (small ships only).
- Squall hex ×0.5.
- Brotherhood Hideout islands ×0.5 (affects docked ships).

**Observers:**

| Observer | Range | Quality |
|----------|-------|---------|
| Sloop | 4 | 10 |
| Corsair | 4 | 8 |
| Brigantine, Frigate | 3 | 6 |
| Merchantman, Galleon, Ship of the Line, Barque | 2 | 4 |
| Watchtower L1 / L2 / L3 | 4 / 5 / 6 | 8 / 16 / 30 |
| Great Lighthouse (capital) | 10 | 30 |
| Island without a Watchtower | 1 | 4 |

A fleet observes with its **best** ship, plus +10% quality for each additional sloop (up to +30%).

**Examples:**
- 5 Frigates (S=15) at distance 3 from a Watchtower L1 (Q=8): 120 / 129 = **93%**.
- 1 Sloop running silent (S=0.6) at distance 3 from a Frigate (Q=6): 3.6 / 12.6 = **29%**.

### Fidelity
Each successful detection roll `u < P` also sets how detailed the report is:

| Roll | Fidelity | Contents |
|------|----------|----------|
| u < 0.33·P | **Full** | Owner, faction, exact ships (class, hull %), heading, mission type, cargo summary |
| u < 0.66·P | **Sighting** | Faction (if flag visible), ship count ±1, class mix (warships vs merchants), heading |
| otherwise | **Glimpse** | "A fleet", size category (Small 1–3 / Medium 4–8 / Large 9+), position only |

Detected fleets appear on the map **only as of the Tide they were seen**. Markers fade, showing their age (1 Tide, 2 Tides…), and expire after 5 Tides.

## 9.3 Intel reports as objects

Every detection generates an **Intel Report** that is stored in the player's **Intel Ledger**.

| Field | Notes |
|-------|-------|
| id | Server ID |
| tide | When it was observed |
| position, heading | — |
| fidelity, contents | As above |
| **provenance** | `Own` (your own observer, verified by the server) or `Received from <player>` |

### Sharing
- **Share** a report with a player, the faction intel board, or allies. This is instant, and the recipient gets a copy marked `Received from <you>`.
- **Shared vision** (via Alliance or faction) automatically shares all `Own` reports. These copies are marked `Allied vision`, and the server guarantees they are authentic.

### Selling
- **Intel market:** reports can be listed on the Exchange (in the "Intel" category) for gold. The listing shows only the metadata (tide, area, fidelity, subject faction). The contents are revealed after purchase.
- The seller's **intel reputation** (see 9.4) is shown on each listing.

### Lying (forged reports)
- Any player can create a **forged report** in the Intel Ledger, with fields of their choice (any position, ships, faction, fidelity).
- A forged report cannot be marked `Own` or `Allied vision`. When sent, it appears to recipients as `Received from <you>`, **exactly like a real shared report**. Recipients cannot tell them apart from the report itself.
- **This is intended.** Trust is a social resource.

## 9.4 Intel reputation (soft verification)

To make lying a meaningful risk rather than free:
- Whenever a recipient later gets their **own** detection of the same area and Tide, or the subject fleet's position is revealed in a battle, the server **checks the received report** against the truth.
- The *recipient* privately sees: "Report from Captain X (Tide 41) was **consistent** / **inconsistent** with later observations."
- Each player's public **intel reputation** is the share of their shared or sold reports that were later checked and found consistent, shown as "73% consistent (22 checked)". Reports that are never checked don't count.
- Forgers can therefore build trust with true reports and spend it on a lie at the moment that matters. That is the drama the game wants.

## 9.5 Other intelligence sources (post-MVP)

- **Informants:** pay gold to place an informant in a foreign port (requires a Market there). It reports ship construction and docked fleets each Tide, and may be discovered (10% per Tide).
- **Captured logbooks:** capturing a ship gives its owner's last 3 Tides of `Own` intel.
- **Rumours at Free Ports:** low-fidelity reports about distant areas, bought from NPCs.
