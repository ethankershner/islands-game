# 14 · Scope, Roadmap & Project Goals

## 14.1 What kind of project this is

- **Free to play, non-commercial, experimental.** A fun project launched online for whoever wants to play. There is **no monetization**: no subscriptions, no store, no ads.
- **It must work with very few players.** It should be playable and fun with **5 humans**, thanks to NPC Captains (see [10](10-npcs-and-threats.md)), and grow gracefully to a few hundred.
- **Experimental by design.** Rules will change as we learn what's fun. Big changes are announced in the Chronicle ahead of time, but nothing here is sacred.
- **Cheap to run.** A single small server. Hosting cost should stay small enough to pay out of pocket indefinitely.

## 14.2 First playable version (MVP)

**Goal:** prove the core claim, that a daily-Tide world with interdependent islands and NPC Captains produces trade, cooperation and conflict that a handful of friends care about.

| System | MVP | Later |
|--------|-----|-------|
| Tide engine, orders, Dispatch | ✅ full | — |
| Map, islands, starting Core + Reach generation | ✅ | — |
| Storm expansion (expand-only) + Charter Waters | ✅ (rarely triggers at first) | — |
| **NPC Captains** (archetypes, rules-based AI, natural decline, Opinion, canned messages) | ✅ **core** | More archetypes, richer message templates |
| Resources | ✅ all 7 raw + 6 refined | Deepglass economy |
| Buildings | ✅ L1–L2 | L3 |
| Population, happiness | ✅ | Migration |
| Exchange + Mainland Company + Free Ports | ✅ | Smuggler's Coves, intel market |
| Freight contracts | ✅ | Escort contracts |
| Bank | ✅ deposit/withdraw/transfer | Loans |
| Ships | ✅ Sloop, Merchantman, Brigantine, Frigate, Barque | Galleon, Ship of the Line, Corsair |
| Combat, raids, blockades | ✅ | Boarding/capture |
| Occupation, colonization | ✅ | — |
| Factions | ✅ Kingdom, Commonwealth, Independents with protection (human- and NPC-led) | Company, Brotherhood |
| FP | ✅ earn + influence | Favor Shop |
| Diplomacy | ✅ War, Neutral, NAP, Alliance, basic treaties | Full clause editor, DMZs, tribute |
| Intelligence | ✅ detection, fidelity, share, forge | Intel reputation, selling, informants |
| The Deep | ❌ | ✅ after the first playtests |
| Wonders, Ages, Chronicle | Chronicle (basic) | Wonders, Ages, titles |
| Standing orders | ✅ routes, repeat, 3 conditionals | More condition types |
| Vacation/inactivity | ✅ | — |
| Mobile | Responsive web | PWA push notifications |

## 14.3 Milestones

**Status:**
- **M1** is done.
- **M2** is done in a first version: economy, Free Ports, Exchange, Mainland Company, Bank and freight, plus Trader and Builder NPC Captains and the simulation harness (`tidewatch sim`).
- **M3** is done in a first version: player-to-player war and peace, sea battles, stances and missions, troops, raids, blockades, occupation, colonization, elimination and respawn, the Harbor Charter, and Warlord and Corsair NPCs.
- **M4** is done in a first version: Kingdoms, Commonwealths and independents; taxes, Faction Points and governance; diplomacy between parties with treaties and Infamy; NPC factions, Diplomat NPCs, Opinion and messages. Playtest run-003 confirms the exit criterion.
- **Still to do:** the M4 items listed in docs/08 ("Not built yet"), standing Exchange orders, splitting and merging fleets at sea, escort and intercept missions, stolen-goods tagging, and **save migrations** so the permanent world survives model changes (playtest run-002 W6).

