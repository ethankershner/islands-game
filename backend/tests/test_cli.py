"""The Player Text Interface, end to end (from playtest run-001 findings)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tidewatch.cli import main


def _run(capsys: pytest.CaptureFixture[str], *argv: str) -> str:
    assert main(list(argv)) == 0
    return capsys.readouterr().out


def test_newcomer_flow(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    w = str(tmp_path / "w")
    out = _run(capsys, "--world", w, "new-world", "--seed", "2027", "--players", "1", "--npcs", "8")
    pid = int(out.split("player ")[1].split(":")[0])

    view = json.loads(_run(capsys, "--world", w, "view", str(pid)))
    home = view["islands"][0]["id"]
    ports = view["ports"]
    assert ports and ports[0]["kind"] == "free_port"
    assert ports[0]["distance"] <= 8  # F0: humans start near a Free Port
    port = ports[0]["id"]

    market = _run(capsys, "--world", w, "market", str(port), "--player", str(pid))
    assert "Co. buys" in market and "timber" in market

    orders = tmp_path / "o.json"
    orders.write_text(
        json.dumps(
            [
                {
                    "type": "deposit",
                    "island": home,
                    "amount": 100,
                },  # F3: courier, no Counting House
                {"type": "build", "island": home, "building": "housing"},
            ]
        ),
        encoding="utf-8",
    )
    _run(capsys, "--world", w, "orders", str(pid), str(orders))
    _run(capsys, "--world", w, "advance", "1")
    dispatch = _run(capsys, "--world", w, "dispatch", str(pid))
    assert "construction -50" in dispatch  # F1
    assert "to Bank 100" in dispatch
    assert "Deposited 97 gold" in dispatch
