"""Simplified world generation for M1 (docs/03 3.2-3.4).

Generates one Core: a hex disk of sea with islands placed at least
``min_island_distance`` apart. It enforces the interdependence rules that matter now:

1. No island has more than 2 of the shipbuilding set {timber, fiber, resin, ore}.
2. Spice never appears on islets.
4. Every deposit resource exists somewhere in the world.
5. Spawn islands are Small, fertility >= 0.8, fishing >= 0.8, and have timber or stone.

Full Reaches, Free Ports, reefs and the Storm arrive in later milestones.
"""

from __future__ import annotations

from typing import Any

from tidewatch.balance import Balance
from tidewatch.fixed import fp
from tidewatch.hexgrid import Hex, disk, distance
from tidewatch.model import Island, World
from tidewatch.rng import Rng
from tidewatch.rules.spawn import add_player, settle_home


def _weighted(shares: dict[str, Any]) -> list[tuple[str, int]]:
    return [(str(k), fp(v)) for k, v in shares.items()]


def _fp_range(rng: Rng, bounds: list[Any]) -> int:
    lo, hi = fp(bounds[0]), fp(bounds[1])
    # Round to 0.05 steps for readability.
    step = 50
    return (rng.fp_between(lo, hi) // step) * step


def _place_islands(seed: int, cfg: dict[str, Any], radius: int) -> list[Hex]:
    rng = Rng(seed, "worldgen", "placement")
    candidates = list(disk(radius - 1))
    rng.shuffle(candidates)
    min_d = int(cfg["min_island_distance"])
    target = int(cfg["target_islands"])
    attempts = int(cfg["placement_attempts"])
    placed: list[Hex] = []
    occupied: set[Hex] = set()
    for h in candidates[:attempts]:
        if len(placed) >= target:
            break
        if any(n in occupied for n in disk(min_d - 1, h)):
            continue
        placed.append(h)
        occupied.add(h)
    return placed


def _pick_deposits(rng: Rng, cfg: dict[str, Any], size: str, terrain: str) -> dict[str, int]:
    lo, hi = cfg["deposit_count"][size]
    count = rng.randint(int(lo), int(hi))
    ship_set = set(cfg["shipbuilding_set"])
    max_ship = int(cfg["max_shipbuilding_deposits"])
    weights = {str(k): int(v) for k, v in cfg["deposit_weights"].items()}
    if terrain == "hilly":
        weights["ore"] = weights.get("ore", 0) + int(cfg["ore_hilly_weight_bonus"])
    chosen: dict[str, int] = {}
    for _ in range(count):
        options = [
            (res, w)
            for res, w in sorted(weights.items())
            if res not in chosen
            and w > 0
            and not (res == "spice" and size == "islet")
            and not (res in ship_set and sum(1 for c in chosen if c in ship_set) >= max_ship)
        ]
        if not options:
            break
        res = rng.weighted_choice(options)
        chosen[res] = _fp_range(rng, cfg["richness_range"])
    return chosen


def _name_islands(seed: int, cfg: dict[str, Any], n: int) -> list[str]:
    rng = Rng(seed, "worldgen", "names")
    starts = [str(s) for s in cfg["name_syllables"]["start"]]
    ends = [str(e) for e in cfg["name_syllables"]["end"]]
    combos = [s + e for s in starts for e in ends]
    rng.shuffle(combos)
    names: list[str] = []
    for i in range(n):
        base = combos[i % len(combos)]
        names.append(base if i < len(combos) else f"{base} {i // len(combos) + 1}")
    return names


def _ship_count(isl: Island, ship_set: set[str]) -> int:
    return sum(1 for r in isl.deposits if r in ship_set)


def _ensure_all_resources(world: World, seed: int, cfg: dict[str, Any]) -> None:
    rng = Rng(seed, "worldgen", "repair")
    ship_set = set(cfg["shipbuilding_set"])
    max_ship = int(cfg["max_shipbuilding_deposits"])
    for res in sorted(str(k) for k in cfg["deposit_weights"]):
        if any(res in i.deposits for i in world.islands.values()):
            continue
        hosts = [
            i
            for _, i in sorted(world.islands.items())
            if i.size in ("medium", "large", "huge")
            and not i.spawn
            and not (res in ship_set and _ship_count(i, ship_set) >= max_ship)
        ]
        if hosts:
            rng.choice(hosts).deposits[res] = _fp_range(rng, cfg["richness_range"])


def _spread(candidates: list[Island], n: int, avoid: list[Island] | None = None) -> list[Island]:
    """Farthest-point selection: pick n islands spread across the map."""
    chosen: list[Island] = []
    anchors = list(avoid or [])
    pool = list(candidates)
    while pool and len(chosen) < n:
        refs = anchors + chosen
        if refs:
            best = max(pool, key=lambda i: (min(distance(i.hex, c.hex) for c in refs), -i.id))
        else:
            best = max(pool, key=lambda i: (distance(i.hex, (0, 0)), -i.id))
        chosen.append(best)
        pool.remove(best)
    return chosen


def _choose_free_ports(world: World, cfg: dict[str, Any], captains: int) -> list[Island]:
    fp_cfg = cfg["free_ports"]
    by_islands = len(world.islands) // int(fp_cfg["islands_per_port"])
    by_captains = -(-captains // int(fp_cfg["captains_per_port"]))  # ceil
    count = max(1, by_islands, by_captains)
    big = [i for _, i in sorted(world.islands.items()) if i.size in ("medium", "large")]
    ports = _spread(big, count)
    for isl in ports:
        isl.npc_type = "free_port"
        isl.settled = True
        isl.hall_level = 1
        isl.name = f"{fp_cfg['name_prefix']} {isl.name}"
    return ports


def _choose_spawns(
    world: World, seed: int, cfg: dict[str, Any], needed: int, ports: list[Island]
) -> None:
    spawn_cfg = cfg["spawn"]
    rng = Rng(seed, "worldgen", "spawns")
    max_port_dist = int(spawn_cfg["max_free_port_distance"])
    order = {"islet": 0, "small": 1, "medium": 2, "large": 3, "huge": 4}
    target_size = str(spawn_cfg["size"])

    def near_port(i: Island) -> bool:
        return any(distance(i.hex, p.hex) <= max_port_dist for p in ports)

    eligible = [
        i
        for _, i in sorted(world.islands.items())
        if i.npc_type is None and order[i.size] <= order[target_size] and i.size != "islet"
    ]
    near = [i for i in eligible if near_port(i)]
    # Spread spawns out, keeping them apart from Free Ports themselves.
    chosen = _spread(near, needed, avoid=ports)
    if len(chosen) < needed:
        rest = [i for i in eligible if i not in chosen]
        chosen += _spread(rest, needed - len(chosen), avoid=ports + chosen)

    min_fert, min_fish = fp(spawn_cfg["min_fertility"]), fp(spawn_cfg["min_fishing"])
    ship_set = set(cfg["shipbuilding_set"])
    for isl in chosen:
        isl.spawn = True
        isl.size = target_size
        if isl.fertility < min_fert:
            isl.fertility = rng.fp_between(min_fert, fp(1.2)) // 50 * 50
        if isl.fishing < min_fish:
            isl.fishing = rng.fp_between(min_fish, fp(1.1)) // 50 * 50
        if not any(r in isl.deposits for r in spawn_cfg["needs_one_of"]):
            # Stone is outside the shipbuilding set, so adding it never breaks rule 1.
            if "stone" not in ship_set:
                isl.deposits["stone"] = rng.fp_between(fp(0.8), fp(1.2)) // 50 * 50
            else:  # pragma: no cover - only if someone edits the sets
                isl.deposits["timber"] = fp(1.0)


def generate_world(
    seed: int,
    balance: Balance,
    players: int = 0,
    player_names: list[str] | None = None,
    npcs: int = 0,
) -> World:
    """Generate a world with ``npcs`` NPC Captains (seats) and ``players`` test players.

    A further ``spawn.open_spawn_islands`` spawn islands are left free for humans.
    """
    cfg = balance.worldgen
    radius = int(cfg["radius"])
    world = World(seed=seed, radius=radius, balance_version=balance.version)

    hexes = _place_islands(seed, cfg, radius)
    names = _name_islands(seed, cfg, len(hexes))
    for idx, h in enumerate(hexes):
        rng = Rng(seed, "worldgen", "island", idx)
        size = rng.weighted_choice(_weighted(cfg["size_shares"]))
        terrain = rng.weighted_choice(_weighted(cfg["terrain_shares"]))
        harbor = rng.weighted_choice(_weighted(cfg["harbor_shares"]))
        fertility = _fp_range(rng, cfg["fertility_range"])
        fishing = (
            _fp_range(rng, cfg["fishing_range"]) if rng.chance(fp(cfg["fishing_chance"])) else 0
        )
        deposits = _pick_deposits(rng, cfg, size, terrain)
        isl = Island(
            id=world.new_id(),
            name=names[idx],
            q=h[0],
            r=h[1],
            size=size,
            terrain=terrain,
            fertility=fertility,
            fishing=fishing,
            deposits=deposits,
            harbor_quality=harbor,
        )
        world.islands[isl.id] = isl

    needed = npcs + players + int(cfg["spawn"]["open_spawn_islands"])
    ports = _choose_free_ports(world, cfg, needed)
    _choose_spawns(world, seed, cfg, needed, ports)
    _ensure_all_resources(world, seed, cfg)

    spawns = [i for _, i in sorted(world.islands.items()) if i.spawn]
    if players + npcs > len(spawns):
        raise ValueError(
            f"only {len(spawns)} spawn islands available for {players + npcs} captains"
        )

    # Humans get the spawns closest to a Free Port (and the closest stay open for humans
    # who join later); NPC Captains take the farthest ones.
    def port_distance(i: Island) -> tuple[int, int]:
        return (min(distance(i.hex, p.hex) for p in ports), i.id)

    spawns.sort(key=port_distance)
    for n in range(players):
        name = player_names[n] if player_names and n < len(player_names) else f"Captain {n + 1}"
        player = add_player(world, name, kind="test")
        settle_home(world, player, spawns[n], balance)
    if npcs:
        from tidewatch.npc.seating import seat_npcs

        npc_spawns = spawns[len(spawns) - npcs :]
        rng = Rng(seed, "worldgen", "seating")
        rng.shuffle(npc_spawns)
        seat_npcs(world, balance, npc_spawns, seed)
    return world
