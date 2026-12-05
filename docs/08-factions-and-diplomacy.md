# 08 · Factions & Diplomacy

Factions are the social heart of the game (Pillar 3). Each faction type is a **ruleset for governance**, not just a set of stat bonuses.

## Implementation status (M4)

**Built:**
- **Faction types:** Kingdoms and Commonwealths, plus independents.
- **Membership and taxes:** founding, invites, joining, leaving, kicking, taxes, the Commons Dividend.
- **Faction Points:** earned from taxes, battles, defence and colonies, with decay.
- **Leadership:** Kingdom succession, with NPCs stepping aside for humans who have 50+ FP, and Commonwealth proposals and votes.
- **Bonuses:** the faction-type bonuses.
- **Diplomacy:** war and peace between parties.
- **Treaties:** peace, non-aggression, alliance with mutual defence, tribute, and protection contracts. Breaking one costs Infamy.
- **Allies in battle:** allies fight on the same side.
- **Infamy effects:** a 2% extra sale fee at 50 or more, and refusal at Free Ports at 100 or more.
- **The political record (`rules/politics.py`, `/api/politics`):** every decided Commonwealth
  vote with each member's ballot (yes, no, abstained, or silent) and their remark; a
  Monarch's or an independent's decrees (war, peace, treaties, taxes, expulsions, grants);
  a vassal urging the Monarch to war and the Monarch's answer; founding, joining, leaving,
  invitations and successions. The last 600 entries are kept. A faction's votes and calls to
  war are its own business (only its members see them); decrees and membership are public.
  Shown in the Politics view (the observer's Politics tab, and under Powers for a captain).
- **Ballots:** a vote may abstain on the record (`"yes": null`), and votes and proposals may
  carry a remark (`"say"`, up to 140 characters). Proposing a motion already on the table
  seconds it (a yes vote) instead of opening a duplicate.
- **Treasury costs and uses:** administration upkeep of 2 gold per member per Tide, a 1% holding fee above 2,000, a minimal Favor Shop (`favor`: cash in FP for gold, 5 gold per FP, up to 10% of the treasury per Tide), and NPC leaders granting surplus to members in need.

**Not built yet:**
- the Company and Brotherhood faction types,
- Lords and other offices,
- Revolts,
- faction warehouses and faction-owned ships,
- the Favor Shop,
- demilitarized zones, island cession and ship transfer clauses,
- the public "contracts honoured/broken" record,
- Wonders.

**Rules decided while building it:**
- Players and factions are both "parties" in diplomacy.
- Joining a faction ends the treaties you signed as an independent.
- A Commonwealth that doesn't reach 3 members within 10 Tides dissolves and refunds its founder.
- Abstaining and staying silent both leave a ballot out of the count: a vote passes on a share
  of the votes cast.

## 8.1 Common faction structure

| Element | Description |
|---------|-------------|
| **Members** | Players. One faction per player. |
| **Treasury** | A Bank account owned by the faction. It is filled by taxes, donations and plunder shares. |
| **Faction warehouse(s)** | Designated storage on member islands. Members with the right permission can deposit and withdraw. |
| **Faction ships** | Ships paid for from the treasury and assigned to officers to command |
| **Offices** | Named roles with permissions. Each faction type has a different set (see below). |
| **Capital** | A member's island designated as the faction seat. Used for Wonders and the faction warehouse. |
| **Charter text** | A free-text constitution that players write, shown in the faction hall. It has no mechanical effect. |
| **Banner** | Flag and colours, chosen from a library plus a simple editor |

### Permissions (assignable to offices)

Treasury spending · Tax setting · Diplomacy (propose/sign treaties) · Declare war · Invite/kick members · Faction warehouse access · Command faction ships · Manage FP Favor Shop · Start Wonder projects.

### Taxes
- A **tax rate** of 0–40% (maximum depends on the faction type) applies to each member's **commerce gold** and, optionally, to a **goods levy** of 0–20% of raw production. Tax is collected automatically at Tide phase 11 into the treasury, or into the faction warehouse for goods.
- High taxes lower member happiness: −1 island happiness per 4% of tax above 10%.

## 8.2 Faction types

### Kingdom (Monarchy)
*Concept board: "Militaristic, highly centralized/organized, heavy taxation."*

| Rule | Value |
|------|-------|
| Founding | 2,000 gold, 1 founder (becomes Monarch) |
| Governance | The **Monarch** holds all permissions and appoints **Lords** (offices such as Admiral, Treasurer, Chancellor, Governor), delegating permissions to them |
| Decisions | Instant (take effect at the next Tide). No votes. |
| Max tax | 40% |
| Bonuses | Fleet damage +15%, garrison strength +25%, Soldier training time halved |
| Drawbacks | Members' happiness −5 (centralization). Members can start a **Revolt** (see below). |
| Succession | If the Monarch is inactive for 7 Tides, or abdicates, the crown passes to the Lord with the most FP. If there are no Lords, to the member with the most FP. |
| Revolt | If ≥ 40% of members, weighted by FP, sign a petition during one Storm Turning, the Monarch is deposed and the top-FP petitioner is crowned. Alternatively the petitioners may leave together, keeping their islands, and found a new faction at half cost. |

### Company (Corporation)
*Concept board: "Focused on profiteering."*

| Rule | Value |
|------|-------|
| Founding | 1,500 gold, 1 founder. Issues 1,000 **Shares** to the founder. |
| Governance | The **Board** is elected by shareholders (vote weight = shares) every Storm Turning. The Board elects a **Governor-General** (CEO). The Board approves treasury spending over 1,000 gold. |
| Shares | Members earn shares by converting FP (10 FP → 1 share, at a rate the Board can adjust) or by buying them from the treasury at a price the Board sets. Shares can be traded between members. |
| Dividends | The Board can declare dividends from the treasury, paid to shareholders in proportion to shares |
| Max tax | 25% |
| Bonuses | Exchange fees 1.5% on all trades, freight contract rewards +20% (paid by the Mainland Company as a subsidy), +1 Governance capacity per member, Galleon build cost −15% |
| Drawbacks | Fleet damage −10% (not a military culture). Wars cost 10 gold per member per Tide in "war insurance". |

### Commonwealth (Social Democracy)
*Concept board: "Aim for equality among all members, require the most coordination."*

| Rule | Value |
|------|-------|
| Founding | 1,000 gold, **3 founders** minimum |
| Governance | **One member, one vote.** Proposals (tax rate, treasury spend > 500g, war, treaties, officers) are open for 2 Tides and pass with a majority. War and treaty-breaking need 60%. |
| Officers | Elected for 4 Storm Turnings. They can act alone within a budget the members vote on. |
| Equal shares | 50% of tax income is automatically shared equally among all active members each Tide (the "Commons Dividend") |
| Max tax | 35% |
| Bonuses | Production +15% on member islands, pop growth +1%, happiness +10, shared storage across port clusters (see [05](05-trade.md)), building upkeep −25% |
| Drawbacks | Decisions are slow (2-Tide votes). Cannot declare war without a vote. |

### Brotherhood (Pirates)
*Concept board: "At war with all other factions, heavy military bonuses but also harder to establish."*

| Rule | Value |
|------|-------|
| Founding | 1,500 gold, **3 founders**, a **Hideout** (one founder's island, with no Market and not within 6 hexes of a Free Port), and the founders together must have **5 successful plunders or raids** (Notoriety) |
| Diplomacy | **Permanently at war** with all non-Brotherhood factions and independents. Other Brotherhoods: can sign Truces only. |
| Governance | The **Captain** is elected by majority. Any member can call a **Mutiny** vote at any time (1 Tide, majority wins). |
| Loot | A **Code of Articles**: all plunder taken by members is split automatically, with X% (set by vote, default 20%) to the treasury, and the rest to the member who took it |
| Max tax | 10% |
| Bonuses | Plunder +25%, capture chance +20%, marines strength ×1.2, Corsair ship, Hideout islands have −50% signature (harder to find), no Infamy penalties |
| Drawbacks | No Free Ports, no regular Exchange (only Smuggler's Coves, where stolen goods sell at 70%). Members get **no Harbor Charter on respawn** after elimination. Targeted by everyone. |

### Independents
Playing alone is valid, but exposed.

- No taxes and no FP.
- **Protection contracts:** an independent can sign a contract with any faction, paying X gold per Tide. While it is active:
  - attacking the independent counts as an **attack on the protector**. If the attacker isn't already at war with the protector, war is declared automatically and the attacker gains Infamy,
  - the protector gains shared vision of the independent's islands,
  - the protector is not *forced* to defend, but their reputation (shown publicly as "Contracts honoured / broken") updates whenever a protected client is raided and the protector does nothing in response within 5 Tides.

## 8.3 Faction Points (FP)

*Concept board: "Participating in activities that contribute to your faction gain faction points … determine an individual player's control of a faction or can possibly be cashed out for favors."*

### Earning

| Activity | FP |
|----------|----|
| Taxes paid | 1 per 10 gold |
| Goods deposited to the faction warehouse | 1 per 5 base-value gold |
| Freight delivered for a faction-mate / to the faction warehouse | 1 per 100 cargo-hexes |
| Battle participation (vs faction enemies or the Deep) | 1 per 5 enemy hull destroyed. +20 for a win. |
| Defending a faction island | +30 per successful defence |
| Colonizing (in faction territory, or as a faction-voted project) | +100 |
| Intel accepted into the faction intel board | +5 per report that leads to a battle or a successful defence (credited automatically by the server) |
| Wonder contributions | 1 per 5 base-value gold contributed |

### Decay
**−2% per Tide.** Influence comes from *recent* contribution. Inactive kingmakers fade.

### Spending and use

| Use | How |
|-----|-----|
| **Influence** | Kingdom: succession and Revolt weighting. Company: converts to shares. Commonwealth: **no extra voting power** (votes are equal), but FP ≥ 100 is required to stand for office. Brotherhood: FP decides who gets first pick of captured ships. |
| **Favor Shop** | Officers list items that members can buy with FP, paid out of the faction's treasury or warehouse. Examples: "1 Frigate on loan for 10 Tides – 400 FP", "500 Iron – 150 FP", "Escort by faction fleet – 80 FP". Purchases are delivered by the officers, and the server tracks the obligation and records late fulfilments publicly. |

## 8.4 Diplomacy

### Relations between factions (and independents)

| State | Combat | Trade | Notes |
|-------|--------|-------|-------|
| **War** | Yes | No | Must be declared |
| **Neutral** (default) | No | Yes | Attacking requires declaring war first |
| **Non-Aggression Pact** | No | Yes | Declaring war on a NAP partner = treaty breach |
| **Trade Pact** | No | Yes (fees −1%) | Can include harbor rights |
| **Alliance** | No | Yes (fees −1%) | Shared vision, joint fleets, harbor rights (repair/dock), mutual-defense flag |

### Declaring war
- A declaration submitted before Tide N is **announced** at Tide N (phase 1). It becomes **active** at Tide N+1 (phase 1). The target therefore gets one full day between reading the announcement in their Dispatch and the first Tide in which combat can occur.
- Everyone is notified (it goes in the world Chronicle).
- **Mutual defense:** allies with the mutual-defense flag are pulled into the war automatically when an ally is *declared upon* (not when the ally declares).

### Treaties
Built from **clauses** in a treaty editor and signed by authorized officers of every party:

| Clause | Mechanical effect (enforced by server) |
|--------|-------------------------------------|
| Peace / end war | Ends War. Optional: no new war declaration between the parties for N Tides. |
| Non-aggression for N Tides | Sets NAP |
| Trade Pact / Alliance | Sets state |
| Harbor rights | The other party can dock, repair, trade at your ports |
| Shared vision | Real-time detection sharing |
| Tribute | X gold per Tide from A → B for N Tides (auto-transferred via Bank) |
| Island cession | Ownership of named island(s) transfers at the next Tide |
| Ship transfer | Named ships transfer (must be in the same port) |
| Demilitarized zone | Hex area that party A's warships may not enter for N Tides. Entering is a breach. |

**Breaking a treaty:** any party can break a treaty at any time (it takes effect next Tide). Breaking it gives that faction **Infamy** (+20 to +50 depending on clause) and a public "Treaty broken" mark in the Chronicle.

## 8.5 Infamy

| Cause | Infamy |
|-------|--------|
| Breaking a treaty | +20 to +50 |
| Attacking a protected independent / new player under protection | +30 |
| Plundering an unprotected independent | +5 per incident |
| Breaking a protection contract (taking payment, then attacking the client) | +60 |

- Infamy belongs to both the **player** and their **faction** (the faction total is the sum of members' Infamy acquired while in the faction). It **decays 3% per Tide**.
- **Effects:**
  - ≥ 50: Exchange fees +2%.
  - ≥ 100: refused at Free Ports, protection contracts unavailable.
  - ≥ 150: Deep attention increases (see [10](10-npcs-and-threats.md)).
- The Brotherhood ignores Infamy because it is already an outlaw.

## 8.6 Friendly actions (summary)

These restore the "Friendly Actions" section that was deleted from the concept board: trade pacts, alliances, joint fleets, escort contracts, harbor rights, shared vision, intel sharing, tribute and aid (gold through the Bank, goods through ports), protection contracts, joint colonization, and Wonder co-funding (allies can contribute to each other's Wonders).

## 8.7 Wonders (faction megaprojects)

Wonders give large factions a long-term coordination goal and a sink for resources and Deepglass. Each Wonder is built at the faction capital. There is one of each Wonder per faction, and a maximum of 2 Wonders per faction per Age.

| Wonder | Cost (approx) | Build time | Effect |
|--------|---------------|-----------|--------|
| **Great Lighthouse** | 2,000 Stone, 800 Planks, 300 Iron, 50 Deepglass, 10,000g | 30 Tides | All faction Watchtowers +1 range. The capital gets range 10. |
| **Admiralty** | 1,500 Planks, 600 Iron, 200 Cannon, 80 Deepglass, 15,000g | 35 Tides | Faction fleets +10% damage, ship build time −15% |
| **Grand Exchange** | 1,000 Stone, 1,000 Planks, 200 Tools, 40 Deepglass, 20,000g | 30 Tides | Faction trades fee-free. Price visibility everywhere. |
| **Hall of the Tide** | 2,500 Stone, 1,000 Planks, 300 Tools, 60 Deepglass, 12,000g | 40 Tides | +2 Governance capacity per member, +5 happiness |
| **Abyssal Ward** | 1,500 Stone, 500 Iron, 150 Deepglass, 10,000g | 30 Tides | Deep raid strength vs the faction −30% |

- Contributions arrive by ship at the capital, or as gold through the Bank.
- A Wonder can be **sacked**: if the capital is raided successfully while the Wonder is under construction, 10% of progress is lost. A completed Wonder is disabled while the capital is occupied.
