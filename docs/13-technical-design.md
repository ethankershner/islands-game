# 13 · Technical Design

This is a **free, non-commercial hobby project**. The technical design aims for something **one or two developers can build, run cheaply and keep alive**, and that works for 5 players and for a few hundred. These are recommendations. Substitute equivalents freely, but keep the **constraints**: determinism, server authority, and the same rules for NPCs and humans.

## 13.1 Architecture overview

```
  Browser / PWA  ──HTTPS──►  ┌───────────────────────────────┐
  (TypeScript:      ◄─WS──── │  Game Server (Python, one     │
   React + PixiJS)           │  process)                     │
                             │   • API (REST + WebSocket)    │
                             │   • Tide scheduler            │
                             │   • Tide Engine (in-process)  │
                             │   • NPC Captain AI            │
                             └──────────────┬────────────────┘
                                            │
                              ┌─────────────▼────────────┐
                              │ Database                 │
                              │ (SQLite to start,        │
                              │  PostgreSQL if needed)   │
                              └─────────────┬────────────┘
                                            │
                              ┌─────────────▼────────────┐
                              │ Snapshots on disk        │
                              │ (one file per Tide,      │
                              │  backed up off-site)     │
                              └──────────────────────────┘
```

- **One server process** handles everything. A single small VPS (a few dollars a month) is plenty for hundreds of captains.
- The Tide Engine runs **inside the server process** on a schedule. The API goes read-only while it runs.
- No Redis, no message queues, no microservices. Add them only if a real need appears.

### Language split: Python backend, TypeScript frontend

**Decision** (see [15](15-open-questions.md)): the **backend is Python** and the **frontend is TypeScript**.

Why Python for the backend:
- **Simulation and analysis.** Batch NPC-only worlds, parameter sweeps, and charts of playtest runs (pandas or polars, plotting, Jupyter) are central to the local playtest loop ([14](14-scope-roadmap.md) 14.4), and Python is the best ecosystem for that.
- **Readability** for the project owner.
- **Speed is enough.** A Tide for 300 captains in plain Python is expected to take seconds to tens of seconds.

**The game rules live in Python only.** There is one `rules` package (costs, formulas, validation), used by:
- the Tide Engine (resolution),
- the API (order validation and outcome previews),
- the NPC AI (so NPCs plan with the same rules),
- the CLI (the Player Text Interface for agent playtests).

**The browser never re-implements rules.** It is a pure view:
- **Previews come from the server:** the client sends a draft order to `POST /orders/preview` and shows the projected result (arrival Tide, costs, upkeep impact, battle odds from known intel). In a daily game, the round trip is unnoticeable.
- **Shared types are generated:** Pydantic models produce the OpenAPI schema, and `openapi-typescript` generates the client's TypeScript types from it. Data shapes are defined once, in Python.

### Suggested stack

| Piece | Choice |
|-------|--------|
| Backend language | Python 3.13 |
| Packaging and tooling | `uv` (dependencies and environments), `ruff` (lint and format), `pyright` (type checking) |
| API + WebSocket | FastAPI, with Pydantic v2 models for orders, views and the OpenAPI schema |
| Database | **SQLite** at first (a single file, trivial backups, fast enough for this scale), via SQLAlchemy 2.0 with Alembic migrations. Move to PostgreSQL only if concurrency becomes a problem. Keep a `world_id` column so that test worlds can live alongside the real one. |
| Tests | pytest, plus Hypothesis property tests (e.g. "gold is only created or destroyed by known sources", "replaying a Tide gives identical output") |
| Analysis | polars or pandas, matplotlib, Jupyter notebooks for playtest reports |
| Frontend | TypeScript, React, PixiJS (hex map), Vite, PWA service worker for Web Push |
| Client types | Generated from the backend's OpenAPI schema with `openapi-typescript` |
| Hosting | A single VPS or small container host. Daily off-site backups of the database and snapshots. |

