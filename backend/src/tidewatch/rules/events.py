"""Events produced while resolving a Tide; the Dispatch is built from them."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

# Dispatch sections, in display order (docs/12-ui-ux.md 12.3).
CRITICAL = "critical"
RESULTS = "results"
ECONOMY = "economy"
ORDERS = "orders"

CATEGORIES = (CRITICAL, RESULTS, ECONOMY, ORDERS)


@dataclass
class Event:
    player: int
    category: str
    text: str
    data: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {"category": self.category, "text": self.text, "data": self.data}


class EventLog:
    def __init__(self) -> None:
        self.events: list[Event] = []

    def add(self, player: int | None, category: str, text: str, **data: Any) -> None:
        if player is None:
            return
        self.events.append(Event(player, category, text, dict(data)))

    def for_player(self, player: int) -> list[Event]:
        return [e for e in self.events if e.player == player]
