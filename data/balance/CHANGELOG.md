# Balance changelog

Every change to the balance files gets an entry naming the run that motivated it
(docs/13-technical-design.md 13.7). Simulation reports live in `playtests/sims/`.

## 2026-12-05: warships

After the gun founders, NPCs still launched almost no warships. A warlord's Shipyard waited
for Hall L2, its one slipway was busy with Settler's Barques, and a sloop's goods were bid
for after the Hall's. 30 NPCs, 300 Tides (seed 77 / 5):

| Measure | Before | After |
|---------|--------|-------|
| Warships launched | 1-6 | 22 / 11 sloops |
| Bigger than a sloop | 0 | 0 |
| Sea battles | 0-5 | 2 / 9 |

| Change | Was | Now | Why (run) |
|--------|-----|-----|-----------|
| `war.start_buildings` (`npc.yaml`) | (none) | Warlords and Corsairs start with a Shipyard | A Shipyard waited for Hall L2 |
| Shipyard at war (`npc/military.py`) | Hall L2 only | at Hall L1, making room once there's a Barracks | Most warlords never had a yard |
| A warlord at war founds no colony (`npc/colonize.py`) | Barques took the slipway | warships only | The slipway was busy with Barques |
| Warship goods at war (`npc/planner.py`) | bid for in name order | bid for first | The last 20 resin for a sloop never came (seed 5) |
| Queued projects (`_feed_queue`) | wanted nothing | want what they lack | A queued farm sat unstarted for 140 Tides (seed 77) |
| Merchants at port | sold everything in the hold | sell only what home doesn't want, and leave the rest in store | Unsold iron shuttled back and forth while purchases waited |
| `food_import_tides` (`npc.yaml`) | (none) | 10 | A raid burned a warlord's farm and fishery; it starved waiting for timber at 95% bids (seed 42) |
| Urgent wants | (none) | food, and a farm's goods when hungry, bid at the Company's price at the nearest port | Same |

`test_npc_world_with_warlords_stays_healthy` now allows 20 starving island-Tides, up from 10.
With a Shipyard, warlords raid harder: on seed 42 one warlord home is raided by three enemies
and dies out over 17 Tides. On seeds 3, 7, 11 and 77 no island starves, with or without the
Shipyard.

Still open:

- Warships are all sloops. A brigantine or frigate needs a level-2 Shipyard, which needs Hall
  L2, and warlords stay poor (400-600 gold in the Bank) and short of tools.
- A home far from its Free Port that loses its farms can starve anyway: the crew eats the
  imported food on the voyage home.

## 2026-12-05: gun founders

Foundries never got built: a Hall L1 island has 9 plots, and a smelter island's farms,
housing, harbour, counting house, mine and smelter leave room for one of a workshop or a
foundry. Foundries also turned 180 gold of iron into 120 of cannon. 30 NPCs, 300 Tides
(seed 77 / 5):

| Measure | Before | After |
|---------|--------|-------|
| Foundries | 0 / 0 | 3 / 2 |
| Cannon cast | 0 | 317 / 361 |
| Tools traded between captains (200 Tides) | 235 / 397 | 440 / 523 (300 Tides) |
| Islands at Hall 2+ at Tide 200 | 10 / 16 | 13 / 15 |
| Trade between captains | 15% / 27% | 17% / 26% |
| Islands held at Tide 300 | (not run) | 36 / 41 |

| Change | Was | Now | Why (run) |
|--------|-----|-----|-----------|
| Foundry recipe (`buildings.yaml`) | 12 iron → 2 cannon | 8 iron → 2 cannon | 180 gold of iron made 120 of cannon |
| Smelter specialty (`npc/planner.py`) | a workshop, then a foundry | warlords and corsairs a foundry, others a workshop | No room for both at Hall L1 (seed 5) |
| Keep a plot for the specialty | (none) | the last free plot, unless at war without a Barracks | A farm took the cleared plot while iron came in (seed 77) |
| `SACRIFICE_ORDER` | foundry before the mine | foundry after it | A Barracks demolished the new foundry the next Tide |
| Loading surplus (`_fit`) | biggest piles first | most valuable first | Stone filled the hold; 1,200 of 1,400 tools stayed home (seed 5) |
| `want_margin` (`npc.yaml`) | (none) | 1.5 | Buying exactly one project's shortfall: 15 Tides for 10 planks and a tool (seed 5) |

