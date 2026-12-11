"""Integers.Change: offline cdlSim lowering with y / up / down."""

from __future__ import annotations

import pytest

from bog_builder.cdl import import_cdl_json
from bog_builder.cdl.mapping import coverage_summary, lookup_cdl_mapping, unmapped_cdl_classes
from bog_builder.cdl.timed_simulator import timed_graph_from_builder

CDL = "Buildings.Controls.OBC.CDL.Integers.Change"


def _doc(*, pre_u_start: int = 0) -> dict:
    return {
        "name": "integers_change",
        "inputs": [{"name": "u", "type": "integer", "default": 0}],
        "outputs": [
            {"name": "y", "type": "boolean"},
            {"name": "up", "type": "boolean"},
            {"name": "down", "type": "boolean"},
        ],
        "blocks": [
            {
                "id": "cha",
                "class": CDL,
                "parameters": {"pre_u_start": pre_u_start},
            }
        ],
        "connections": [
            {"from": "u", "to": "cha.u"},
            {"from": "cha.y", "to": "y"},
            {"from": "cha.up", "to": "up"},
            {"from": "cha.down", "to": "down"},
        ],
    }


def test_integers_change_is_no_longer_unmapped() -> None:
    assert CDL not in unmapped_cdl_classes()
    mapping = lookup_cdl_mapping(CDL)
    assert mapping is not None and mapping.supported
    assert mapping.offline_only
    assert mapping.kitcontrol_type == "cdlSim:IntegerChange"
    summary = coverage_summary()
    assert summary["total"] == 132
    assert summary["unsupported"] <= 22
    assert summary["offline_only"] >= 7
    assert CDL not in unmapped_cdl_classes()


def test_integers_change_import_and_trajectory() -> None:
    builder = import_cdl_json(_doc(pre_u_start=0))
    assert builder._components["cha"]["type"] == "cdlSim:IntegerChange"
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)

    # Match OBC Change.js: compare to pre_u_start, then remember u.
    steps = [
        (0, False, False, False),
        (0, False, False, False),
        (2, True, True, False),
        (2, False, False, False),
        (-1, True, False, True),
        (-1, False, False, False),
    ]
    for u, y, up, down in steps:
        out = graph.evaluate({"u": float(u)})
        assert out["cha"]["y"] is y
        assert out["cha"]["up"] is up
        assert out["cha"]["down"] is down
        assert out["y"]["out"] is y
        assert out["up"]["out"] is up
        assert out["down"]["out"] is down
        graph.advance(1.0)


def test_integers_change_pre_u_start_seeds_first_compare() -> None:
    builder = import_cdl_json(_doc(pre_u_start=5))
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    out = graph.evaluate({"u": 5.0})
    assert out["cha"]["y"] is False
    assert out["cha"]["up"] is False
    assert out["cha"]["down"] is False
    graph.advance(1.0)
    out = graph.evaluate({"u": 3.0})
    assert out["cha"]["y"] is True
    assert out["cha"]["up"] is False
    assert out["cha"]["down"] is True


def test_integers_change_cannot_save_stock_archive(tmp_path) -> None:
    builder = import_cdl_json(_doc())
    with pytest.raises(ValueError, match="cdlSim"):
        builder.save(str(tmp_path / "integers_change.bog"))
