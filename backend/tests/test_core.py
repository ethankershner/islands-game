from __future__ import annotations

from tidewatch.fixed import Q, fmt, fp, mul, ratio, scale_int
from tidewatch.hexgrid import disk, distance, find_path, neighbors
from tidewatch.rng import Rng, key_seed


def test_fixed_point_roundtrip() -> None:
    assert fp(1) == Q
    assert fp(0.5) == 500
    assert fp("1.8") == 1800
    assert fp(0.05) == 50
    assert mul(fp(25), fp(0.8)) == fp(20)
    assert ratio(5, 10) == 500
    assert ratio(1, 0) == 0
    assert scale_int(40, fp(0.03)) == 1
    assert fmt(fp(2.5)) == "2.5"
    assert fmt(fp(3)) == "3"
    assert fmt(-fp(1.25), 2) == "-1.25"


def test_rng_is_keyed_and_repeatable() -> None:
    a = [Rng(1, "x").next_u64() for _ in range(3)]
    b = [Rng(1, "x").next_u64() for _ in range(3)]
    assert a == b
    assert Rng(1, "x").next_u64() != Rng(1, "y").next_u64()
    # int 1 and str "1" are different keys
    assert key_seed(1) != key_seed("1")


def test_rng_ranges() -> None:
    rng = Rng(7, "ranges")
    for _ in range(500):
        assert 3 <= rng.randint(3, 9) <= 9
    assert rng.weighted_choice([("a", 0), ("b", 5)]) == "b"
    items = list(range(20))
    rng.shuffle(items)
    assert sorted(items) == list(range(20))


def test_hex_distance_and_disk() -> None:
    assert distance((0, 0), (0, 0)) == 0
    assert all(distance((0, 0), n) == 1 for n in neighbors((0, 0)))
    assert distance((0, 0), (3, -1)) == 3
    assert len(list(disk(2))) == 19
    assert all(distance((0, 0), h) <= 2 for h in disk(2))


def test_find_path_avoids_blocked_hexes() -> None:
    blocked = {(1, 0), (1, -1), (0, 1)}
    path = find_path((0, 0), (3, 0), lambda h: h not in blocked and distance(h, (0, 0)) <= 6)
    assert path is not None
    assert path[-1] == (3, 0)
    assert not blocked.intersection(path)
    for a, b in zip([(0, 0), *path], path, strict=False):
        assert distance(a, b) == 1


def test_find_path_none_when_unreachable() -> None:
    walls = set(neighbors((0, 0)))
    assert find_path((0, 0), (4, 0), lambda h: h not in walls and distance(h, (0, 0)) <= 6) is None