Still open: hardly any new warships by Tide 300. A warlord's one slipway is busy with
Settler's Barques, and a sloop needs planks, canvas, resin, iron and cannon, often a voyage
each.

## 2026-12-05: captains trade with each other

The trade assessment (`playtests/sims/trade-assessment-2026-12-05.md`) found the Mainland
Company was 96-98% of all trade value, and nobody ran the iron chain. 30 NPCs, 200 Tides,
before and after:

| Measure | Before (77 / 5) | After (77 / 5) |
|---------|-----------------|----------------|
| Trade between captains | 2.3% / 3.6% | 15% / 27% (30%+ in the first 100 Tides) |
| Smelters / workshops at Tide 200 | 0 / 0 | 9 / 8 and 7 / 7 |
| Tools made | 0 | 1,962 / 1,330 |
| Islands at Hall 2+ (Tide 100 / 200) | 7 / 15 and 12 / 17 | 2 / 10 and 7 / 16 |
| Idle gold at Tide 200 | 106k / 89k | 95k / 99k |
| Islands held | 36 / 35 | 32 / 36 |

| Change | Was | Now | Why (run) |
|--------|-----|-----|-----------|
| `mainland_company.scarce` (`market.yaml`) | every good at 150%, 200 a Tide | iron 200% (15), tools 200% (8), arms 200% (6), cannon 250% (2) | The Company sold every tool (seed 77); at 250% and 4-6 tools, Hall L2 came 100 Tides late |
| NPC prices (`npc.yaml` `planner`) | `sell_price_mult` 0.9, `buy_price_mult` 1.8, unsold goods dumped after 2 Tides | `ask_mult` 1.05 down `ask_step` 0.1 a visit; `bid_mult` 0.95 up `bid_step` 0.25; `market_wait` 2, `market_raises` 3 | Asks at the Company's 60% and bids above its 150% meant NPCs only ever met the Company |
| `port_detour` | always the nearest Free Port | up to 8 hexes farther for a better book | Toolmakers sold at one port while buyers bid at another (seed 77) |
| `made_goods_reserve` | refined goods kept like any building good (half the warehouse) | 25 | A toolmaker sold none of its tools |
| `input_stock_tides` | (none) | 5 Tides of inputs for smelters, workshops, armories and foundries | Ore islands had no timber to smelt with |
| Mine score on an ore deposit; smelter, workshop (no Hall L2 needed), foundry, armory (`npc/planner.py`) | smelter 45, workshop only at Hall L2 | mine 76, smelter 70, workshop 78 first with room cleared for it | 0 smelters and 0 workshops in 200 Tides |
| `SACRIFICE_ORDER` (`npc/military.py`) | smelter 4th to go for a Barracks | the iron chain last | War by Tide 20 demolished every smelter (seed 77) |
| Sawmill and weavery inputs | (none) | not bought | Planks from timber bought at 150% are worth less than the timber |
| War ban, faction fees, blockaded harbours (`rules/market.py`, `rules/orders.py`) | in docs/05 but not built | built | Shutting trade down did nothing |

## 2026-12-05: wars in the first month

Players shouldn't wait more than a month for a war. Before: the first NPC war came near Tide
250 (seed 77), Tide 51 (seed 5). Now, 30 NPCs and no humans, first war at Tide 23 (seed 5),
19 (42), 18 (77), 21 (1234) and 18 (9), with sea battles by Tide 40 on two of them.

