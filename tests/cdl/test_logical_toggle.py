"""Logical.Toggle: offline cdlSim rising-edge toggle with level clear."""

from __future__ import annotations

import pytest

from bog_builder.cdl import import_cdl_json
from bog_builder.cdl.mapping import coverage_summary, lookup_cdl_mapping, unmapped_cdl_classes
from bog_builder.cdl.timed_simulator import timed_graph_from_builder

CDL = "Buildings.Controls.OBC.CDL.Logical.Toggle"


def _doc() -> dict:
    return {
        "name": "logical_toggle",
        "inputs": [
            {"name": "u", "type": "boolean", "default": False},
            {"name": "clr", "type": "boolean", "default": False},
        ],
        "outputs": [{"name": "y", "type": "boolean"}],
        "blocks": [{"id": "tog", "class": CDL, "parameters": {}}],
        "connections": [
            {"from": "u", "to": "tog.u"},
            {"from": "clr", "to": "tog.clr"},
            {"from": "tog.y", "to": "y"},
        ],
    }


def test_toggle_is_mapped_offline() -> None:
    assert CDL not in unmapped_cdl_classes()
    mapping = lookup_cdl_mapping(CDL)
    assert mapping is not None and mapping.supported
    assert mapping.offline_only
    assert mapping.kitcontrol_type == "cdlSim:Toggle"
    summary = coverage_summary()
    assert summary["total"] == 132
    assert summary["unsupported"] <= 18
    assert summary["offline_only"] >= 11
    assert summary["mapped"] >= 115


def test_toggle_rises_flip_and_level_clear() -> None:
    builder = import_cdl_json(_doc())
    assert builder._components["tog"]["type"] == "cdlSim:Toggle"
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)

    # Initial: y follows u when clr is false
    out = graph.evaluate({"u": False, "clr": False})
    assert out["tog"]["out"] is False
    graph.advance(1.0)

    out = graph.evaluate({"u": True, "clr": False})
    assert out["tog"]["out"] is True
    graph.advance(1.0)

    # Held high: no further toggle
    out = graph.evaluate({"u": True, "clr": False})
    assert out["tog"]["out"] is True
    graph.advance(1.0)

    out = graph.evaluate({"u": False, "clr": False})
    assert out["tog"]["out"] is True
    graph.advance(1.0)

    # Rising again: flip off
    out = graph.evaluate({"u": True, "clr": False})
    assert out["tog"]["out"] is False
    graph.advance(1.0)

    out = graph.evaluate({"u": False, "clr": False})
    assert out["tog"]["out"] is False
    graph.advance(1.0)

    out = graph.evaluate({"u": True, "clr": False})
    assert out["tog"]["out"] is True
    graph.advance(1.0)

    # Level clear forces false
    out = graph.evaluate({"u": True, "clr": True})
    assert out["tog"]["out"] is False
    assert out["y"]["out"] is False


def test_toggle_cannot_save_stock_archive(tmp_path) -> None:
    builder = import_cdl_json(_doc())
    with pytest.raises(ValueError, match="cdlSim"):
        builder.save(str(tmp_path / "toggle.bog"))
