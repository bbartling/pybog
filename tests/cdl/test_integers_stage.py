"""Integers.Stage: offline hysteretic stage count with holdDuration."""

from __future__ import annotations

import pytest

from bog_builder.cdl import import_cdl_json
from bog_builder.cdl.mapping import coverage_summary, lookup_cdl_mapping, unmapped_cdl_classes
from bog_builder.cdl.timed_simulator import timed_graph_from_builder

CDL = "Buildings.Controls.OBC.CDL.Integers.Stage"


def _doc(*, n: int = 4, hold: float = 0.0, h: float | None = None, pre_y: int = 0) -> dict:
    params: dict = {"n": n, "holdDuration": hold, "pre_y_start": pre_y}
    if h is not None:
        params["h"] = h
    return {
        "name": "stage",
        "inputs": [{"name": "u", "type": "real"}],
        "outputs": [{"name": "y", "type": "integer"}],
        "blocks": [{"id": "sta", "class": CDL, "parameters": params}],
        "connections": [
            {"from": "u", "to": "sta.u"},
            {"from": "sta.y", "to": "y"},
        ],
    }


def test_stage_is_mapped_offline() -> None:
    assert CDL not in unmapped_cdl_classes()
    mapping = lookup_cdl_mapping(CDL)
    assert mapping is not None and mapping.offline_only
    assert mapping.kitcontrol_type == "cdlSim:Stage"
    summary = coverage_summary()
    assert summary["mapped"] >= 123
    assert summary["unsupported"] <= 9


def test_stage_zero_hold_tracks_thresholds() -> None:
    builder = import_cdl_json(_doc(n=4, hold=0.0, h=0.0))
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    # thresholds at 0, 0.25, 0.5, 0.75 → y in {0,1,2,3,4}
    assert graph.evaluate({"u": 0.0})["sta"]["out"] == pytest.approx(0.0)
    graph.advance(0.1)
    assert graph.evaluate({"u": 0.1})["sta"]["out"] == pytest.approx(1.0)
    graph.advance(0.1)
    assert graph.evaluate({"u": 0.3})["sta"]["out"] == pytest.approx(2.0)
    graph.advance(0.1)
    assert graph.evaluate({"u": 0.6})["sta"]["out"] == pytest.approx(3.0)
    graph.advance(0.1)
    assert graph.evaluate({"u": 0.8})["sta"]["out"] == pytest.approx(4.0)


def test_stage_hold_blocks_immediate_change() -> None:
    builder = import_cdl_json(_doc(n=4, hold=5.0, h=0.0, pre_y=0))
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    # At t=0 with hold=5, tNext=5 so first update waits.
    assert graph.evaluate({"u": 0.9})["sta"]["out"] == pytest.approx(0.0)
    graph.advance(4.0)
    assert graph.evaluate({"u": 0.9})["sta"]["out"] == pytest.approx(0.0)
    graph.advance(1.0)
    assert graph.evaluate({"u": 0.9})["sta"]["out"] == pytest.approx(4.0)


def test_stage_cannot_save(tmp_path) -> None:
    with pytest.raises(ValueError, match="cdlSim"):
        import_cdl_json(_doc()).save(str(tmp_path / "stage.bog"))