| Change | Was | Now | Why (run) |
|--------|-----|-----|-----------|
| `war.earliest_tide` (`npc.yaml`) | (none) | 15 | Just after new-player protection (14) |
| `war.power_ratio` | 1.0 (hard-coded) | 0.9, and a Monarch counts the kingdom's fleets | At 1.1 only one warlord could ever declare (seed 77) |
| `war.declare_chance` | (none) | 0.3 × aggression per Tide | |
| `war.start_ships` / `start_marines` | a sloop | brigantine + merchantman, 20 marines (Warlords, Corsairs) | Warships waited on cannon and canvas for 200 Tides |
| Council of war (`npc/military.py`) | (none) | a warlike vassal urges the Monarch, who may declare | Kingdoms are most of the map and only Monarchs act for them |
| `war.break_pact_aggression` | 0.8 | 0.6 | Nearly every neighbour had a pact (seed 5) |
| Commonwealth war votes (`npc/politics.py`) | non-warlike members vote no | they abstain unless they like the target (no), are doves below `easy_war_aggression` 0.3 (no), or it's a sure win at `easy_war_odds` 1.5 (yes) | Every war proposal failed 6 votes to 9 (seed 5) |
| `war.truce_tides` | (none) | 30 | A Commonwealth redeclared within 3-5 Tides of every peace, 5 times (seed 5) |
| `colonize.war_front` | any war stops colonizing | only an enemy island within 12 hexes | A Commonwealth's war froze half the map's expansion: 1 colony in 220 Tides (seed 5) |

## 2026-12-05: bigger ships and blockades

Blockades were a flag that closed the Exchange and dented happiness. Now they're sieges:
starvation, a fort duel, relief battles, siege progress and surrender (docs/07 7.8,
`rules/blockade.py`). Watched simulation, seed 77, 30 NPCs: from no wars at all in 300
Tides to 15 wars and 11 blockades by Tide 450, one taken to surrender (tribute) three times.

| Change | Was | Now | Why (run) |
|--------|-----|-----|-----------|
| `blockade` block (`combat.yaml`) | starve_after 3, happiness -5 | + food cut 10%/Tide to 60%, fishing stops, production -15%, siege progress (1, +4 starving, +2 unrest, +0.05 per bombard, half while the fort holds), fort toughness 25, tribute 30% | Blockades take islands now (staged world, seed 42) |
| `fort_toughness` | (new) 6 | 25 | At 6 a level-1 fort was silenced in one Tide and a home fell in 12 Tides |
| `progress_base` / `_starving` / `_unrest` | (new) 2 / 6 / 3 | 1 / 4 / 2 | Same run: a starving island now holds about 17-20 Tides |
| `bomb_ketch` (`ships.yaml`) | (new) | yard L2, 6 guns, bombard 30, 500 gold | A siege ship: shells forts, speeds a blockade |
| Ship `role` text (`ships.yaml`) | (new) | one line per class | For the client's shipwright |
| `colonize.max_islands` warlord / corsair (`npc.yaml`) | 4 / 2 | 2 / 1 | Warlords spent everything on colonies and never armed: no wars in 300 Tides (seed 77) |
| NPC goods for a queued ship (`npc/colonize.py`, `npc/military.py`) | not wanted | wanted until it starts | A Barque queued when the goods were there waited forever once they were spent, and blocked every warship after it (seed 77) |

## 2026-12-05: NPC expansion

Watched simulation, seed 77, 30 NPCs and no humans: islands held stayed at 30 of 120 for
380 Tides. NPCs had no colonization logic, filled their home islands, and banked gold
with nothing to spend it on. With these changes, two seeds reach 46 and 54 islands held by
Tide 300 (colonies start around Tide 150).

