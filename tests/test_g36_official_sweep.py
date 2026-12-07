"""docs/g36-official-sweep.md is the current result of importing the official sequences."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("g36_sweep", REPO / "tools" / "g36_official" / "sweep.py")
sweep_tool = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(sweep_tool)


def test_sweep_report_is_current() -> None:
    expected = sweep_tool.render_report(sweep_tool.sweep())
    committed = (REPO / "docs" / "g36-official-sweep.md").read_text(encoding="utf-8")
    assert committed.replace("\r\n", "\n") == expected, (
        "docs/g36-official-sweep.md is stale; run python tools/g36_official/sweep.py report"
    )


def test_official_sources_carry_provenance() -> None:
    pins = json.loads((REPO / "tools" / "g36_official" / "pins.json").read_text(encoding="utf-8"))
    sources = sorted(sweep_tool.SOURCES.glob("*.json"))
    assert len(sources) >= 150
    for path in sources:
        doc = json.loads(path.read_text(encoding="utf-8"))
        assert doc["cdl_class"].startswith(sweep_tool.G36), path.name
        assert doc["provenance"]["buildings"].startswith(pins["buildings"]["tag"]), path.name
        assert doc["provenance"]["modelica_json"] == pins["modelica_json"]["commit"], path.name