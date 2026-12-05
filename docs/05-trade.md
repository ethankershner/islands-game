# 05 · Trade

**Principle:** markets **match** buyers and sellers automatically, but **goods only move on player ships** (concept board: "Market mechanics help to automate trade, but still need to be fulfilled by player-owned vessels").

## Seeing goods move (built)

- **Your own fleets** show their hold on the fleet card, with Load and Unload.
- **A Full sighting** (same hex) reads an enemy's hold: which goods and how many. Weaker
  sightings show only the number of ships.
- **The observer** (dev) sees every hold. The Fleets tab lists the **trade under way**, biggest
  cargo first. Each entry says in words what the fleet is doing: an NPC's trade run ("bound for
  the Free Port of Kelcairn to sell 150 stone and buy 20 tools", "homeward with 28 planks"), a
  freight contract ("hauling 40 iron for Edda Pell to Wreney: 5 gold on delivery by Tide 31"),
  or a plain course. Each also shows a hold bar. The **Trade chart view** draws each voyage as a
  dashed line, in its power's colour, to where it's bound, and puts a crate on laden ships.

## 5.1 The Exchange

The Exchange is one world-wide order book, split by **port**. Every order names the port where the goods change hands.

### Ports that can host orders
- Any player island with a **Harbor + Market**. The owner can restrict who may trade there: everyone / non-hostile / faction only.
- Every **Free Port**.

### Order types

| Order | Description |
|-------|-------------|
| **Sell (limit)** | "Sell 100 Iron at Port X, min 14g each." The goods must be in your storage at Port X, or in the hold of one of your fleets docked there, and are held in escrow. |
| **Buy (limit)** | "Buy 100 Iron at Port X, max 16g each." The gold is held in escrow from the bank account. The buyer needs storage at Port X: their own island, a faction island with access, or rented Free Port storage. |
| **Market** | Fill at the best available price, up to a cap set by the player. |
| **Standing** | Repeats every Tide until cancelled, for example "buy up to 50 Food/Tide at ≤ 3g". *(Not built yet: limit orders rest for 10 Tides instead.)* |

### Clearing
- At Tide phase 7, each port's book is cleared using **price-time priority**. The trade price is the earlier (resting) order's price.
- Goods transfer **within the port**. Moving them anywhere else needs a ship.
- **Fees:** 3% of trade value, paid by the seller. Halved for trades between members of the same faction (built). The Company faction pays 1.5% on all trades (see [08](08-factions-and-diplomacy.md)).

### Restrictions
- **No trades between factions at war** (built). Orders from players at war cannot match, nor at a port whose owner is at war with either party. Both orders keep resting for someone else.
- **A blockaded harbour moves no goods** (built). While a blockade holds, nobody loads or unloads at the island except the blockaders' own side, and its Exchange is shut. A siege cuts the island's trade, not only its food.
- Players with high **Infamy** are refused at Free Ports.
- **Price visibility:** every player sees prices at every port that is within detection of one of their observers, or within 10 hexes of one of their islands, plus all Free Ports. Prices elsewhere show as last-known, with a timestamp. This makes trade intel valuable.

## 5.2 Freight contracts

Freight contracts let haulers make money by moving other people's goods. They create a trader role for players who don't produce much themselves.

| Field | Description |
|-------|-------------|
| Cargo | Type and quantity, held in escrow at the origin port |
| Origin → Destination | Two ports |
| Reward | Gold paid on delivery, escrowed by the poster |
| Collateral | Gold the hauler must post. It is forfeited to the poster if the cargo is lost or late. |
| Deadline | Number of Tides |
| Visibility | Public / non-hostile / faction / a specific player |

Flow: post → a hauler accepts (escrow locks) → the hauler's ship loads at the origin → delivers by the deadline → reward and collateral are released to the hauler. If the cargo is captured or sunk, the poster receives the collateral. Collateral defaults to 100% of the cargo's reference value, and the poster can lower it.