| Change | Was | Now | Why (run) |
|--------|-----|-----|-----------|
| `settlers_barque.cargo` (`ships.yaml`) | 100 | 300 | The Founding Kit is 270 goods: a lone Barque could never carry it, for humans or NPCs (tests set cargo directly, so nobody noticed) |
| `colonize` block (`npc.yaml`) | (new) | islands wanted per archetype (Builder 5 ... Corsair 2, +1 if greedy), start chance, range 10, target scoring, cooldown 8, Shipyard score 90 | NPCs now colonize (`npc/colonize.py`) |
| `buy_price_mult` (`npc.yaml`) | 1.5 | 1.8 | The Company sells at 1.5 x base x drift (up to 1.2): NPC bids for tools and planks often never filled |
| NPC refining (`npc/planner.py`) | Sawmill only with a Lumber Camp; no Workshop | Sawmill or Smelter when timber or ore piles up; a Workshop at Hall 2 | Tools gate Hall upgrades, Shipyards and Barques; NPCs bought them ten at a time for 150 Tides |

**Known and accepted:** expansion still starts late (about Tide 150), because early gold income is
low (about 10 gold a Tide), and a colony costs about 1,500 gold all-in. Warships and wars fell
nearly to zero in these runs: NPCs don't colonize at war, and spend on expansion instead. Fighting
over free islands should bring war back; that is the next thing to tune.

## 2026-12-05: huge islands

| Change | Was | Now | Why (run) |
|--------|-----|-----|-----------|
| `huge` size (`islands.yaml`) | (new) | 15 slots, base housing 60, occupation threshold 80 | Design feedback on the redesigned client: islands looked too uniform. A rare fifth size gives the archipelago real giants worth fighting over. |
| `size_shares` (`worldgen.yaml`) | islet .30, small .35, medium .25, large .10 | islet .28, small .33, medium .24, large .10, huge .05 | Same |
| `deposit_count.huge` (`worldgen.yaml`) | (new) | 3-4 | Same. Free Ports stay on medium or large islands; spawns never land on huge ones. |

## 2026-12-05: charted waters (client redesign)

| Change | Was | Now | Why (run) |
|--------|-----|-----|-----------|
| `charting` block (`intel.yaml`) | (new) | home waters 5, other islands 3, fleet sight +1, Free Ports 1 | Design feedback on the run-004 client: the whole-world chart was overwhelming. Players now see their own corner first and chart the rest by sailing. Client only; no effect on NPCs or the simulation. |

## 2026-11-28: M2 first tuning pass

| Change | Was | Now | Why (run) |
|--------|-----|-----|-----------|
| Spawn island size (`worldgen.yaml` `spawn.size`) | small (6 slots) | medium (9 slots) | M1 100-Tide bot run: home islands were full by Tide 3, so no Sawmill or Shipyard was possible |
| Hall slot bonus (`islands.yaml`) | none | +1 slot at L2, +1 at L3 | Same run: no way to grow once an island was full |
| `growth_stock_tides` (`population.yaml`) | (new) | 4 | Same run: 400+ food stored while pop stopped growing |
| `commerce_per_pop` (`population.yaml`) | 1 | 0.6 | `sims/seed42-t200` before tuning: gold supply grew 35k -> 403k (11x). Commerce (783k) dwarfed all sinks. |
| Bank `storage_fee` / threshold (`market.yaml`) | 0.2% above 10,000 | 0.5% above 5,000 | Same run: hoarded gold had no cost |

**Result** (seeds 42, 7 and 1234, 40 NPCs, 200 Tides):
- Gold growth fell to about 5.2–5.7x.
- Progression stayed similar: 38 of 40 NPCs reached Hall L2+, pop roughly 2.6–2.8x.
- Starvation was rare (2–5 Tides with any starving island).
- Freight: 84–114 delivered, at most 1 late.

**Known and accepted:** gold still accumulates, because M2 has few gold sinks. Revisit when M3 adds warships, combat losses and colonization.

## 2026-11-28: Playtest run-001 fixes

