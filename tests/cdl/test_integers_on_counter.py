"""Integers.OnCounter: offline cdlSim rising-edge counter with y_start reset."""

from __future__ import annotations

import pytest

from bog_builder.cdl import import_cdl_json
from bog_builder.cdl.mapping import coverage_summary, lookup_cdl_mapping, unmapped_cdl_classes
from bog_builder.cdl.timed_simulator import timed_graph_from_builder

CDL = "Buildings.Controls.OBC.CDL.Integers.OnCounter"


def _doc(*, y_start: int = 0) -> dict:
    return {
        "name": "integers_on_counter",
        "inputs": [
            {"name": "trigger", "type": "boolean", "default": False},
            {"name": "reset", "type": "boolean", "default": False},
        ],
        "outputs": [{"name": "y", "type": "integer"}],
        "blocks": [
            {
                "id": "cnt",
                "class": CDL,
                "parameters": {"y_start": y_start},
            }
        ],
        "connections": [
            {"from": "trigger", "to": "cnt.trigger"},
            {"from": "reset", "to": "cnt.reset"},
            {"from": "cnt.y", "to": "y"},
        ],
    }


def test_on_counter_is_mapped_offline() -> None:
    assert CDL not in unmapped_cdl_classes()
    mapping = lookup_cdl_mapping(CDL)
    assert mapping is not None and mapping.supported
    assert mapping.offline_only
    assert mapping.kitcontrol_type == "cdlSim:OnCounter"
    summary = coverage_summary()
    assert summary["total"] == 132
    assert summary["unsupported"] <= 19
    assert summary["offline_only"] >= 10
    assert summary["mapped"] >= 114


def test_on_counter_increments_on_rising_trigger() -> None:
    builder = import_cdl_json(_doc(y_start=0))
    assert builder._components["cnt"]["type"] == "cdlSim:OnCounter"
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)

    out = graph.evaluate({"trigger": False, "reset": False})
    assert out["cnt"]["out"] == pytest.approx(0.0)
    graph.advance(1.0)

    out = graph.evaluate({"trigger": True, "reset": False})
    assert out["cnt"]["out"] == pytest.approx(1.0)
    graph.advance(1.0)

    # Held high: no further increment
    out = graph.evaluate({"trigger": True, "reset": False})
    assert out["cnt"]["out"] == pytest.approx(1.0)
    graph.advance(1.0)

    out = graph.evaluate({"trigger": False, "reset": False})
    assert out["cnt"]["out"] == pytest.approx(1.0)
    graph.advance(1.0)

    out = graph.evaluate({"trigger": True, "reset": False})
    assert out["cnt"]["out"] == pytest.approx(2.0)
    assert out["y"]["out"] == pytest.approx(2.0)


def test_on_counter_reset_reloads_y_start() -> None:
    builder = import_cdl_json(_doc(y_start=5))
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)

    out = graph.evaluate({"trigger": True, "reset": False})
    assert out["cnt"]["out"] == pytest.approx(6.0)
    graph.advance(1.0)

    out = graph.evaluate({"trigger": False, "reset": False})
    assert out["cnt"]["out"] == pytest.approx(6.0)
    graph.advance(1.0)

    out = graph.evaluate({"trigger": False, "reset": True})
    assert out["cnt"]["out"] == pytest.approx(5.0)
    graph.advance(1.0)

    # Reset wins over simultaneous rising trigger
    out = graph.evaluate({"trigger": True, "reset": False})
    assert out["cnt"]["out"] == pytest.approx(6.0)
    graph.advance(1.0)
    out = graph.evaluate({"trigger": False, "reset": False})
    graph.advance(1.0)
    out = graph.evaluate({"trigger": True, "reset": True})
    assert out["cnt"]["out"] == pytest.approx(5.0)


def test_on_counter_cannot_save_stock_archive(tmp_path) -> None:
    builder = import_cdl_json(_doc())
    with pytest.raises(ValueError, match="cdlSim"):
        builder.save(str(tmp_path / "on_counter.bog"))