- Hauling a faction-mate's freight gives **+FP** to the hauler (see [08](08-factions-and-diplomacy.md)).
- **Escort contracts** use the same mechanism, with a fleet escorting a named fleet to its destination. The escort is paid on safe arrival.

## 5.3 The Mainland Company (NPC trader)

This NPC provides price floors and ceilings and a safety valve for basic goods. It is present only at Free Ports.

- **Sells** raw goods and planks and canvas at **150% of base value**, limited to 200 units per good per port per Tide.
- **Refined and military goods are scarce** (`market.yaml` `scarce`): iron at 200% (15 a Tide per port), tools at 200% (8), arms at 200% (6) and cannon at 250% (2). The captains who make them are the market; the Company is the last resort.
- **Buys** every good at **60% of base value**, limited to 200 units per good per port per Tide.
- **Spice:** the Company buys Spice at **90%** of base value with no volume cap. This makes Spice the main source of new gold in the economy and a strategic resource.
- Its prices drift ±10% per Tide based on how much players have bought or sold there.

Design intent: the Company keeps new players from being totally stuck, and caps extreme price gouging. It is always a worse deal than a fair player trade.

**Why scarce goods (trade assessment, `playtests/sims/trade-assessment-2026-12-05.md`):** when the Company sold everything at 150%, it was 96-98% of all trade. Every island bought its tools there and sold its ore there, so no captain needed another, and nobody built a smelter or a workshop.

### NPC merchants make markets (built)

NPC merchants trade with captains first and fall back on the Company:

- **Offers rest.** At the Free Port an NPC offers its surplus at about base value (105%) and leaves the offer resting when it sails home, so captains who come later can buy. Each visit it's still unsold, the ask drops 10%, until the Company takes it at 60%.
- **Bids climb.** For what it wants it bids a little under base value (95%), and raises the bid 25% each Tide it waits at the port and each visit it's still short, up to the Company's price. A visit ends with the goods: from a captain if one offers them, otherwise from the Company.
- **They pick their market.** A merchant sails to the nearest Free Port, unless one up to 8 hexes farther has captains bidding for its cargo, offering what it wants, or holding goods it left there.
- **Specialists.** An ore island builds a mine and a smelter first. A Hall L1 island has room for one more refinery, so it specialises: **warlords and corsairs cast cannon** (a Foundry), and **everyone else makes tools** (a Workshop). Each buys what the other makes. A full island clears a low-value building for it, and keeps its last free plot for it until it can pay (unless it's at war without a Barracks). It buys the timber, planks and iron those need. What its refineries make is for sale above a small reserve. Wartime demolitions take the iron chain last.
- **Loading.** A merchant loads the most valuable surplus first, so tools and cannon don't get left at home behind a hold full of stone. It bids for half again over what its current project lacks, so the next project doesn't wait a whole voyage.

## 5.4 Black markets

- **Smuggler's Coves** (see [03](03-world-and-the-storm.md)) host their own Exchange node, open to anyone who has found them.
- **Stolen goods:** goods taken by plunder carry a *"stolen"* tag for 10 Tides. Stolen goods cannot be sold at Free Ports or at the ports of factions that are at war with the original owner. They can always be sold at Smuggler's Coves, where the Cove fence also buys at 70% of base value.

## 5.5 Direct transfers

Players can give goods to each other only when **both have ships or storage at the same port**. It takes 1 Tide. There is no remote teleporting of goods, ever. Gold can be transferred remotely through the Bank.

## 5.6 Trade within factions

- Exchange fees are halved within a faction.
- **Faction warehouses:** a faction may designate warehouses at member islands that all members with the right rank can deposit to and withdraw from (see [08](08-factions-and-diplomacy.md)).
- The Commonwealth faction type pools storage between all member islands that have Harbors **at the same port cluster** (within 3 hexes of each other), without needing ships for those short hops.
