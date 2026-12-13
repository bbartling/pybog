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


def test_integer_timetable_multi_column_wires_both_outputs() -> None:
    """Two value columns: y[1] and y[2] (and y1/y2) carry distinct series."""
    doc = {
        "name": "itt2",
        "inputs": [],
        "outputs": [
            {"name": "a", "type": "integer"},
            {"name": "b", "type": "integer"},
        ],
        "blocks": [
            {
                "id": "t",
                "class": INT_TT,
                "parameters": {
                    "table": [[0, 1, 10], [1, 2, 20]],
                    "period": 2.0,
                },
            }
        ],
        "connections": [
            {"from": "t.y[1]", "to": "a"},
            {"from": "t.y[2]", "to": "b"},
        ],
    }
    builder = import_cdl_json(doc)
    assert builder._components["t"]["properties"]["nout"] == 2
    links = {(lnk["source_name"], lnk["source_slot"], lnk["target_name"]) for lnk in builder._links}
    assert ("t", "y1", "a") in links
    assert ("t", "y2", "b") in links
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    out = graph.evaluate({})
    assert out["t"]["y1"] == pytest.approx(1.0)
    assert out["t"]["y2"] == pytest.approx(10.0)
    assert out["a"]["out"] == pytest.approx(1.0)
    assert out["b"]["out"] == pytest.approx(10.0)
    graph.advance(1.0)
    out = graph.evaluate({})
    assert out["t"]["y1"] == pytest.approx(2.0)
    assert out["t"]["y2"] == pytest.approx(20.0)
    # Just before wrap and after wrap.
    graph.advance(0.999)
    out = graph.evaluate({})
    assert out["t"]["y1"] == pytest.approx(2.0)
    assert out["t"]["y2"] == pytest.approx(20.0)
    graph.advance(0.001)
    out = graph.evaluate({})
    assert out["t"]["y1"] == pytest.approx(1.0)
    assert out["t"]["y2"] == pytest.approx(10.0)


def test_logical_timetable_multi_column() -> None:
    doc = {
        "name": "ltt2",
        "inputs": [],
        "outputs": [
            {"name": "a", "type": "boolean"},
            {"name": "b", "type": "boolean"},
        ],
        "blocks": [
            {
                "id": "t",
                "class": LOG_TT,
                "parameters": {
                    "table": [[0, 0, 1], [1, 1, 0]],
                    "period": 2.0,
                },
            }
        ],
        "connections": [
            {"from": "t.y1", "to": "a"},
            {"from": "t.y2", "to": "b"},
        ],
    }
    graph = timed_graph_from_builder(import_cdl_json(doc))
    graph.reset(0.0)
    out = graph.evaluate({})
    assert out["t"]["y1"] is False
    assert out["t"]["y2"] is True
    graph.advance(1.0)
    out = graph.evaluate({})
    assert out["t"]["y1"] is True
    assert out["t"]["y2"] is False


def test_timetable_rejects_ragged_rows() -> None:
    doc = {
        "name": "bad",
        "inputs": [],
        "outputs": [{"name": "y", "type": "integer"}],
        "blocks": [
            {
                "id": "t",
                "class": INT_TT,
                "parameters": {"table": [[0, 1], [1, 2, 3]], "period": 2.0},
            }
        ],
        "connections": [{"from": "t.y", "to": "y"}],
    }
    with pytest.raises(ValueError, match="share one width"):
        import_cdl_json(doc)


def test_timetable_rejects_out_of_range_index() -> None:
    doc = {
        "name": "oor",
        "inputs": [],
        "outputs": [{"name": "y", "type": "integer"}],
        "blocks": [
            {
                "id": "t",
                "class": INT_TT,
                "parameters": {"table": [[0, 1, 2], [1, 3, 4]], "period": 2.0},
            }
        ],
        "connections": [{"from": "t.y[3]", "to": "y"}],
    }
    with pytest.raises(ValueError, match=r"y1\.\.y2"):
        import_cdl_json(doc)


@pytest.mark.parametrize("nout", [1, 2, 10, 11])
@pytest.mark.parametrize("indexed", [True, False])
def test_timetable_wires_last_column_for_valid_widths(nout: int, indexed: bool) -> None:
    row0 = [0.0] + [float(i) for i in range(1, nout + 1)]
    row1 = [1.0] + [float(i + 10) for i in range(1, nout + 1)]
    last = f"y[{nout}]" if indexed else f"y{nout}"
    doc = {
        "name": f"w{nout}",
        "inputs": [],
        "outputs": [{"name": "y", "type": "integer"}],
        "blocks": [
            {
                "id": "t",
                "class": INT_TT,
                "parameters": {"table": [row0, row1], "period": 2.0},
            }
        ],
        "connections": [{"from": f"t.{last}", "to": "y"}],
    }
    builder = import_cdl_json(doc, dev_note=False)
    assert builder._components["t"]["properties"]["nout"] == nout
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    assert graph.evaluate({})["y"]["out"] == pytest.approx(float(nout))
    graph.advance(1.0)
    assert graph.evaluate({})["y"]["out"] == pytest.approx(float(nout + 10))


def test_integer_timetable_rejects_non_integer_value() -> None:
    doc = {
        "name": "frac",
        "inputs": [],
        "outputs": [{"name": "y", "type": "integer"}],
        "blocks": [
            {
                "id": "t",
                "class": INT_TT,
                "parameters": {"table": [[0, 2.4], [1, 1]], "period": 2.0},
            }
        ],
        "connections": [{"from": "t.y", "to": "y"}],
    }
    with pytest.raises(ValueError, match=r"table\[1, 2\] = 2\.4"):
        import_cdl_json(doc)


def test_logical_timetable_rejects_non_boolean_value() -> None:
    doc = {
        "name": "fracb",
        "inputs": [],
        "outputs": [{"name": "y", "type": "boolean"}],
        "blocks": [
            {
                "id": "t",
                "class": LOG_TT,
                "parameters": {"table": [[0, 0.4], [1, 1]], "period": 2.0},
            }
        ],
        "connections": [{"from": "t.y", "to": "y"}],
    }
    with pytest.raises(ValueError, match=r"table\[1, 2\] = 0\.4"):
        import_cdl_json(doc)


def test_timetable_rejects_nonzero_first_timestamp_and_period_edge() -> None:
    with pytest.raises(ValueError, match="first timestamp must be 0"):
        import_cdl_json(
            {
                "name": "t0",
                "inputs": [],
                "outputs": [{"name": "y", "type": "integer"}],
                "blocks": [
                    {
                        "id": "t",
                        "class": INT_TT,
                        "parameters": {"table": [[0.1, 1], [1, 2]], "period": 2.0},
                    }
                ],
                "connections": [{"from": "t.y", "to": "y"}],
            }
        )
    with pytest.raises(ValueError, match="smaller than period"):
        import_cdl_json(
            {
                "name": "tlast",
                "inputs": [],
                "outputs": [{"name": "y", "type": "integer"}],
                "blocks": [
                    {
                        "id": "t",
                        "class": INT_TT,
                        "parameters": {"table": [[0, 1], [2, 2]], "period": 2.0},
                    }
                ],
                "connections": [{"from": "t.y", "to": "y"}],
            }
        )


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
