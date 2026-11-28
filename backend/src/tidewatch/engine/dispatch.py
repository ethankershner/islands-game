"""The Dispatch: each player's report after a Tide (docs/12 12.3)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from tidewatch.fixed import fmt
from tidewatch.rules.events import CATEGORIES, CRITICAL, ECONOMY, ORDERS, RESULTS, Event

SECTION_TITLES = {
    CRITICAL: "Critical",
    RESULTS: "Results",
    ECONOMY: "Economy",
    ORDERS: "Orders",
}


@dataclass
class IslandSummary:
    island_id: int
    name: str
    pop_before: int
    pop_after: int
    pop_cap: int
    happiness: int
    food_flow: int
    food_stock: int
    treasury_before: int
    treasury_after: int
    commerce: int
    upkeep_paid: int
    upkeep_unpaid: int
    gathered: dict[str, int]
    produced: dict[str, int]
    wasted: dict[str, int]
    workers_used: int
    workers_short: int
    construction: int = 0
    bank_moves: int = 0

    def to_dict(self) -> dict[str, Any]:
        return dict(self.__dict__)


@dataclass
class Dispatch:
    player: int
    player_name: str
    tide: int
    events: list[Event] = field(default_factory=list)
    islands: list[IslandSummary] = field(default_factory=list)
    bank_gold: int = 0
    open_orders: int = 0
    open_contracts: int = 0
    faction_line: str = ""
    messages: list[str] = field(default_factory=list)
    intel: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "player": self.player,
            "player_name": self.player_name,
            "tide": self.tide,
            "bank_gold": self.bank_gold,
            "open_orders": self.open_orders,
            "open_contracts": self.open_contracts,
            "faction": self.faction_line,
            "messages": list(self.messages),
            "intel": list(self.intel),
            "events": [e.to_dict() for e in self.events],
            "islands": [s.to_dict() for s in self.islands],
        }

    def render(self) -> str:
        lines = [f"=== Dispatch for {self.player_name} - Tide {self.tide} ==="]
        lines.append(
            f"Bank: {fmt(self.bank_gold)} gold | open Exchange orders: {self.open_orders} | "
            f"freight contracts: {self.open_contracts}"
        )
        if self.faction_line:
            lines.append(self.faction_line)
        if self.intel:
            lines.append("")
            lines.append("-- Intel --")
            lines.extend(f"* {m}" for m in self.intel)
        if self.messages:
            lines.append("")
            lines.append("-- Messages --")
            lines.extend(f"* {m}" for m in self.messages)
        for cat in CATEGORIES:
            items = [e for e in self.events if e.category == cat]
            if not items:
                continue
            lines.append("")
            lines.append(f"-- {SECTION_TITLES[cat]} --")
            lines.extend(f"* {e.text}" for e in items)
        for s in self.islands:
            lines.append("")
            lines.append(f"-- {s.name} (island {s.island_id}) --")
            dpop = s.pop_after - s.pop_before
            lines.append(
                f"Pop {s.pop_after}/{s.pop_cap} ({dpop:+d}), happiness {s.happiness}, "
                f"workers {s.workers_used}"
                + (f" (short {s.workers_short})" if s.workers_short else "")
            )
            lines.append(f"Food: {fmt(s.food_flow)} net this Tide, {fmt(s.food_stock)} in store")
            dgold = s.treasury_after - s.treasury_before
            lines.append(
                f"Gold: {fmt(s.treasury_after)} ({'+' if dgold >= 0 else ''}{fmt(dgold)}): "
                f"commerce +{fmt(s.commerce)}, upkeep -{fmt(s.upkeep_paid)}"
                + (f", construction -{fmt(s.construction)}" if s.construction else "")
                + (
                    f", {'to' if s.bank_moves < 0 else 'from'} Bank {fmt(abs(s.bank_moves))}"
                    if s.bank_moves
                    else ""
                )
                + (f", UNPAID {fmt(s.upkeep_unpaid)}" if s.upkeep_unpaid else "")
            )
            if s.gathered:
                lines.append("Gathered: " + _goods(s.gathered))
            if s.produced:
                lines.append("Produced: " + _goods(s.produced))
            if s.wasted:
                lines.append("LOST (storage full): " + _goods(s.wasted))
        return "\n".join(lines) + "\n"


def _goods(goods: dict[str, int]) -> str:
    return ", ".join(f"{fmt(v)} {k}" for k, v in sorted(goods.items()) if v)
