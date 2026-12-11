"""Logical.VariablePulse: offline width-from-u boolean pulse."""

from __future__ import annotations

import pytest

from bog_builder.cdl import import_cdl_json
from bog_builder.cdl.mapping import coverage_summary, lookup_cdl_mapping, unmapped_cdl_classes
from bog_builder.cdl.timed_simulator import timed_graph_from_builder

CDL = "Buildings.Controls.OBC.CDL.Logical.VariablePulse"


def _doc(*, period: float = 2.0, min_hold: float = 0.0, delta_u: float = 0.01) -> dict:
    return {
        "name": "variable_pulse",
        "inputs": [{"name": "u", "type": "real", "default": 0.0}],
        "outputs": [{"name": "y", "type": "boolean"}],
        "blocks": [
            {
                "id": "vp",
                "class": CDL,
                "parameters": {
                    "period": period,
                    "minTruFalHol": min_hold,
                    "deltaU": delta_u,
                },
            }
        ],
        "connections": [
            {"from": "u", "to": "vp.u"},
            {"from": "vp.y", "to": "y"},
        ],
    }


def test_variable_pulse_is_mapped_offline() -> None:
    assert CDL not in unmapped_cdl_classes()
    mapping = lookup_cdl_mapping(CDL)
    assert mapping is not None and mapping.offline_only
    assert mapping.kitcontrol_type == "cdlSim:VariablePulse"
    summary = coverage_summary()
    assert summary["mapped"] >= 126
    assert summary["unsupported"] <= 6


def test_variable_pulse_half_duty() -> None:
    builder = import_cdl_json(_doc(period=2.0, min_hold=0.0))
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    # u=0.5 → true on [0,1) of each 2s period
    assert graph.evaluate({"u": 0.5})["vp"]["out"] is True
    graph.advance(0.5)
    assert graph.evaluate({"u": 0.5})["vp"]["out"] is True
    graph.advance(0.6)
    assert graph.evaluate({"u": 0.5})["vp"]["out"] is False
    graph.advance(0.9)
    assert graph.evaluate({"u": 0.5})["vp"]["out"] is True


def test_variable_pulse_extremes() -> None:
    builder = import_cdl_json(_doc(period=1.0, min_hold=0.0))
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    assert graph.evaluate({"u": 0.0})["vp"]["out"] is False
    graph.advance(0.5)
    assert graph.evaluate({"u": 1.0})["vp"]["out"] is True


def test_variable_pulse_cannot_save(tmp_path) -> None:
    with pytest.raises(ValueError, match="cdlSim"):
        import_cdl_json(_doc()).save(str(tmp_path / "vp.bog"))