| Change | Was | Now | Why (run) |
|--------|-----|-----|-----------|
| `free_ports.captains_per_port` (`worldgen.yaml`) | 4 ports for 51 spawns | at least 1 per 8 captains (7 ports) | run-001 F0: homes were 15–25 hexes from a Free Port |
| Spawn seating | random | humans nearest a Free Port, NPCs farthest | run-001 F0 |
| `bank.courier_fee` (`market.yaml`) | (Counting House only) | 3% from any own Harbor | run-001 F3: Bank ran dry after the first purchase |

**Result** (seeds 42, 7 and 1234, 40 NPCs, 200 Tides):
- Starvation fell to 0 Tides (was 2–5).
- Median home pop rose to 113–120 (was 99–109).
- Freight delivered rose to 102–132 (was 84–114).
- Gold growth fell to 4.5–5.4x.
- The player-to-player share dropped to 3–6%, because more Free Ports spread out the traffic.

## 2026-11-28: M3 (combat)

| Change | Was | Now | Why (run) |
|--------|-----|-----|-----------|
| New file `combat.yaml` | — | every combat, raid, occupation, blockade, colonization and protection number from docs/07 and docs/11 | M3 |
| Arms `base_value` (`resources.yaml`) | 30 | 20 | M3 sims: NPC marines cost 45 gold each from the Company, so raids were tiny. Recipe cost is ~19. |
| NPC `archetype_weights` (`npc.yaml`) | trader 4, builder 6 | trader 3, builder 4, warlord 2, corsair 1 | M3 |
| Crew food order (code) | hold first | home island first | M3 test: colonists' Founding Kit was eaten en route |

**Result** (seeds 42, 7 and 1234, 40 NPCs, 200 Tides):
- **Wars:** 0–8 declared; most ended in peace.
- **Fighting:** 0–6 raids and 0–2 sea battles. No islands taken.
- **Economy:** starvation 0, and freight delivered 59–93. That's lower than M2 because there are fewer Traders.
- **Gold:** still grows about 5.5–6x.

In 300-Tide runs, seed 42 reached 26 wars, 21 raids (12 succeeded) and 9 battles.

**Known:**
- NPC conquest doesn't happen yet.
- Gold still accumulates, because warships are a small sink so far.

## 2026-11-28: Playtest run-002 (Warmonger) fixes

No balance numbers changed. The rules fixes were contact intent and parley (W4), only relief troops contesting occupations (W9), per-unit-value loot (W5), and NPC Barracks room (W3).

Sims rerun on seeds 42, 7 and 1234: starvation 0, 0–8 wars, 0–6 raids, 0 sea battles. Battles fell because evasive merchants no longer get pulled into contacts.

## 2026-11-28: M4 (factions and diplomacy)

| Change | Was | Now | Why (run) |
|--------|-----|-----|-----------|
| New file `factions.yaml` | — | faction types, bonuses, taxes, FP, treaty-break Infamy, Infamy effects | M4 |
| NPC `archetype_weights` | no diplomats | diplomat 1 | M4 |
| `npc.yaml` `factions` | — | 1 NPC faction per 8 NPCs, 25% independent, Kingdom tax 15–25%, Commonwealth 10% | M4 |
| `npc_defer_fp` | (immediate) | 50 | run-003 D2 |

**Result** (seeds 42, 7 and 1234, 40 NPCs, 200 Tides):
- 5 NPC factions each.
- 0–6 wars and 8–21 treaties signed, none broken. Factions make the world more peaceful.
- Starvation 0.
- Gold grows about 6x, counting faction treasuries, which hold about 50k idle.

**Known:** faction treasuries need sinks (Wonders, the Favor Shop, faction warships).

## 2026-11-28: Faction treasury sinks

| Change | Was | Now | Why (run) |
|--------|-----|-----|-----------|
| `factions.yaml` `treasury` (new) | — | upkeep 2 gold per member per Tide; 1%/Tide holding fee above 2,000; Favor (cash in FP at 5 gold each, max 10% of the treasury per Tide); NPC grants above 1,500 | M4 sims: ~50k gold idle in faction treasuries |

