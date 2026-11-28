# Playtest run-003: the Diplomat (M4 exit check)

- **Date:** 2026-11-28
- **Build:** M4 (factions and diplomacy)
- **World:** seed 2027, 40 NPC Captains in 5 NPC factions, 1 agent player (Captain 1, player 121, on Marfell)
- **Goal:** the M4 exit criterion from docs/14 14.3: "a human can join, lead, ally with or fight NPC factions in a test world".
- **Orders:** `orders/tide09.json`, `orders/tide14.json`.

## Journal

**Tides 1–7.** I gave no orders. Five NPC factions already existed (3 Kingdoms, 2 Commonwealths). At Tide 7 Tam Cray, Monarch of the Kingdom of Marey, invited me with a message: "Our banner would fly well over your harbour. Join us?" Recruitment of new humans works.

**Tide 9.** As an independent, I proposed a 30-Tide non-aggression pact to the Kingdom of Gullmouth and an alliance to the Saltmere Commonwealth. By Tide 13 both were in force. The Kingdom's NPC Monarch accepted at once and sent a message. The Commonwealth needed a member to propose acceptance and the others to vote. That path only worked after fixing D1 (below).

**Tide 14.** Joined the Kingdom of Marey. The Dispatch now shows `Faction: Kingdom of Marey, kingdom, tax 17%, your FP 2`. `tidewatch faction 535` lists the members (5 NPCs and me), treasury, wars and allies. My personal treaties ended when I joined, with a notice, because my faction speaks for me now.

**Leading.** In tests, a human member with at least 50 FP makes the NPC Monarch step aside. Joining alone doesn't (D2).

**Fighting.** Covered by the tests and the simulations. Wars between factions are declared, active a Tide later, shared by every member, and pull in mutual-defence allies and protectors.

## Findings

| # | Severity | Finding | Status |
|---|----------|---------|--------|
| D1 | **Important** | Commonwealth NPCs never answered treaty offers. Only captains who act for their side directly answered, and a Commonwealth never can. | **Fixed:** Commonwealth NPCs propose accepting a treaty they like and vote on it. |
| D2 | **Important** | A human joining an NPC Kingdom took the crown immediately: the NPC Monarch "deferred" on the spot. | **Fixed:** the human needs at least 50 FP. This is a config value, set so a grown economy or a captain who fights can reach it, given the 2% decay. |
| D3 | Minor | Personal treaties silently stopped applying once you joined a faction. | **Fixed:** they end, with a notice. |
| D4 | Minor (tooling) | The simulation's gold total left out faction treasuries. | **Fixed.** |

## Observations

- **Factions make the NPC world more peaceful.** In 200-Tide simulations: 0–6 wars, 8–21 treaties signed, none broken.
- **Faction treasuries pile up,** about 50k gold idle across factions after 200 Tides. They need something to spend on: Wonders, the Favor Shop, faction warships.
- **FP from taxes alone is slow:** about 0.6 FP per Tide for a new island. Raising FP is how a human rises in an NPC Kingdom, so fighting and defending for the faction matter.

## Verdict

**The M4 exit criterion is met.** A human can be recruited by and join NPC factions, sign treaties with them (alliance and non-aggression), and rise to lead an NPC Kingdom through FP. Factions go to war with each other, and allies fight on the same side.
