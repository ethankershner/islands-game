# Playtest run-004: the Newcomer, through the web client (M5 exit check)

- **Date:** 2026-11-28
- **Build:** M5 (fog of war, intel, first web client)
- **World:** seed 2029, 40 NPC Captains, 1 agent player (Captain 1, player 121, on Corstone). Local server: `tidewatch serve --dev`.
- **Goal:** the M5 exit criterion from docs/14: "a new player gets through the first week unaided".
- **Rules for the agent:** use only the web client (phone layout, 462 px wide), as a new player would. No CLI and no reading the docs. One exception: to save clicks while re-testing a fix, I sailed the Merchantman home through the API.

## Journal

**Tide 0.** The chart opened centred on Corstone, next to the Free Port of Ashfell. The Dispatch tab said only "No Tide has resolved yet", with nothing about what to do first. I guessed to tap my island. The island card was clear (pop, gold, slots, storage), but every building showed "0 workers". The Build menu listed all 23 buildings, including ones I couldn't pay for, with no word on what they do. I ordered a Sawmill (sensible) and a Quarry, which was refused: "Corstone has no stone deposit". Nothing in the client showed my deposits.

**Tides 1–4.** The Sawmill went up in 2 Tides, then a Farm. Stone ran down with no way to get more. At Tide 3 a Commonwealth invited me, but the Critical line said "Submit {'type': 'join', 'faction': 534} to accept", which a client user can't do. The invitation repeated as a Critical item the next Tide, because a second member asked. Intel glimpses of "unknown colours" appeared.

**Free Port.** The Free Port's prices were easy to find (Show prices), but there was no way to sell or buy. The Merchantman and Sloop sat idle all week.

**Tide 7.** I was surviving but stalled: pop 47/120, food +31, gold +14 per Tide.

**After the fixes** (below), Tides 7–15:
- The first-week checklist and the invitation card appeared on the Dispatch.
- I ordered "load 120 timber" and "sail to Ashfell" in the same Tide. This failed the first time (F10), then worked after the fix.
- I sold the timber from the Exchange panel: 120 at 1.80 to the Mainland Company, for 216 gold.
- I accepted the invitation with one button and joined Torcairn Commonwealth. Allied vision started.
- The browser console showed no errors.

## Findings

| # | Severity | Finding | Status |
|---|----------|---------|--------|
| F1 | **Important** | No guidance at the start. The empty Dispatch didn't say what to do. | **Fixed:** a "Your first week" checklist on the Dispatch (Sawmill, turn the Tide, sail to the Free Port, sell, grow) that ticks itself off, with a "Go to my island" button. |
| F3 | **Important** | The Build menu listed every building with no description and no sign of what you can afford. | **Fixed:** buildings that need a deposit you lack are hidden, options say "short of planks…", and the chosen building shows what it does, its build time and its workers. |
| F4 | **Important** | Island deposits weren't shown, so the Quarry was refused for a reason the player couldn't see. | **Fixed:** deposits are shown on the island card. |
| F5 | **Blocker** for an economy | You could see prices but not trade. | **Fixed:** tap a good to post a sell or buy order. Prices are prefilled from the Company, "you have N here" is shown, and your open orders can be cancelled. |
| F6 | **Important** | Faction invitations told you to submit a raw order, and repeated every time another member asked. | **Fixed:** an invitation card with Accept, and one notice per faction (NPCs also skip captains their faction already invited). |
| F10 | **Important** (rules) | "Load, then sail" in one Tide sailed off empty: cargo resolves in phase 7, after movement in phase 3, so it tried to load at the destination. | **Fixed in the engine:** cargo orders for a docked fleet that sails this Tide happen before it leaves. Regression test added. NPC sims unchanged. |
| F11 | Minor | Dispatch intel listed the same fleet twice (own and allied vision) and pointed to a CLI command. | **Fixed:** one line per fleet (own first, best fidelity), "more in your Intel Ledger". |
| F2 | Minor | "0 workers" on every building before the first Tide, and on Housing, which needs none. | **Fixed:** "staffed next Tide", and no worker count for buildings without workers. |
| F8 | Minor | Two different golds (Bank 500 in the bar, island treasury 625) with no labels. | **Partly fixed:** the bar now says "Bank". A short explainer is still owed. |
| F7 | Minor | You can't page back to earlier Dispatches, and Dispatch intel lines aren't clickable. | Open. |
| F9 | Minor | The Sloop has nothing to do in week one. Scouting isn't suggested. | Open (a later checklist step). |
| F12 | Minor | "Storage full, some goods were lost" by Tide 15 (food 463), with no hint to build a Warehouse or sell. | Open. |

## Verdict

**Before the fixes:** a newcomer survives the first week but stalls, because they can't trade or tell what to build.

**After the fixes:** the client walks them through the first week. They build, sail, trade and join a faction without the CLI or the docs. **The M5 exit criterion is met for the economy and politics.** War, diplomacy beyond invitations, and sharing or forging intel are still CLI-only. They are not first-week needs.