**Status (M5):**
- The API is built with FastAPI (`tidewatch serve`).
- The first client uses React and **Canvas 2D** rather than PixiJS. Canvas 2D is enough for a 2,400-hex chart, and PixiJS can come later if needed.
- Client types are hand-written in `frontend/src/api.ts` until OpenAPI generation is set up.
- **Art direction:** an old computer's sea chart (style "D", chosen by the designer from four mockups): sepia parchment, ink outlines, square corners, the VT323 pixel font and dithered pixel art. Original art, drawn from code with no image assets: sprites are character grids (`frontend/src/pixel.ts`), the chart is one pre-rendered raster (`chartRaster.ts`), and the island view is a 192×120 pixel scene (`IslandScene.tsx`). Island outlines come from a seeded shape field (`shapes.ts`: round, long, crescent, twin, arms, cove, sometimes with a satellite islet) scaled by size, so each island looks the same on the chart and in the island view. The rules have five island sizes, islet to huge.
- **Focus on home:** the client opens on the player's island (an SVG scene with one plot per building slot), not the world map. The sea chart opens on home waters, and only **charted waters** are drawn; the rest is blank parchment. The server keeps each human captain's charted hexes (`rules/charting.py`, radii in `intel.yaml` `charting`) and `/api/map?player=` returns only those islands. Charting is presentation only: it never hides a sighting.
- **Chart views and profiles:** the chart has Political, Intel and Trade views over the same raster. The server supplies only public or own data: `/api/map?player=` adds each charted island's `party` and the powers on the chart with their relation to the viewer; `/api/captains/{id}` is a public profile (`rules/profiles.py`: holdings, faction, wars, Chronicle, bio, and achievements derived from the public record, so they need no storage); `PUT /api/players/{id}/bio`; `/api/players/{id}/sight` lists the captain's own lookouts (fleets, islands, Watchtowers) and ranges; `/api/players/{id}/prices?resource=` is one good's prices at every charted Exchange.
- **Watched simulation (dev only):** the client's observer mode turns the Tide on a timer (`POST /api/dev/advance?archive=false&bots=true`; `store.advance(archive=False)` skips snapshots and Dispatch files) and reads a god's-eye summary (`rules/observer.py`: per-power islands, people, gold, ships and warships; wars; Chronicle; average Company prices and volume) plus every fleet. It exists for tuning by eye, alongside the headless `tidewatch sim` reports. A Tide takes about 30 ms to resolve on a 120-island world, so 10 Tides a second is comfortable.

### Repository layout

```
backend/                 Python project (uv), one package: tidewatch
  src/tidewatch/
    rules/               game rules and formulas (pure, no I/O)
    engine/              Tide Engine (phases 0–14), Dispatch, world storage
    worldgen.py          world generation
    bots/                scripted test players (M1); NPC Captain AI later (npc/)
    server/              FastAPI app: API, WebSocket, Tide scheduler (later)
    cli.py               world runner + Player Text Interface (agent playtests)
    analysis/            report generation (later; notebooks live alongside)
  tests/
data/balance/            versioned balance files (YAML)
frontend/                TypeScript web client
playtests/               run records (run-NNN/)
docs/                    this GDD
```

The `rules` package has **no I/O and no database access**: it takes state in and returns results. This keeps it fast to test, and the same functions serve the engine, previews and NPC planning.

## 13.2 Core data model (sketch)

