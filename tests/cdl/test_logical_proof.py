"""Logical.Proof: offline command/feedback lock-on/lock-off alarms."""

from __future__ import annotations

import pytest

from bog_builder.cdl import import_cdl_json
from bog_builder.cdl.mapping import coverage_summary, lookup_cdl_mapping, unmapped_cdl_classes
from bog_builder.cdl.timed_simulator import timed_graph_from_builder

CDL = "Buildings.Controls.OBC.CDL.Logical.Proof"


def _doc(*, debounce: float = 0.5, feedback: float = 1.0) -> dict:
    return {
        "name": "logical_proof",
        "inputs": [
            {"name": "u_s", "type": "boolean", "default": False},
            {"name": "u_m", "type": "boolean", "default": False},
        ],
        "outputs": [
            {"name": "yLocFal", "type": "boolean"},
            {"name": "yLocTru", "type": "boolean"},
        ],
        "blocks": [
            {
                "id": "prf",
                "class": CDL,
                "parameters": {"debounce": debounce, "feedbackDelay": feedback},
            }
        ],
        "connections": [
            {"from": "u_s", "to": "prf.u_s"},
            {"from": "u_m", "to": "prf.u_m"},
            {"from": "prf.yLocFal", "to": "yLocFal"},
            {"from": "prf.yLocTru", "to": "yLocTru"},
        ],
    }


def test_proof_is_mapped_offline() -> None:
    assert CDL not in unmapped_cdl_classes()
    mapping = lookup_cdl_mapping(CDL)
    assert mapping is not None and mapping.offline_only
    assert mapping.kitcontrol_type == "cdlSim:Proof"
    summary = coverage_summary()
    assert summary["mapped"] >= 127
    assert summary["unsupported"] <= 5


def test_proof_locked_false_when_commanded_on() -> None:
    builder = import_cdl_json(_doc(debounce=0.2, feedback=0.3))
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    # Command on, feedback stays off past feedback+debounce → yLocFal
    assert graph.evaluate({"u_s": True, "u_m": False})["prf"]["yLocFal"] is False
    graph.advance(0.6)
    out = graph.evaluate({"u_s": True, "u_m": False})
    assert out["prf"]["yLocFal"] is True
    assert out["prf"]["yLocTru"] is False
    assert out["yLocFal"]["out"] is True


def test_proof_clears_when_feedback_matches() -> None:
    builder = import_cdl_json(_doc(debounce=0.1, feedback=0.1))
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    graph.evaluate({"u_s": True, "u_m": False})
    graph.advance(0.3)
    assert graph.evaluate({"u_s": True, "u_m": False})["prf"]["yLocFal"] is True
    graph.advance(0.1)
    # Feedback catches up and stays; after debounce both clear
    graph.evaluate({"u_s": True, "u_m": True})
    graph.advance(0.15)
    out = graph.evaluate({"u_s": True, "u_m": True})
    assert out["prf"]["yLocFal"] is False
    assert out["prf"]["yLocTru"] is False


def test_proof_cannot_save(tmp_path) -> None:
    with pytest.raises(ValueError, match="cdlSim"):
        import_cdl_json(_doc()).save(str(tmp_path / "proof.bog"))
