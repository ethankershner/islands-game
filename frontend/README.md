# Tidewatch web client (M5)

TypeScript + React, with a Canvas 2D hex chart. It talks only to the HTTP API in
`backend/src/tidewatch/server/app.py`, which applies fog of war on the server.

## Play locally

```
cd backend
uv run tidewatch --world ../worlds/dev new-world --seed 1 --players 1 --npcs 30
cd ../frontend && npm install && npm run build
cd ../backend && uv run tidewatch --world ../worlds/dev serve --dev
```

Open http://127.0.0.1:8000. With `--dev`, a **Turn the Tide** button resolves a Tide.

For client development, run `npm run dev` (Vite on :5173, proxying `/api` to :8000).

## What works

- Pick a captain (local play, no accounts yet).
- **Chart:** pan, wheel or pinch zoom, tap to select. Shows your islands, rivals' colours, Free Ports, your fleets, planned courses, and sightings, which fade with age (solid = Full report, ring = Sighting, dashed "?" = Glimpse).
- **Island:** stats, storage and buildings; build, upgrade, Upgrade Hall, lay a keel, deposit and withdraw.
- **Fleets:** set a course by tapping the chart (an islet you can't dock at gets the sea beside it), hold, and load or unload at home.
- **The Exchange:** prices at ports; tap a good to post a sell or buy order, and see what you hold there and your open orders.
- **Orders** (pending, with cancel), the **Dispatch** (with a first-week checklist and faction invitations you can accept), the **Intel Ledger**, and **Messages**.
- A phone layout (chart over a bottom panel) and light and dark themes.

## Not yet

- Factions, diplomacy and treaties, war orders (raid, patrol), and intel share and forge.
- Generated API types (OpenAPI to TypeScript).
- PixiJS, the PWA, and push notifications.