```
World(id, name, seed, seats, tide_time, tide_number, age_number, age_event, status)
Hex(world_id, q, r, terrain, reach_id, storm:boolean)
Reach(id, world_id, index, revealed_at_tide, seed)
Island(id, world_id, q, r, name, size, fertility, fish_richness, harbor_quality,
       terrain, owner_player_id?, owner_faction_id?, npc_type?, is_home,
       pop, happiness, treasury_gold, status_flags, founded_tide)
Deposit(island_id, resource, richness)
Building(id, island_id, type, level, workers_assigned, under_construction_until?)
Storage(island_id, resource, qty, warehouse_qty)
Player(id, account_id?, world_id, name, is_npc, faction_id?, infamy, fp, intel_rep_*,
       state[active|idle|vacation|abandoned|reclaimed|eliminated|departed],
       protected_until_tide, last_active_tide, vacation_days_used, last_respawn_tide?)
NpcProfile(player_id, archetype, traits_json, memory_json)       // NPC Captains only
Opinion(npc_player_id, subject_type, subject_id, value)           // −100..+100
Faction(id, world_id, type, name, banner, capital_island_id, treasury_account_id,
        tax_rate, goods_levy, charter_text, settings_json)
Office(id, faction_id, name, permissions_bitmask, holder_player_id?)
Share(faction_id, player_id, qty)                       // Company
Proposal(id, faction_id, kind, payload_json, opens_tide, closes_tide, status)
Vote(proposal_id, player_id, choice, weight)
Fleet(id, owner_player_id | owner_faction_id, commander_player_id, q, r,
      sub_pos, stance, mission_json, route_json, conditions_json, docked_island_id?)
Ship(id, fleet_id, class, hull, crew, veterancy, damage_flags, cargo_json,
     marines, colonists, built_tide, name)
Order(id, player_id, target_type, target_id, kind, payload_json, created_at,
      effective_tide, status)
ExchangeOrder(id, port_island_id, player_id, side, resource, qty, price_limit,
              standing:boolean, escrow_ref, status)
FreightContract(id, poster_id, hauler_id?, cargo_json, origin, dest, reward,
                collateral, deadline_tide, visibility, status)
BankAccount(id, owner_type, owner_id, balance)
LedgerEntry(id, account_id, tide, amount, kind, ref)    // double-entry, immutable
Relation(world_id, party_a, party_b, state, since_tide)
Treaty(id, world_id, parties[], clauses_json, signed_tide, status)
IntelReport(id, holder_player_id, tide, q, r, fidelity, contents_json,
            provenance[own|allied|received], source_player_id?, is_forged,
            original_report_id?, checked_result?)
BattleReport(id, world_id, tide, q, r, participants_json, rounds_json, outcome_json)
DeepThreat(faction_or_player_id, threat, omen_json?)
ChronicleEntry(id, world_id, tide, kind, payload_json, annotations[])
Dispatch(player_id, tide, items_json)
Message(id, from_player_id, to_type, to_id, body, template_id?, sent_at)
```

**Notes:**
- **NPC Captains are ordinary `Player` rows** with `is_npc = true` and no account. They own islands, fleets and bank accounts exactly like humans.
- `is_forged` is **server-only**. It is never sent to clients. Clients see only `provenance`.
- All gold movements go through `LedgerEntry` (double-entry) so that they can be audited and to prevent duplication exploits.

## 13.3 Tide Engine

### Determinism
- **RNG:** use a counter-based PRNG (e.g. SplitMix64 seeded from `hash(world_seed, tide_number, phase, entity_id, purpose)`). Every random draw is reproducible regardless of processing order. NPC decisions use the same RNG.
- **Ordering:** iterate entities in sorted ID order. Use fixed-point integers (e.g. ×1000) for game quantities to avoid floating-point drift.
- **Replay:** given snapshot(T) + orders(T) → snapshot(T+1) must be identical. This makes possible: bug investigation, rollback after a bug or exploit, simulation testing, and "what-if" tooling.
- **Python-specific rules:**
  - **Never iterate over a `set`, or a `dict` built from one, without sorting first.** Python randomizes string hashing per process (`PYTHONHASHSEED`), so set order can differ between runs.
  - **Don't use the `random` module for game logic.** Use the project's own keyed PRNG, so that results don't depend on the order of calls or the Python version.
  - **No floats in game state.** Use `int` fixed-point everywhere. Convert to decimals only for display.
  - A CI test runs the same Tide twice in separate processes (with different hash seeds) and checks that the snapshots are byte-identical.

### Process
1. **NPC planning (before lock):** shortly before Tide time, the NPC AI runs for every NPC Captain and submits its orders through the normal order API (see [10](10-npcs-and-threats.md) 10.0).
2. At Tide time: set the world to `RESOLVING`. The API rejects order changes.
3. Load the state into memory (a few MB to tens of MB at this scale).
4. Run phases 0–14 ([02](02-time-and-the-tide.md)).
5. Write the results in one database transaction.
6. Save the snapshot file. Generate the Dispatch and notifications.
7. Set the world back to `OPEN`.

