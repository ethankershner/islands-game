# Tidewatch web client (M5)

TypeScript + React. The look is an old computer's sea chart: sepia parchment, ink rules, square corners, the VT323 pixel font, and pixel art for the island view and the sea chart (Canvas 2D, ordered dithering), all drawn from code. It talks only to the HTTP API in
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
- **Your island** (the opening view): a 192×120 pixel scene scaled up, the island drawn large, with the Governor's Hall in the middle and a plot for every building slot. Tap the Hall to upgrade it, a building to see what it does and upgrade it, a building site to see how long is left, or a free plot to pick a building from illustrated cards. Ships in harbour sit at the jetty; tap one to give it orders.
- **Sea chart:** opens on your home waters. Only charted waters are drawn; the rest is parchment until a fleet sails there (Free Ports are on every chart). **Home waters** and **All I know** frame the chart. Pan, wheel or pinch zoom, tap to select. The known world is painted once into a pixel raster (`chartRaster.ts`). Islands come in five sizes (islet to huge) and many shapes (round, long, crescent, twin, arms, cove, some with a satellite islet; `shapes.ts`), seeded by island id, so each looks the same on the chart and in the island view. Shows trees and towns, rivals' flags, Free Ports with lighthouses, your ships (gold pennants), planned courses as dotted trails ending in an X, and sightings: dark ships for Full and Sighting reports, a fog puff with "?" for a Glimpse, fading with age. The hex grid appears only while you choose where to sail.
- **Island panel:** stats, storehouse and deposits; lay a keel, and move gold between the island treasury and your Bank.
- **Fleets:** set a course by tapping the chart (an islet you can't dock at gets the sea beside it), hold, and load or unload at home.
- **The Exchange:** prices at ports; tap a good to post a sell or buy order, and see what you hold there and your open orders.
- **Chart views** (top right of the chart), each with its own panel tab:
  - **Political:** each power's territorial waters (reach grows with island size), washed in its colour with a border; your own in gold, rivals at war edged in red. A legend, and a **Powers** tab listing the powers on your chart and every captain by islands held. Tap a held island to open its captain's profile.
  - **Captain profiles:** public facts only (islands, towns, best Hall, faction and members, wars, intel reputation, Chronicle entries), achievements as pixel badges (locked ones greyed), a bio you can edit on your own profile, and **Write a letter**.
  - **Intel:** charted waters no lookout of yours watches now are fogged, with a dashed red edge where your sight ends; sightings show their age. The Intel tab lists your lookouts and their ranges above the Ledger.
  - **Trade:** a coin over every Exchange, with the chosen good's prices on the chart. The **Trade** tab ranks every known Exchange for that good (best place to sell and to buy underlined), opens the Exchange you pick to post or cancel orders, and lists your goods in port storage.
- **Orders** (pending, with cancel), the **Dispatch** (with a first-week checklist and faction invitations you can accept), the **Intel Ledger**, and **Messages**.
- A phone layout (island or chart over a bottom panel). One light theme; the font is VT323 from Google Fonts, with a monospace fallback offline. Sprites are character grids in `pixel.ts`.

## Not yet

- Faction actions (join, vote, treaties), war orders (raid, patrol), and intel share and forge from the client.
- Generated API types (OpenAPI to TypeScript).
- Choosing which plot a new building goes on (the server doesn't store plot positions; the scene places buildings by id).
- PixiJS, the PWA, and push notifications.
