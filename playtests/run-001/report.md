# Playtest run-001: the Newcomer

- **Date:** 2026-11-28
- **Build:** M2 (`58bc10a`) plus the world-generation fix below
- **World:** seed 2027, 40 NPC Captains, 1 agent player (Captain 1, player 121, on Marfell)
- **Persona:** the Newcomer (docs/14 14.4). Skims, follows obvious goals, uses only the Player Text Interface.
- **Length:** 5 Tides (an initial run that was abandoned at Tide 0 is described under F0)
- **Orders:** `orders/tide01.json` … `tide05.json`

## Journal

**Tide 0.** *(First attempt, seed 2027 before the fix.)* My home was 21 hexes from the nearest Free Port. That's 7 Tides each way for my merchantman, so trading would be close to impossible. I stopped and reported it (F0).

**Tide 0 (restart).** I'm on Marfell, a Medium island with fiber, spice and stone, but no timber. Almost every building costs timber, so trade is the first thing to do. Rookfell Free Port is 3 hexes away. I had to work out the distance with a script; the `view` output doesn't show it (F6).

**Tide 1.** Queued a Hemp Field and a Spice Grove, and loaded 100 stone to sell. The Hemp Field started *and* finished in the same Dispatch ("1 Tides"), which read oddly (F4). Gold went down by 17.4, but the Dispatch only lists commerce +24.6 and upkeep -12. The 30-gold building cost isn't shown anywhere (F1).

**Tide 2.** Sailed to Rookfell and posted a buy for 100 timber at 5. I guessed that price from the design docs. There's no way to see market prices in the game (F2). The buy filled at 4.50 from the Mainland Company. Good. But my **Bank fell from 500 to 48**: buying spends Bank gold, while my 400+ treasury gold can't reach the Bank without a Counting House. One more purchase and I'd be stuck (F3).

**Tide 3.** Sold the 100 stone from the hold and loaded the timber in the same Tide. Ordering the sell before the load freed the cargo space. That felt clever, but a Newcomer wouldn't know to do it. The Bank recovered to 222.6.

**Tide 4.** Sailed home. The Spice Grove finished.

**Tide 5.** Unloaded the timber and started a Weavery. Happiness rose to 65 from Spice. The workforce is now 2 workers short. That's a real choice to make: more housing, or fewer buildings. Gold fell by 66 with no explanation (F1 again).

## Findings

| # | Severity | Finding | Fix |
|---|----------|---------|-----|
| F0 | **Critical** | Most home islands were 15–25 hexes from a Free Port: only 4 Free Ports for 51 spawns. This also slowed every NPC trade trip in the simulations. | **Fixed:** at least 1 Free Port per 8 captains, and humans get the spawns closest to a port (3 hexes in all test seeds; open spawns 3–6). |
| F3 | **Important** | Trade runs on Bank gold, but treasury gold can only reach the Bank through a Counting House. A new player runs out of Bank gold after one purchase. | **Fixed:** deposit/withdraw from any of your islands with a Harbor via a courier (3% fee). A Counting House lowers the fee to 1%, and still unlocks paying for construction from the Bank. |
| F2 | **Important** | No way to see market prices or order books. | **Fixed:** a new `market` command shows Company prices, last trades and open orders at a port. |
| F1 | **Important** | The Dispatch doesn't show construction spending, so gold changes look wrong. | **Fixed:** the gold summary now has a "construction" line and a Bank line. |
| F6 | Minor | `view` doesn't mark Free Ports or show distances. | **Fixed:** `view` now has a `ports` list (Free Ports and trading ports, with distances). |
| F4 | Minor | "(1 Tides)", and a 1-Tide build starting and finishing in one Dispatch. | **Fixed:** single-Tide projects now say "(finishes this Tide)", and the plural is fixed. |

## What worked

- The first trade loop takes about 4 Tides: sell stone, buy timber, sail home, build. It feels like a real decision.
- Sell orders can draw directly from a docked ship's hold, which saves a Tide.
- The labour shortage at Tide 5 is a meaningful choice.
- The Dispatch shows food clearly, with net flow and stores.

## Follow-up (same day)

I fixed all six findings and checked them by playing Tides 6–7 (`orders/tide06.json`):
- A courier deposit from the Harbor credited 194 of 200, after the 3% fee.
- The Tide 7 Dispatch shows `construction -50`. The Bank line (`to Bank …`) was added after Tide 6 was played; it is covered by `backend/tests/test_cli.py`, which checks `to Bank 100`.
- `tidewatch market 42` shows Company prices, last trades and the order book.
- `view` lists ports with their distances.

The regression test is `backend/tests/test_cli.py`. I reran the simulations on all three seeds; see the changelog in `data/balance/CHANGELOG.md`.
