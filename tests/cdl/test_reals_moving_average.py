"""Reals.MovingAverage: offline cdlSim windowed mean."""

from __future__ import annotations

import pytest

from bog_builder.cdl import import_cdl_json
from bog_builder.cdl.mapping import coverage_summary, lookup_cdl_mapping, unmapped_cdl_classes
from bog_builder.cdl.timed_simulator import timed_graph_from_builder

CDL = "Buildings.Controls.OBC.CDL.Reals.MovingAverage"


def _doc(*, delta: float = 2.0) -> dict:
    return {
        "name": "reals_moving_average",
        "inputs": [{"name": "u", "type": "real", "default": 0.0}],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [
            {
                "id": "avg",
                "class": CDL,
                "parameters": {"delta": delta},
            }
        ],
        "connections": [
            {"from": "u", "to": "avg.u"},
            {"from": "avg.y", "to": "y"},
        ],
    }


def test_moving_average_is_mapped_offline() -> None:
    assert CDL not in unmapped_cdl_classes()
    mapping = lookup_cdl_mapping(CDL)
    assert mapping is not None and mapping.offline_only
    assert mapping.kitcontrol_type == "cdlSim:MovingAverage"
    summary = coverage_summary()
    assert summary["total"] == 132
    assert summary["unsupported"] <= 21
    assert summary["offline_only"] >= 8
    assert summary["mapped"] >= 111
    assert CDL not in unmapped_cdl_classes()


def test_moving_average_constant_input_reaches_value() -> None:
    """After δ elapses, a constant u averages to itself (OBC-style integral window)."""
    builder = import_cdl_json(_doc(delta=2.0))
    assert builder._components["avg"]["type"] == "cdlSim:MovingAverage"
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    # Startup: advance with u=4 for 2.0 s (δ), then one more step in mode.
    for _ in range(20):
        out = graph.evaluate({"u": 4.0})
        graph.advance(0.1)
    # t = 2.0 after 20 steps of 0.1; mode should be on and y ≈ 4.
    assert abs(float(out["avg"]["y"]) - 4.0) < 0.05


def test_moving_average_step_change_lags_window() -> None:
    builder = import_cdl_json(_doc(delta=1.0))
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    for _ in range(15):
        graph.evaluate({"u": 0.0})
        graph.advance(0.1)
    # Hold 10 for one more second of window
    ys = []
    for _ in range(15):
        out = graph.evaluate({"u": 10.0})
        ys.append(float(out["avg"]["y"]))
        graph.advance(0.1)
    assert ys[0] < 5.0
    assert ys[-1] > 8.0


def test_moving_average_cannot_save_stock_archive(tmp_path) -> None:
    builder = import_cdl_json(_doc())
    with pytest.raises(ValueError, match="cdlSim"):
        builder.save(str(tmp_path / "moving_average.bog"))
