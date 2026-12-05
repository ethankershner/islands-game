"""Settling a player on a spawn island with the starting package (docs/11 11.2)."""

from __future__ import annotations

from tidewatch.balance import Balance
from tidewatch.fixed import fp
from tidewatch.model import Building, Fleet, Island, Player, Ship, World


def add_player(world: World, name: str, kind: str = "human") -> Player:
    p = Player(id=world.new_id(), name=name, kind=kind)
    world.players[p.id] = p
    return p


def settle_home(
    world: World,
    player: Player,
    island: Island,
    balance: Balance,
    ships: bool = True,
    reset_bank: bool = True,
) -> None:
    """Give a player a home island with the starting package.

    Respawning players keep their Bank balance (``reset_bank=False``) and only get the
    starting ships if they have none left (``ships``).
    """
    start = balance.start
    island.owner = player.id
    island.settled = True
    island.is_home = True
    island.spawn = False
    island.hall_level = int(start["hall_level"])
    island.pop = int(start["pop"])
    island.happiness = int(balance.population["happiness"]["default"])
    island.treasury = fp(start["treasury_gold"])
    island.storage = {str(k): fp(v) for k, v in start["goods"].items()}

    types = [str(t) for t in start["buildings"]]
    if player.kind == "npc" and player.npc:
        # Warlike NPC captains start with a yard (npc.yaml war.start_buildings).
        arch = str(player.npc.get("archetype", ""))
        extra = balance.npc.get("war", {}).get("start_buildings", {}).get(arch, [])
        types += [str(t) for t in extra]
    for pref in start["gatherer_preference"]:
        if _deposit_ok(island, str(pref), balance):
            types.append(str(pref))
            break
    for btype in types:
        bid = world.new_id()
        island.buildings[bid] = Building(bid, btype, 1)

    player.home_island = island.id
    if reset_bank:
        player.bank_gold = fp(start["bank_gold"])
    if player.kind != "npc":
        player.protected_until = world.tide + int(balance.combat["protection"]["new_player_tides"])

    classes = list(start["ships"])
    marines = 0
    if player.kind == "npc" and player.npc:
        # Warlike NPC captains start armed (npc.yaml war.start_ships).
        war = balance.npc.get("war", {})
        arch = str(player.npc.get("archetype", ""))
        classes = list(war.get("start_ships", {}).get(arch, classes))
        marines = int(war.get("start_marines", {}).get(arch, 0))
    for cls in classes if ships else []:
        sdef = balance.ships[str(cls)]
        ship = Ship(
            world.new_id(),
            sdef.name,
            f"{sdef.name.replace('_', ' ').title()} of {island.name}",
            sdef.hull,
            sdef.crew,
        )
        fleet = Fleet(
            id=world.new_id(),
            owner=player.id,
            name=ship.name,
            q=island.q,
            r=island.r,
            home_island=island.id,
            docked_island=island.id,
        )
        fleet.ships[ship.id] = ship
        if marines and sdef.marines:
            fleet.marines = min(marines, sdef.marines)
            marines -= fleet.marines
        world.fleets[fleet.id] = fleet


def _deposit_ok(island: Island, btype: str, balance: Balance) -> bool:
    g = balance.buildings[btype].gather
    return g is not None and g.source == "deposit" and island.deposits.get(g.resource, 0) > 0
