# Tidewatch backend

Python 3.13 backend: game rules, the Tide Engine, world generation and the command-line
world runner. The design lives in [`../docs/`](../docs/README.md). Balance numbers live in
[`../data/balance/`](../data/balance/).

Status: **M4 – factions and diplomacy.** The game now covers:
- **Islands, ships and economy:** production, population, construction, fleets and cargo; Free Ports, the Exchange, the Mainland Company, the Bank and freight.
- **Conflict:** sea battles, raids, blockades, occupation, colonization, elimination and respawn.
- **Factions:** Kingdoms and Commonwealths with taxes, Faction Points, Monarchs and votes.
- **Diplomacy** between factions and independent captains: war, peace, treaties (non-aggression, alliance, tribute, protection) and Infamy.
- **NPC Captains:** Traders, Builders, Warlords, Corsairs and Diplomats, organised in NPC factions, with Opinion and canned messages.

Not built yet: fog of war and intel, the Company and Brotherhood factions, Wonders, a server and a database.

## Setup

```powershell
cd backend
uv sync
```

## Running a local world

```powershell
uv run tidewatch --world ../worlds/test new-world --seed 42 --players 3 --npcs 40
uv run tidewatch --world ../worlds/test advance 10 --bots
uv run tidewatch --world ../worlds/test status
uv run tidewatch --world ../worlds/test dispatch 91
uv run tidewatch --world ../worlds/test view 91
uv run tidewatch --world ../worlds/test orders 91 my_orders.json --dry-run
```

- NPC Captains always plan their own orders before each Tide. `--bots` also lets the
  scripted test players submit orders.
- `view` prints what a player can see, as JSON. Add `--all-islands` for the island list.
- `captains --player ID` lists every captain's public info, nearest first: islands, wars and protection.
- `market PORT` shows prices, the Mainland Company's rates and the order book at a port.
- `factions`, `faction ID`, `treaties --player ID`: factions, members, wars, allies, proposals and treaties.
- `messages ID` and `send FROM TO text...`: messages between captains. Messages are instant.
- `orders` takes a JSON file with one order or a list of orders. See
  `src/tidewatch/rules/orders.py` for every order type (build, move, load, Exchange orders,
  Bank, freight...).

A world directory holds `world.json` (the current state), `snapshots/` (the state before each
Tide) and `dispatches/` (each player's report per Tide, as `.txt` and `.json`).

## Simulations

```powershell
uv run tidewatch sim --seed 42 --tides 200 --npcs 40
```

This runs a headless NPC-only world and writes `metrics.csv`, `report.md` and the final
`world.json` to `../playtests/sims/seed42-t200/`. The report covers growth, gold flows, trade,
prices and how the NPCs end up. Balance changes and the runs behind them are logged in
`../data/balance/CHANGELOG.md`.

## Checks

```powershell
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run pyright
```

The tests include a 100-Tide run and a determinism check. That check runs the same world in
two separate processes with different `PYTHONHASHSEED` values, and requires byte-identical
snapshots.

## Determinism rules

- Every quantity is an integer. Goods and gold are fixed-point thousandths (`tidewatch.fixed`).
- Every random draw comes from `tidewatch.rng.Rng`, keyed by its purpose. Never use `random`.
- Never iterate over a `set` without sorting it first. Iterate dicts by sorted id.
