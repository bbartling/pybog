"""Reals.Sort: offline sorted vector and 1-based indices."""

from __future__ import annotations

import pytest

from bog_builder.cdl import import_cdl_json
from bog_builder.cdl.mapping import coverage_summary, lookup_cdl_mapping, unmapped_cdl_classes
from bog_builder.cdl.timed_simulator import timed_graph_from_builder

CDL = "Buildings.Controls.OBC.CDL.Reals.Sort"


def _doc(*, nin: int = 3, ascending: bool = True) -> dict:
    return {
        "name": "reals_sort",
        "inputs": [{"name": f"u{i}", "type": "real", "default": 0.0} for i in range(1, nin + 1)],
        "outputs": (
            [{"name": f"y{i}", "type": "real"} for i in range(1, nin + 1)]
            + [{"name": f"yIdx{i}", "type": "integer"} for i in range(1, nin + 1)]
        ),
        "blocks": [
            {
                "id": "srt",
                "class": CDL,
                "parameters": {"nin": nin, "ascending": ascending},
            }
        ],
        "connections": (
            [{"from": f"u{i}", "to": f"srt.u{i}"} for i in range(1, nin + 1)]
            + [{"from": f"srt.y{i}", "to": f"y{i}"} for i in range(1, nin + 1)]
            + [{"from": f"srt.yIdx{i}", "to": f"yIdx{i}"} for i in range(1, nin + 1)]
        ),
    }


def test_sort_is_mapped_offline() -> None:
    assert CDL not in unmapped_cdl_classes()
    mapping = lookup_cdl_mapping(CDL)
    assert mapping is not None and mapping.offline_only
    assert mapping.kitcontrol_type == "cdlSim:Sort"
    summary = coverage_summary()
    assert summary["mapped"] >= 125
    assert summary["unsupported"] <= 7


def test_sort_ascending() -> None:
    builder = import_cdl_json(_doc(nin=3, ascending=True))
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    out = graph.evaluate({"u1": 3.0, "u2": 1.0, "u3": 2.0})
    assert out["srt"]["y1"] == pytest.approx(1.0)
    assert out["srt"]["y2"] == pytest.approx(2.0)
    assert out["srt"]["y3"] == pytest.approx(3.0)
    assert out["srt"]["yIdx1"] == pytest.approx(2.0)
    assert out["srt"]["yIdx2"] == pytest.approx(3.0)
    assert out["srt"]["yIdx3"] == pytest.approx(1.0)
    assert out["y1"]["out"] == pytest.approx(1.0)
    assert out["yIdx1"]["out"] == pytest.approx(2.0)


def test_sort_descending() -> None:
    builder = import_cdl_json(_doc(nin=3, ascending=False))
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    out = graph.evaluate({"u1": 3.0, "u2": 1.0, "u3": 2.0})
    assert out["srt"]["y1"] == pytest.approx(3.0)
    assert out["srt"]["yIdx1"] == pytest.approx(1.0)
    assert out["srt"]["y3"] == pytest.approx(1.0)
    assert out["srt"]["yIdx3"] == pytest.approx(2.0)


def test_sort_cannot_save(tmp_path) -> None:
    with pytest.raises(ValueError, match="cdlSim"):
        import_cdl_json(_doc()).save(str(tmp_path / "sort.bog"))
