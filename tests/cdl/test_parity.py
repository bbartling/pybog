"""Parity harness for CDL reference traces replayed through PyBog + simulator."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from bog_builder.cdl import graph_from_builder, import_cdl_json

FIXTURE_DIR = Path(__file__).parent / "fixtures"


def _load_fixtures() -> list[Path]:
    return sorted(FIXTURE_DIR.glob("*_trace.json"))


@pytest.mark.parametrize("fixture_path", _load_fixtures(), ids=lambda p: p.stem)
def test_cdl_trace_parity(fixture_path: Path) -> None:
    payload = json.loads(fixture_path.read_text(encoding="utf-8"))
    tolerance = float(payload.get("tolerance", 1e-9))
    builder = import_cdl_json(payload["cdl_document"])
    graph = graph_from_builder(builder)

    for step in payload["steps"]:
        outputs = graph.step(step["inputs"])
        for signal, expected in step["expected"].items():
            actual = outputs[signal]
            if isinstance(expected, bool):
                assert bool(actual) is expected
            else:
                assert abs(float(actual) - float(expected)) <= tolerance


def test_parity_summary_report() -> None:
    """Aggregate pass rates across bundled reference traces (honest, fixed tolerances)."""
    results: dict[str, dict[str, float]] = {}
    for fixture_path in _load_fixtures():
        payload = json.loads(fixture_path.read_text(encoding="utf-8"))
        name = payload.get("name", fixture_path.stem)
        tolerance = float(payload.get("tolerance", 1e-9))
        builder = import_cdl_json(payload["cdl_document"])
        graph = graph_from_builder(builder)
        total = 0
        passed = 0
        for step in payload["steps"]:
            outputs = graph.step(step["inputs"])
            for signal, expected in step["expected"].items():
                total += 1
                actual = outputs[signal]
                if isinstance(expected, bool):
                    ok = bool(actual) is expected
                else:
                    ok = abs(float(actual) - float(expected)) <= tolerance
                passed += int(ok)
        results[name] = {
            "passed": passed,
            "total": total,
            "rate": passed / total if total else 0.0,
        }
    assert results, "expected at least one parity fixture"
    for name, stats in results.items():
        assert stats["rate"] == 1.0, f"Parity failure for {name}: {stats}"