| # | Milestone | Content | Done when |
|---|-----------|---------|-----------|
| M0 | **Paper prototype** | Economy and combat in a spreadsheet. A tabletop playtest of a few islands with 4–6 friends over chat (1 Tide/day for 1–2 weeks), with a person playing the NPCs. | Interdependence produces trade. No obvious dominant strategy. |
| M1 | **Engine skeleton** | `rules` package, data model, Tide phases 0/3/8/9/10/11/14, islands, production, movement, text Dispatch | A test world runs 100 Tides deterministically |
| M2 | **Economy + first NPCs** | Buildings, pop, Exchange, Free Ports, Mainland Company, Bank, freight. Trader and Builder NPCs. | An NPC-only world runs 200 Tides with a stable economy (no runaway inflation, NPCs don't starve) |
| M3 | **Conflict** | Combat, raids, blockades, occupation, colonization, elimination and respawn. Warlord and Corsair NPCs. | NPC wars resolve plausibly. Battle results match spreadsheet expectations. |
| M4 | **Factions & diplomacy** | Kingdom, Commonwealth, independents, FP, relations, treaties. NPC factions, Opinion, Diplomat NPCs, canned messages. | A human can join, lead, ally with or fight NPC factions in a test world |
| M5 | **Intel & client** (backend done; first web client: chart, islands, fleets, Dispatch, intel, messages) | Detection, reports, forging (Schemer NPCs), map client, mobile layout, notifications | A new player gets through the first week unaided |
| M6 | **Local agent playtests** | Repeated local runs with AI agents playing as human captains, feeding balance and rule changes (see 14.4). **The loop itself starts at M2.** This milestone is the gate before real people play. | Three consecutive runs with no critical issues. Every persona finds meaningful choices on most Tides. No dominant strategy or exploit left open. |
| M7 | **Friends playtest** | A throwaway world, 5–15 invited players + NPCs, Tide every 24h, 4–8 weeks | People keep logging in without being reminded, and tell stories about what happened |
| M8 | **Open launch** | Wipe the playtest world. Start **the permanent world**. Open sign-ups. Add the Deep, Company and Brotherhood as they're ready. | — |

After M8, development continues as a living experiment: add a system, watch what players do, adjust.

## 14.4 The local playtest loop (AI agents as players)

**Idea:** before any real person plays, run complete games locally where **AI agents (Claude) play as the human captains**. Each agent records what it did and how it felt about it. Then review the results, adjust settings and rules, and run again. Repeat until the game holds up. The loop starts as soon as there's something to play (M2, the economy) and continues as each system is added.

### Three layers of testing

| Layer | Who plays | Scale | What it finds |
|-------|-----------|-------|---------------|
| **1. Simulation runs** | NPC Captains only | Hundreds of Tides, in minutes | Numbers: inflation, starvation, runaway factions, NPC behaviour, performance |
| **2. Agent playtests** | 3–6 Claude agents as human captains + NPCs in the other seats | 30–60 Tides per run | Experience: confusing rules or Dispatches, boring Tides, unfair moments, exploits, dominant strategies, whether choices feel meaningful |
| **3. Human playtests** | Real people | Weeks, in real time | Fun, social dynamics, real boredom and attachment (the friends playtest, M7) |

Layers 1 and 2 are cheap and fast, so most problems should be found and fixed there.

### Agent personas

Each agent plays one captain with a persona, so the run covers different playstyles:

| Persona | Plays like | Tests |
|---------|-----------|-------|
| **The Newcomer** | Skims, follows the tutorial and Ledger goals, makes beginner mistakes | Onboarding, clarity, whether early mistakes are recoverable |
| **The Busy Professional** | Spends only a "2-minute" look per Tide, relies on standing orders | Whether automation and the Dispatch carry a light player |
| **The Optimizer** | Min-maxes the economy, reads every number | Dominant strategies, balance |
| **The Diplomat** | Builds alliances with NPCs and other agents, trades intel, sometimes lies | Factions, treaties, Opinion, forged intel |
| **The Warmonger** | Builds fleets, raids, tries to eliminate rivals | Combat balance, elimination and respawn, NPC defence |
| **The Exploit Hunter** | Deliberately tries to break things: edge cases, respawn farming, market manipulation | Exploits and rule holes |

### Rules for agent players

- Agents use **only the Player Text Interface** (see [13](13-technical-design.md) 13.7). They see exactly what a human would see: their own Dispatch and the fogged map, nothing hidden.
- Each agent is a **separate player**, with its own information. Agents can message each other and the NPCs through in-game mail only.
- After every Tide, each agent writes a short **journal entry**:
  - what it did and why,
  - what was confusing or unclear,
  - what felt good or bad, and what was boring,
  - anything that looked broken or unfair.

### The loop

1. **Set up:** choose the seed, the config version, the agent personas and the number of Tides. Use the same seed as the previous run when comparing changes.
2. **Run:** advance Tide by Tide. Each Tide, every agent reads its Dispatch, submits orders and writes its journal. NPCs plan as normal.
3. **Report:** produce a **Playtest Report**, which contains:
   - the metrics (economy, food, gold, battles, trades, eliminations),
   - a summary of the journals,
   - a ranked list of issues: critical / important / minor,
   - highlights: moments that worked.
4. **Adjust:** propose concrete changes: balance numbers in the data files, rule changes in this GDD, or UI and Dispatch wording. Small balance changes can be applied directly. Rule changes are reviewed with the designer (you) first.
5. **Re-run:** run again with the same seed, or fork the earlier run from the Tide where a problem appeared, and **compare** against the previous run. Record the result in the balance changelog.

### What each run checks

- Does every persona have a **meaningful decision** on most Tides?
- Does anyone get **stuck**: starving, broke, or unable to build a first ship?
- Do players **need each other**, i.e. are trading and factions actually happening?
- Is there a **dominant strategy** that every Optimizer converges on?
- Do **NPCs** feel alive and reasonable? Are they too strong or too weak?
- Is the **Dispatch** clear about what happened and why?
- Did the **Exploit Hunter** break anything?
- **Pacing:** how many Tides until a first ship, first trade, first faction, first battle?

### Limits of agent playtesting

AI agents are not humans. They read every rule, never get impatient in the same way, and aren't socially messy. They're very good at finding **broken rules, unclear information, balance problems and exploits**. They're weaker judges of real **fun, boredom over weeks, and social drama**. That's why the friends playtest (M7) still comes before launch.

## 14.5 How we'll know it's working

These are simple health signals, not business KPIs. They can be read from the database, so no analytics service is needed.

| Signal | Healthy looks like |
|--------|-------------------|
| Humans who act on most Tides | Most active players act ≥ 5 of 7 days |
| Session length | About 5–20 minutes. Longer means the UI is too slow, shorter may mean too little to do. |
| Humans in a faction (human- or NPC-led) by their second week | Most of them |
| Human ↔ NPC interaction | Humans trade with, ally with and fight NPCs regularly, rather than ignoring them |
| Human ↔ human interaction | Grows as the population grows. Humans start preferring each other over NPCs. |
| Wars and treaties | Some conflict every few weeks, without constant war |
| Forged intel | Used occasionally, by humans and Schemer NPCs |
| Eliminated players who respawn | Most of them. If many eliminated players quit instead, respawn is too weak or elimination too easy. |
| Stories | Players tell each other (and the Chronicle) about what happened |

## 14.6 Key risks

| Risk | Impact | Mitigation |
|------|--------|-----------|
| **NPCs feel dumb or lifeless** | The world feels empty even with NPCs | Distinct archetypes and traits, Opinion and memory, readable canned messages, an NPC inspector for tuning. Iterate on NPCs before anything else. |
| **NPCs too strong** | Humans get bullied by bots | Vigor scaling, NPCs never cheat, NPCs avoid targeting players under Harbor Charter, tuning in NPC-only sim worlds |
| **Daily pace feels too slow** | People drift away | A rich Dispatch, several parallel activities, NPC events and messages to react to, social drama |
| **Too complex for a casual hobby audience** | People bounce in the first week | Progressive disclosure, strong defaults, automation, a good tutorial |
| **Runaway faction** (human or NPC) | The world stagnates | Overextension, Deep pressure, Revolts, Ages with rule changes, new frontiers |
| **Economy drifts** | Prices become meaningless | Gold sinks, Mainland Company bands, NPC-only simulation runs |
| **Mistakes in the permanent world** | A bad bug can't be escaped by starting over | A throwaway playtest world first, deterministic replay and rollback, changes announced in advance |
| **Developer time / burnout** | The project stalls | Keep the stack simple, ship the MVP small, cut features freely |
| **Over-tuning to AI players** | The game becomes balanced for agents, not people | Treat agent results as a filter for broken things, not as proof of fun. Confirm with the friends playtest (M7). |