**Result** (seeds 42, 7 and 1234, 200 Tides):
- Faction treasuries total about 7.5k (about 1.5k each, held near the grant threshold).
- Gold growth fell to about 5–5.5x.
- Starvation 0.

**Also fixed:** a crash when an *ally's* fleet evaded or surrendered in a battle side (M4b bug, found by seed 42).

**Open balance question:** conquering an unprepared NPC is cheap. One Sloop and about 25 marines took one in 31 Tides. Militia strength (20% of pop at 0.5) may be too low. Revisit after more runs.

## 2026-11-28: M5 fog of war and intel

| Change | Was | Now | Why (run) |
|--------|-----|-----|-----------|
| New file `intel.yaml` | (perfect information) | detection 5–98%, Full/Sighting share 0.33/0.66, Watchtower L1–3 range 4/5/6 and quality 8/16/30, settled islands range 1 and quality 4, reports fade after 5 Tides | M5 |
| `npc.yaml` `estimates` (new) | NPCs read true fleet power and Bank gold | from intel: warship 28, merchant 14, unseen captain 20, memory 12 Tides, ignore sources below 50% reputation | M5 |
| NPC `archetype_weights` | no schemers | schemer 1 | M5 |

**Result** (seeds 42, 7 and 1234, 40 NPCs, 200 Tides):
- 0–2 wars and 0–2 sea battles. The committed pre-fog runs had 1–10 wars and up to 6 battles.
- Patrols now chase only fleets they have detected, so chance meetings at sea are rarer.
- Part of the drop is a different archetype mix: adding Schemers changes the draws, so there are fewer warlords.
- Changing the unseen-captain guess between 0 and 20 changed only seed 1234 (5 wars at 0, 2 at 20).
- Schemers' reputations are about 95–100% consistent. Dishonest ones only forge in wartime, which was rare in these runs, so forging is covered by unit tests.
- Gold growth is about 5.6–6x. Starvation 0.
- Run time is about 40–50 ms per Tide (it was 31).

**Open:** the world may now be too peaceful for a war game. If friend playtests agree, give warlords a scouting behaviour (send a Sloop to look before declaring war) rather than lowering the caution.

## 2026-11-28: A more warlike world under fog

| Change | Was | Now | Why (run) |
|--------|-----|-----|-----------|
| NPC scouting | none | warlords, corsairs and schemers send their starter Sloop next to a nearby rival's home before judging it, then remember it for 20 Tides | M5 sims: fogged NPCs never saw harbour fleets, so they never felt strong enough |
| War-target strength | the whole party's estimate | local strength (fleets seen within 5 hexes of the home, defences, a guess if unscouted) plus 15% of the rest of the party (`npc.yaml` `near_home`, `rest_of_party_pct`) | Same: every faction looked 125–380 strong, against warlords at 24 |
| War threshold | own > 1.5x theirs | own > 1.1x theirs | Same |
| Warlord fleet target | 2 + 4 x aggression | 3 + 6 x aggression ships | Same |
| Peacetime Barracks and Shipyard for warlike NPCs | any Hall | Hall L2+ | Every warlord was stuck at Hall L1 for 200 Tides: military buildings filled the island before a Sawmill |
| Warlords without marines | sail home | hunt the enemy's shipping (plunder) | Wars with nothing to do |

**Result** (seeds 7, 42, 1234, 5, 6 and 8; 200 Tides):
- Wars per seed: 0, 2, 9, 0, 4, 0. Before this pass: 0, 1, 2 on the first three.
- Battles stay rare (0–2), and raids fell to 0 (they were 0–8). Wars start late, after warlords reach Hall L2 and have no Barracks yet.
- Warlords now grow: the only NPCs at Hall L1 at the end are 0–4 non-warlords.
- Gold growth is 3.9–5.7x. Starvation 0.

**Open:**
- Raids need marines, and marines need a Barracks plus arms, which warlords get late.
- A Hall L1 Shipyard brought the stalls back, so it was not kept.
- Next levers: start-of-war marine training, and an arms purchase priority for warlords.
