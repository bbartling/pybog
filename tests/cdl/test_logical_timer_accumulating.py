"""Logical.TimerAccumulating: offline cdlSim accumulated on-time with reset."""

from __future__ import annotations

import pytest

from bog_builder.cdl import import_cdl_json
from bog_builder.cdl.mapping import coverage_summary, lookup_cdl_mapping, unmapped_cdl_classes
from bog_builder.cdl.timed_simulator import timed_graph_from_builder

CDL = "Buildings.Controls.OBC.CDL.Logical.TimerAccumulating"


def _doc(*, t: float = 0.0) -> dict:
    return {
        "name": "logical_timer_accumulating",
        "inputs": [
            {"name": "u", "type": "boolean", "default": False},
            {"name": "reset", "type": "boolean", "default": False},
        ],
        "outputs": [
            {"name": "y", "type": "real"},
            {"name": "passed", "type": "boolean"},
        ],
        "blocks": [
            {
                "id": "tim",
                "class": CDL,
                "parameters": {"t": t},
            }
        ],
        "connections": [
            {"from": "u", "to": "tim.u"},
            {"from": "reset", "to": "tim.reset"},
            {"from": "tim.y", "to": "y"},
            {"from": "tim.passed", "to": "passed"},
        ],
    }


def test_timer_accumulating_is_mapped_offline() -> None:
    assert CDL not in unmapped_cdl_classes()
    mapping = lookup_cdl_mapping(CDL)
    assert mapping is not None and mapping.supported
    assert mapping.offline_only
    assert mapping.kitcontrol_type == "cdlSim:TimerAccumulating"
    summary = coverage_summary()
    assert summary["total"] == 132
    assert summary["unsupported"] <= 20
    assert summary["offline_only"] >= 9
    assert summary["mapped"] >= 113


def test_timer_accumulating_accumulates_across_pulses() -> None:
    """Match OBC TimerAccumulating.js: y holds across off periods until reset."""
    builder = import_cdl_json(_doc(t=0.0))
    assert builder._components["tim"]["type"] == "cdlSim:TimerAccumulating"
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)

    # t=0 initial, u false → y=0
    out = graph.evaluate({"u": False, "reset": False})
    assert out["tim"]["y"] == pytest.approx(0.0)
    assert out["tim"]["passed"] is True  # t <= 0
    assert out["passed"]["out"] is True
    graph.advance(1.0)

    # t=1: u rises → start timing
    out = graph.evaluate({"u": True, "reset": False})
    assert out["tim"]["y"] == pytest.approx(0.0)
    graph.advance(1.0)

    # t=2: still on → y ≈ 1
    out = graph.evaluate({"u": True, "reset": False})
    assert out["tim"]["y"] == pytest.approx(1.0)
    graph.advance(1.0)

    # t=3: u falls → freeze yAcc at 2
    out = graph.evaluate({"u": False, "reset": False})
    assert out["tim"]["y"] == pytest.approx(2.0)
    graph.advance(1.0)

    # t=4: still off → hold
    out = graph.evaluate({"u": False, "reset": False})
    assert out["tim"]["y"] == pytest.approx(2.0)
    graph.advance(1.0)

    # t=5: u rises again → resume from 2
    out = graph.evaluate({"u": True, "reset": False})
    assert out["tim"]["y"] == pytest.approx(2.0)
    graph.advance(1.0)

    # t=6: still on → y ≈ 3
    out = graph.evaluate({"u": True, "reset": False})
    assert out["tim"]["y"] == pytest.approx(3.0)
    assert out["y"]["out"] == pytest.approx(3.0)


def test_timer_accumulating_threshold_and_reset() -> None:
    builder = import_cdl_json(_doc(t=2.0))
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)

    out = graph.evaluate({"u": False, "reset": False})
    assert out["tim"]["passed"] is False
    graph.advance(1.0)

    out = graph.evaluate({"u": True, "reset": False})
    assert out["tim"]["y"] == pytest.approx(0.0)
    assert out["tim"]["passed"] is False
    graph.advance(1.0)

    out = graph.evaluate({"u": True, "reset": False})
    assert out["tim"]["y"] == pytest.approx(1.0)
    assert out["tim"]["passed"] is False
    graph.advance(1.0)

    out = graph.evaluate({"u": True, "reset": False})
    assert out["tim"]["y"] == pytest.approx(2.0)
    assert out["tim"]["passed"] is True
    graph.advance(1.0)

    # Rising reset clears accumulator and passed
    out = graph.evaluate({"u": True, "reset": True})
    assert out["tim"]["y"] == pytest.approx(0.0)
    assert out["tim"]["passed"] is False


def test_timer_accumulating_cannot_save_stock_archive(tmp_path) -> None:
    builder = import_cdl_json(_doc())
    with pytest.raises(ValueError, match="cdlSim"):
        builder.save(str(tmp_path / "timer_accumulating.bog"))
