"""Deterministic, keyed random numbers.

Every random draw in the game comes from an ``Rng`` keyed by what it is for, e.g.
``Rng(world_seed, tide, "worldgen", "placement")``. The same key always yields the
same sequence, regardless of process, platform, hash seed or the order in which
other draws happen. Never use the ``random`` module for game logic.
"""

from __future__ import annotations

import hashlib
from collections.abc import Sequence
from typing import TypeVar

from tidewatch.fixed import Q

_MASK = (1 << 64) - 1
_GOLDEN = 0x9E3779B97F4A7C15

T = TypeVar("T")


def key_seed(*parts: object) -> int:
    """Hash a key (ints and strings) into a stable 64-bit seed."""
    text = "\x1f".join(f"{type(p).__name__}:{p}" for p in parts)
    digest = hashlib.blake2b(text.encode("utf-8"), digest_size=8).digest()
    return int.from_bytes(digest, "big")


class Rng:
    """SplitMix64 generator seeded from a key."""

    def __init__(self, *key: object) -> None:
        self._state = key_seed(*key)

    def next_u64(self) -> int:
        self._state = (self._state + _GOLDEN) & _MASK
        z = self._state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & _MASK
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & _MASK
        return z ^ (z >> 31)

    def randint(self, low: int, high: int) -> int:
        """Uniform integer in [low, high] inclusive."""
        if high < low:
            raise ValueError("high < low")
        return low + self.next_u64() % (high - low + 1)

    def fp_between(self, low: int, high: int) -> int:
        """Uniform fixed-point value in [low, high] (both fixed-point)."""
        return self.randint(low, high)

    def chance(self, probability_fp: int) -> bool:
        """True with the given fixed-point probability (0..Q)."""
        return self.randint(0, Q - 1) < probability_fp

    def choice(self, items: Sequence[T]) -> T:
        if not items:
            raise ValueError("empty sequence")
        return items[self.randint(0, len(items) - 1)]

    def weighted_choice(self, items: Sequence[tuple[T, int]]) -> T:
        """Pick from (item, weight) pairs; weights are non-negative integers."""
        total = sum(w for _, w in items)
        if total <= 0:
            raise ValueError("weights sum to zero")
        roll = self.randint(0, total - 1)
        for item, weight in items:
            if roll < weight:
                return item
            roll -= weight
        raise AssertionError("unreachable")

    def shuffle(self, items: list[T]) -> None:
        """In-place Fisher-Yates shuffle."""
        for i in range(len(items) - 1, 0, -1):
            j = self.randint(0, i)
            items[i], items[j] = items[j], items[i]