**Performance target:** under **2 minutes** for 300 captains (human + NPC), about 3,000 ships and 800 islands, on a small VPS. Detection is the hot loop, so use a spatial hash grid by hex bucket. If it ever gets slow, move just that loop to NumPy.

**Simulation speed matters more than production speed.** The playtest loop runs hundreds of Tides per experiment, so profile the engine in simulation mode early.

**If it ever grows large:** the phases that are local (movement, detection, combat, production) can later be split up by map region and run in parallel. Don't build this until it's needed.

### Failure handling
If the Tide fails, roll back to snapshot(T), log the error, notify the admin, and keep the world closed. Players see "The Tide is delayed". See [02](02-time-and-the-tide.md) 2.5.

## 13.4 Order validation

- The API validates every order **at submission time** (ownership, resources available *now*, legal targets) and returns projected outcomes. The same preview is available before submission through `POST /orders/preview`.
- The Tide Engine **re-validates at resolution**, because conditions may have changed. An invalid order fails gracefully with a reason in the Dispatch.
- Order conflicts, such as two orders spending the same goods, resolve in **submission order** per player.
- **NPC orders go through exactly the same validation.**

## 13.5 Fair play (lightweight)

- **Server-authoritative.** The client is a view. Fog of war is applied server-side, and no hidden information is ever sent to the client.
- **One account per person** is a community rule, not a technical fortress. Sign-up is by email, or by invitation while the community is small. The admin can review suspicious one-way resource flows using the ledger.
- **Rate limits** on the API.
- **Collusion** (factions, alliances) is legitimate gameplay.

## 13.6 Chat and moderation

- Channels: world, Reach, faction, alliance, direct, trade.
- Report and mute. The admin can delete messages and ban accounts.
- A small community is expected to self-moderate. Keep the tools simple.

## 13.7 Tooling

- **Admin page:** world status, player lookup, ledger audit, rollback to a snapshot, broadcast message, Storm override, NPC inspector (see an NPC's last decision scores and why it chose what it did).
- **Simulation harness:** headless worlds run at accelerated Tide speed, **populated entirely by NPC Captains**. Used for balance testing and for tuning the NPC AI. Because NPCs are also the testing bots, this is built once. **Required before the first playtest.**
- **Agent playtest harness:** the tooling for the local playtest loop, where AI agents (Claude) play as human captains (see [14](14-scope-roadmap.md) 14.4). It has four parts:
  - **Local world runner:** a command that creates a world from a seed and a config version, and advances Tides **on demand** ("advance 1 Tide", "advance to Tide 40") instead of on a clock.
  - **Player Text Interface:** a CLI and JSON API that shows **exactly what a human player would see**, and nothing more. That means the Dispatch, the fogged map, island, fleet, market, faction and message views. Orders go through the same API as the web client. This keeps agent players honest: no peeking at hidden state. It also doubles as a debugging and accessibility interface.
  - **Snapshots and branching:** save a world at any Tide and **fork** it, so the same situation can be replayed with different settings (A/B tests).
  - **Run records:** each run is saved as `playtests/run-NNN/` with its seed, config version, each agent's journal, metrics, and the final report.
- **Balance data:** all balance tables in this GDD live in versioned data files (JSON/YAML) loaded by the engine, so they can be tuned without code changes. Every change gets an entry in a **balance changelog** that says which playtest run motivated it.
- **Analysis package:** notebooks and scripts that read run records and simulation output and produce the charts and tables in Playtest Reports, such as gold supply, food balance and prices over time, and per-persona timelines.
- **Lightweight analytics:** see [14](14-scope-roadmap.md).

## 13.8 Security and privacy

- Simple auth (email magic link or OAuth). Store as little personal data as possible (an email and a display name).
- Let players delete their account and data on request.
- No payments, so no payment data.
