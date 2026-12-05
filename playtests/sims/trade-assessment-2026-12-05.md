# How necessary is trade? (2026-12-05)

**Question.** Islands were meant to have different resources so that captains must trade with
each other, and form factions to do it. Is trade really crucial, and does shutting it down hurt?

**Method.** Worlds of 30 NPCs and no humans, seeds 77 and 5, run for 200 Tides three ways:

- **normal**;
- **no Company**: the Mainland Company posts no orders, so captains can trade only with each other;
- **no trade**: every Exchange order goes unfilled and is refunded.

Every market fill was logged by who traded with whom. Production and buildings were counted on
seed 77.

## Findings

### 1. Trade is essential. Without it, islands never grow past their first Hall level.

| Tide 200 | normal (77 / 5) | no Company (77 / 5) | no trade (77 / 5) |
|---|---|---|---|
| Islands at Hall 2+ | 15 / 17 | 0 / 0 | 0 / 0 |
| Shipyards | 10 / 15 | 0 / 0 | 0 / 0 |
| Islands held (from 30) | 36 / 35 | 30 / 30 | 30 / 30 |
| Buildings | 273 / 285 | 247 / 259 | 244 / 260 |
| People | 2,492 / 2,496 | 2,296 / 2,360 | 2,256 / 2,320 |
| Idle gold (NPC bank + treasuries) | 106k / 89k | 163k / 164k | 156k / 165k |

Without trade:

- no island reaches Hall 2;
- nobody builds a Shipyard;
- nobody founds a colony;
- gold piles up with nothing to spend it on.

The deposit spread works as designed. Of the 30 NPC homes, 10 have ore and 9 have timber, but
only 1 has both, and both are needed to make iron. Hall upgrades need tools, which are made from
iron and planks. No island has everything it needs.

### 2. But captains hardly trade with each other: the Mainland Company is the whole economy.

| 200 Tides, gold traded | seed 77 | seed 5 |
|---|---|---|
| Captains buying from the Company | 150,174 | 170,454 |
| Captains selling to the Company | 122,714 | 113,287 |
| Captain to captain | **6,486 (2.3%)** | **10,452 (3.6%)** |

- **What it sells and buys.** The Company sells every good at every Free Port, refined and
  military goods included, 200 units per good per Tide. It buys everything at 60%.
- **What islands sell it.** Ore islands sell their ore to the Company (12,213 units on seed 77).
- **What islands buy from it.** Everyone buys their tools there (about 1,000 to 1,400 units).
- **Its price doesn't bite.** It sells at 150%, but NPCs hold about 100k gold that is doing
  nothing, so they hardly notice.

The doc calls the Company a safety valve (docs/05 5.3). In practice it is the hub every good
passes through, and it makes captains independent of each other.

The no-Company run confirms this. Captains trading only with each other moved just 3 goods
(stone, timber, planks) and never developed. NPCs don't post the offers another captain would
need to fill.

### 3. Nobody runs the refining chain.

In 200 Tides on seed 77, NPCs built:

- **Built:** 20 sawmills, 7 mines, 4 hemp fields.
- **Never built:** a smelter, a workshop, an armory or a foundry.

Production of refined goods over those 200 Tides:

| Good | Units made |
|---|---|
| Planks | 12,154 |
| Canvas | 313 |
| Iron | 58 |
| Tools, arms, cannon | 0 |

NPCs do have rules to build a smelter and a workshop, but those ideas lose out to others for
the few free building plots. So no island becomes "the toolmaker", and the specialised roles
that would make captains need each other never appear.

### 4. Hardly any warships were built.

Over 200 Tides NPCs built a couple of dozen sloops and nothing bigger. The only brigantines
were the 5 they started with. Cannon came only from the Company (20 bought in 200 Tides). This
is why wars now start early but rarely end in a decisive sea battle or a captured island.

### 5. Is shutting trade down harmful? Yes in principle, but war never shuts it down.

- **Losing all trade** freezes development, as the table above shows.
- **A war** blocks trade only between the two enemies. Almost all trade goes through the neutral
  Company at Free Ports, so an enemy's economy is untouched.
- **A blockade** closes only the island's own Exchange. NPC homes almost never have a Market
  (1 in 200 Tides on seed 77), so a blockade costs no trade at all. Its harm is hunger and lost
  production.
