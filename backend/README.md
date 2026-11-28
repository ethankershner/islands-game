# Tidewatch backend

Python 3.13 backend: game rules, the Tide Engine, world generation and the command-line
world runner. The design lives in [`../docs/`](../docs/README.md). Balance numbers live in
[`../data/balance/`](../data/balance/).

Status: **M1 – engine skeleton.** Islands, production, population, construction, ships,
fleet movement, cargo and a text Dispatch. There is no trade, combat, factions, fog of war,
NPC Captains, server or database yet.

## Setup

```powershell
cd backend
uv sync
```

## Running a local world

```powershell
uv run tidewatch --world ../worlds/test new-world --seed 42 --players 3
uv run tidewatch --world ../worlds/test advance 10 --bots
uv run tidewatch --world ../worlds/test status
uv run tidewatch --world ../worlds/test dispatch 91
uv run tidewatch --world ../worlds/test view 91
uv run tidewatch --world ../worlds/test orders 91 my_orders.json --dry-run
```

- `--bots` lets the scripted test players submit orders before each Tide.
- `view` prints what a player can see, as JSON. Add `--all-islands` for the island list.
- `orders` takes a JSON file with one order or a list of orders. See
  `src/tidewatch/rules/orders.py` for the M1 order types.

A world directory holds `world.json` (the current state), `snapshots/` (the state before each
Tide) and `dispatches/` (each player's report per Tide, as `.txt` and `.json`).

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
