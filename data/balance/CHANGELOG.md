# Balance changelog

Every change to the balance files gets an entry naming the run that motivated it
(docs/13-technical-design.md 13.7). Simulation reports live in `playtests/sims/`.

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
