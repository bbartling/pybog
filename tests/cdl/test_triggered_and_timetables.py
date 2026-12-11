"""Discrete TriggeredMax/MovingMean + Integers/Logical TimeTable offline."""

from __future__ import annotations

import pytest

from bog_builder.cdl import import_cdl_json
from bog_builder.cdl.mapping import coverage_summary, lookup_cdl_mapping, unmapped_cdl_classes
from bog_builder.cdl.timed_simulator import timed_graph_from_builder

MAX = "Buildings.Controls.OBC.CDL.Discrete.TriggeredMax"
MEAN = "Buildings.Controls.OBC.CDL.Discrete.TriggeredMovingMean"
INT_TT = "Buildings.Controls.OBC.CDL.Integers.Sources.TimeTable"
LOG_TT = "Buildings.Controls.OBC.CDL.Logical.Sources.TimeTable"


@pytest.mark.parametrize(
    "cdl,kit",
    [
        (MAX, "cdlSim:TriggeredMax"),
        (MEAN, "cdlSim:TriggeredMovingMean"),
        (INT_TT, "cdlSim:PeriodicTimeTable"),
        (LOG_TT, "cdlSim:PeriodicBooleanTimeTable"),
    ],
)
def test_classes_are_mapped_offline(cdl: str, kit: str) -> None:
    assert cdl not in unmapped_cdl_classes()
    mapping = lookup_cdl_mapping(cdl)
    assert mapping is not None and mapping.offline_only
    assert mapping.kitcontrol_type == kit
    summary = coverage_summary()
    assert summary["total"] == 132
    assert summary["mapped"] >= 121
    assert summary["unsupported"] <= 11


def test_triggered_max_tracks_abs_on_rising_edge() -> None:
    doc = {
        "name": "tmax",
        "inputs": [
            {"name": "u", "type": "real"},
            {"name": "trigger", "type": "boolean"},
        ],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [{"id": "m", "class": MAX, "parameters": {}}],
        "connections": [
            {"from": "u", "to": "m.u"},
            {"from": "trigger", "to": "m.trigger"},
            {"from": "m.y", "to": "y"},
        ],
    }
    graph = timed_graph_from_builder(import_cdl_json(doc))
    graph.reset(0.0)
    assert graph.evaluate({"u": 1.0, "trigger": False})["m"]["out"] == pytest.approx(1.0)
    graph.advance(1.0)
    assert graph.evaluate({"u": -3.0, "trigger": True})["m"]["out"] == pytest.approx(3.0)
    graph.advance(1.0)
    assert graph.evaluate({"u": -3.0, "trigger": True})["m"]["out"] == pytest.approx(3.0)
    graph.advance(1.0)
    assert graph.evaluate({"u": 0.5, "trigger": False})["m"]["out"] == pytest.approx(3.0)
    graph.advance(1.0)
    assert graph.evaluate({"u": 4.0, "trigger": True})["m"]["out"] == pytest.approx(4.0)


def test_triggered_moving_mean_window() -> None:
    doc = {
        "name": "tmean",
        "inputs": [
            {"name": "u", "type": "real"},
            {"name": "trigger", "type": "boolean"},
        ],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [{"id": "m", "class": MEAN, "parameters": {"n": 2}}],
        "connections": [
            {"from": "u", "to": "m.u"},
            {"from": "trigger", "to": "m.trigger"},
            {"from": "m.y", "to": "y"},
        ],
    }
    graph = timed_graph_from_builder(import_cdl_json(doc))
    graph.reset(0.0)
    # Initial sample
    assert graph.evaluate({"u": 2.0, "trigger": False})["m"]["out"] == pytest.approx(2.0)
    graph.advance(1.0)
    assert graph.evaluate({"u": 4.0, "trigger": True})["m"]["out"] == pytest.approx(3.0)
    graph.advance(1.0)
    # Need a falling edge before the next rising sample
    assert graph.evaluate({"u": 4.0, "trigger": False})["m"]["out"] == pytest.approx(3.0)
    graph.advance(1.0)
    assert graph.evaluate({"u": 6.0, "trigger": True})["m"]["out"] == pytest.approx(5.0)


def test_integer_timetable_periodic() -> None:
    doc = {
        "name": "itt",
        "inputs": [],
        "outputs": [{"name": "y", "type": "integer"}],
        "blocks": [
            {
                "id": "t",
                "class": INT_TT,
                "parameters": {"table": [[0, 1], [1, 2]], "period": 2.0},
            }
        ],
        "connections": [{"from": "t.y", "to": "y"}],
    }
    graph = timed_graph_from_builder(import_cdl_json(doc))
    graph.reset(0.0)
    assert graph.evaluate({})["t"]["out"] == pytest.approx(1.0)
    graph.advance(1.0)
    assert graph.evaluate({})["t"]["out"] == pytest.approx(2.0)
    graph.advance(1.0)  # wrap
    assert graph.evaluate({})["t"]["out"] == pytest.approx(1.0)


def test_logical_timetable_boolean() -> None:
    doc = {
        "name": "ltt",
        "inputs": [],
        "outputs": [{"name": "y", "type": "boolean"}],
        "blocks": [
            {
                "id": "t",
                "class": LOG_TT,
                "parameters": {"table": [[0, 0], [1, 1]], "period": 2.0},
            }
        ],
        "connections": [{"from": "t.y", "to": "y"}],
    }
    b = import_cdl_json(doc)
    assert b._components["t"]["type"] == "cdlSim:PeriodicBooleanTimeTable"
    graph = timed_graph_from_builder(b)
    graph.reset(0.0)
    assert graph.evaluate({})["t"]["out"] is False
    graph.advance(1.0)
    assert graph.evaluate({})["t"]["out"] is True


def test_triggered_max_cannot_save(tmp_path) -> None:
    doc = {
        "name": "tmax",
        "inputs": [
            {"name": "u", "type": "real"},
            {"name": "trigger", "type": "boolean"},
        ],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [{"id": "m", "class": MAX, "parameters": {}}],
        "connections": [
            {"from": "u", "to": "m.u"},
            {"from": "trigger", "to": "m.trigger"},
            {"from": "m.y", "to": "y"},
        ],
    }
    with pytest.raises(ValueError, match="cdlSim"):
        import_cdl_json(doc).save(str(tmp_path / "tmax.bog"))
