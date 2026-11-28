# Playtest run-002: the Warmonger

- **Date:** 2026-11-28
- **Build:** M3 (`fc41e14`), plus the fixes made during the run (W4, W6, W9)
- **World:** seed 3030, 40 NPC Captains, 1 agent player (Captain 1, player 121, on Wrencrag)
- **Persona:** the Warmonger (docs/14 14.4): arm fast, pick a weak neighbour, raid, try to conquer.
- **Length:** 32 Tides. Orders are in `orders/tide01.json` … `tide29.json`.
- **Target:** Iskstone, 5 hexes away, owned by Piet Holt (an NPC Builder).

## Journal

**Tide 0.** Wrencrag is Medium, with timber and spice. The Free Port is 3 hexes away. My nearest neighbour is Iskstone, 5 hexes away, but `view` only tells me its owner's *id*. I can't see a name, population or defences, and no command lists captains (W1).

**Tides 1–4.** Built a Barracks and a Sawmill, and bought 15 Arms at the Free Port for 30 each. Sending treasury gold to the Bank by courier (the run-001 fix) worked smoothly.

**Tide 5.** Trained 10 marines and declared war on Piet Holt. It takes effect next Tide, as designed.

**Tides 6–7.** At war. Embarked the 10 marines on my Sloop, set it Aggressive, and set my merchant to Evasive with surrender-cargo on.

**Tides 8–10.** Ordered the raid. On the way my Sloop met Piet's *empty* merchant, which "surrendered" with nothing to take. Then it happened again, and again. **Both fleets were frozen in the same hex every Tide** (W4). I fixed this during the run (see below), and the Sloop reached Iskstone at Tide 11.

**Tide 11.** RAID succeeded: 20 stone and 103 gold, for 3 marines lost. My 20-unit hold filled with cheap stone, even though Iskstone had spice (W5).

**Tide 13.** Second raid: farm and resin tapper destroyed, 26 gold, but "took no goods". The hold was still full of stone, and the report didn't say so (W7). Piet Holt offered peace at this point; the NPC peace logic works. *Admin peek:* Piet had no soldiers because his island was full and he couldn't fit a Barracks (W3).

**Tides 16–18.** Iskstone was down to 31 pop, below the threshold of 40. I landed 10 marines and held it for 1 of 3 Tides, then the occupation failed: "the garrison was beaten". The unarmed militia had attacked my garrison and wiped it out on a 10% roll. The design says only relief troops fight an occupation (W9). Fixed during the run.

**Tides 22–28.** Bought 12 more Arms, trained 10 marines and embarked them. This restock took about 7 Tides of logistics. That's the slow, consequential pace the game wants.

**Tides 29–31.** Landed again and held it 3/3. **Iskstone is mine.** It came with its treasury (190 gold), stores (375 food, 368 stone, 278 fiber…), a Barracks, and 10 Tides of unrest. Piet Holt, an NPC with one island, left the world, and our war ended. My Dispatch didn't mention either (W12).

## Findings

| # | Severity | Finding | Status |
|---|----------|---------|--------|
| W4 | **Critical** | A pursuer and a surrendering or escaping fleet stayed in the same hex and made contact again every Tide. Both were frozen indefinitely. | **Fixed during the run.** Contacts only happen when a side wants to fight, and fleets that met without a battle ignore each other for a Tide. |
| W9 | **Important** | The militia attacked an occupying garrison every Tide. One bad roll wiped it out. The design says only *relief* troops contest an occupation. | **Fixed during the run.** Only soldiers and marines on the island fight the garrison. Losing a round costs casualties, not the whole garrison. |
| W1 | **Important** | No way to see other captains: names, islands, wars, protection. Picking a target meant guessing from player ids. | **Fixed:** new `captains` command. `view` now shows owner names. |
| W3 | **Important** | NPCs with a full island can't build a Barracks, so they never train defenders. One Sloop with 10 marines took an NPC's only island. | **Fixed:** at war with no Barracks and no free slot, NPCs demolish a low-value building to make room. |
| W6 | **Important** | Older saves failed to load after the model gained a field. In a permanent world, saves must survive upgrades. | **Partly fixed:** the loader tolerates missing new fields. **Follow-up:** real save migrations. |
| W5 | Minor | Raiders filled small holds with cheap goods. | **Fixed:** raiders take the most valuable goods per unit first. |
| W7 | Minor | A raid with a full hold said "took no goods" without saying why. | **Fixed:** the report says the hold was full. |
| W2 | Minor | "Surrendered, but had nothing to take" didn't say which ship. | **Fixed:** names the ship. |
| W12 | Minor | No Dispatch notice when an enemy is driven out of the world and the war ends. | **Fixed.** |

## Balance observations (not changed)

- **Conquering an NPC is cheap.** One Sloop and about 25 marines (about 750 gold of Arms) took an NPC's only island in 31 Tides. Militia strength (20% of pop at 0.5) is low, so raids against unprepared islands almost always succeed. The W3 fix should help NPCs. Revisit militia strength after the next simulation pass.
- **Logistics dominate,** in a good way. Every restock of marines is a 6–7 Tide loop of buying Arms at the Free Port, sailing, unloading and training.
- **Food on Wrencrag got tight** (+2.8 per Tide) as people were pulled into marines. A real cost of war.

## What worked

- War declarations warn the target a full Tide ahead.
- Raids, loot, building damage, Ravaged status and Stripped status all worked as designed.
- The NPC offered peace once it was losing.
- Captured islands keep their treasury and goods, which makes conquest worth it. The unrest that follows makes it costly.
- Elimination and NPC departure were recorded in the Chronicle.