- **Ships still sail.** I found no rule that stops a blockaded island's own ships sailing in or
  out of its harbour.
- **Raiding merchants** (corsairs plundering near Free Ports) is the only way war touches trade.

Trade is a dependency the game never puts at risk. It doesn't push captains together, and war
doesn't threaten it.

## What it means for the design goal

The scarcity is there: no island can grow alone. But the Company absorbs it, so the
interdependence the design wants never reaches the players:

- you depend on a neutral vendor, not on your neighbours;
- factions add almost nothing to trade (half fees between faction members);
- war can't strangle anyone's economy.

## Next steps, in order

1. **Measure trade in the observer.** Add a dashboard to the Trade tab:
   - the Company's share against captain-to-captain trade;
   - the top flows of each good;
   - who makes and who buys each refined good.

   It's the number every later step tunes against. Small.
2. **NPCs make markets.** NPC merchants post resting sell orders for their surplus, at about base
   value, at their Free Port. They also post buy orders for their wants at about base value, and
   fall back to the Company only when nothing fills.

   NPCs then trade with each other and with human players at prices better than the Company's.
   Target: captain-to-captain trade above half of all value.
3. **Shrink the Company to a real safety valve.**
   - Sell only food and raw goods, or sell refined and military goods (tools, arms, cannon) at
     200 to 250% with small volumes, about 20 to 30 a Tide.
   - Keep buying at 60% as a price floor.
   - Tune with step 1 so that most islands still reach Hall 2 by about Tide 100.
4. **NPCs specialise in refining.**
   - Give refiners priority when an island holds or can import the inputs: a smelter on ore
     islands, a workshop and a foundry next to a smelter.
   - Add cannon to warship plans and buy it from producers.

   This creates toolmaker and gun-founder islands worth trading with, allying with, or seizing.
   It also gets warships built again.
5. **Make trade something war can attack.**
   - Blockaded harbours stop shipping in and out: a merchant must fight or run the blockade.
   - Escorts and convoys: escort contracts are already in docs/05.
   - A faction embargo: members refuse to trade with a party they're at war with.
   - Faction trade perks: an internal market without fees, and a faction warehouse.

   Starving a rival of tools then becomes real strategy.
6. **Revisit gold.** About 100k idle by Tide 200 means prices don't bite. After steps 2 and 3,
   check whether gold sinks are needed.

Steps 2 and 3 matter most, and should go together: making NPCs trade with each other without
limiting the Company changes little, and limiting the Company without NPC market-making would
leave islands stuck at Hall 1, as the no-Company run shows.

## Results (built the same day)

Steps 1-5 were built (see `data/balance/CHANGELOG.md`, "captains trade with each other", and
docs/05):

- **Dashboard.** The observer's Trade tab shows the captains' share, flows and makers, read
  from a new trade ledger.
- **Market makers.** NPC merchants post resting offers and bids near base value and pick their
  Free Port.
- **The Company** sells iron, tools, arms and cannon at a premium and in small amounts.
- **Specialists.** Ore islands smelt and make tools.
- **War and trade.** Enemies can't trade, faction members pay half the fee, and a blockaded
  harbour moves no goods.

| Tide 200, 30 NPCs | before (77 / 5) | after (77 / 5) |
|---|---|---|
| Trade between captains | 2.3% / 3.6% | 15% / 27% |
| Smelters / workshops | 0 / 0 | 9 / 8 and 7 / 7 |
| Tools made | 0 | 1,962 / 1,330 |
| Hall 2+ at Tide 100 / 200 | 7 / 15 and 12 / 17 | 2 / 10 and 7 / 16 |
| Islands held | 36 / 35 | 32 / 36 |

**The cost:** growth is slower, mostly on seed 77, where Hall 2 comes about 50 Tides later.
Tools are now made by 7 or 8 islands, and buyers wait for them.

**Not done yet:**

- No foundry or armory gets built: they need a free plot after the workshop. Cannon still come
  only from the Company, so warships are still sloops.
- Gold still piles up (about 95k by Tide 200).
- No escorts, convoys, faction warehouses or blockade runners yet.

*Scripts: `tradestudy.py`, `ts2.py` and `econ.py`, in the session scratchpad.*
