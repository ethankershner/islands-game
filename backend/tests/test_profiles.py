"""Captain profiles: public facts only, achievements from the public record."""

from __future__ import annotations

from tidewatch.balance import load_balance
from tidewatch.rules import profiles
from tidewatch.rules.diplomacy import chronicle
from tidewatch.worldgen import generate_world


def test_achievements_follow_the_chronicle_and_holdings() -> None:
    w = generate_world(3, load_balance(), players=2, npcs=2)
    a, b = sorted(p.id for p in w.players.values() if p.kind != "npc")
    assert profiles.earned(w, a) == set()
    chronicle(w, 4, "colony", "A founded X", island=1, a=a)
    chronicle(w, 5, "battle", "Battle", a=b, b=a)
    chronicle(w, 6, "island_taken", "A took Y", island=2, a=a, b=0)  # unclaimed: not a conquest
    got = profiles.earned(w, a)
    assert {"settler", "blooded"} <= got and "conqueror" not in got
    home = w.islands[w.players[a].home_island]  # type: ignore[index]
    home.size, home.hall_level = "huge", 3
    assert {"giant", "builder"} <= profiles.earned(w, a)
    p = profiles.profile(w, a, viewer=b, charted=set())
    assert all("hex" not in i for i in p["island_list"])  # uncharted: no positions
    assert [e["kind"] for e in p["chronicle"]] == ["colony", "battle", "island_taken"]
