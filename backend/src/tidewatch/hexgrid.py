"""Flat-top hex grid in axial coordinates (q, r)."""

from __future__ import annotations

import heapq
from collections.abc import Callable, Iterator

Hex = tuple[int, int]

DIRECTIONS: tuple[Hex, ...] = ((1, 0), (1, -1), (0, -1), (-1, 0), (-1, 1), (0, 1))


def distance(a: Hex, b: Hex) -> int:
    dq = a[0] - b[0]
    dr = a[1] - b[1]
    return (abs(dq) + abs(dr) + abs(dq + dr)) // 2


def neighbors(h: Hex) -> list[Hex]:
    return [(h[0] + dq, h[1] + dr) for dq, dr in DIRECTIONS]


def disk(radius: int, center: Hex = (0, 0)) -> Iterator[Hex]:
    """All hexes within ``radius`` of ``center``, in a stable order."""
    cq, cr = center
    for dq in range(-radius, radius + 1):
        for dr in range(max(-radius, -dq - radius), min(radius, -dq + radius) + 1):
            yield (cq + dq, cr + dr)


def find_path(
    start: Hex,
    goal: Hex,
    passable: Callable[[Hex], bool],
    max_nodes: int = 20000,
) -> list[Hex] | None:
    """A* shortest path from start to goal (excluding start, including goal).

    ``passable`` decides which hexes may be entered; the goal is always allowed.
    Ties are broken by coordinates, so the result is deterministic.
    """
    if start == goal:
        return []
    frontier: list[tuple[int, int, int, int]] = [(distance(start, goal), 0, start[0], start[1])]
    came_from: dict[Hex, Hex] = {}
    cost: dict[Hex, int] = {start: 0}
    expanded = 0
    while frontier:
        _, g, q, r = heapq.heappop(frontier)
        current = (q, r)
        if current == goal:
            path = [current]
            while path[-1] in came_from and came_from[path[-1]] != start:
                path.append(came_from[path[-1]])
            path.reverse()
            return path
        if g > cost.get(current, g):
            continue
        expanded += 1
        if expanded > max_nodes:
            return None
        for nxt in neighbors(current):
            if nxt != goal and not passable(nxt):
                continue
            new_cost = g + 1
            if new_cost < cost.get(nxt, new_cost + 1):
                cost[nxt] = new_cost
                came_from[nxt] = current
                heapq.heappush(frontier, (new_cost + distance(nxt, goal), new_cost, nxt[0], nxt[1]))
    return None
