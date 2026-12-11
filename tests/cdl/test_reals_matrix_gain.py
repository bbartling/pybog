"""Reals.MatrixGain: stock multiply-add rows for y = K u."""

from __future__ import annotations

from bog_builder.bog_inspect import assert_valid_bog
from bog_builder.cdl import import_cdl_json
from bog_builder.cdl.mapping import coverage_summary, lookup_cdl_mapping, unmapped_cdl_classes
from bog_builder.cdl.timed_simulator import timed_graph_from_builder

CDL = "Buildings.Controls.OBC.CDL.Reals.MatrixGain"


def _doc(k: list[list[float]]) -> dict:
    nin = len(k[0])
    nout = len(k)
    return {
        "name": "reals_matrix_gain",
        "inputs": [{"name": f"u{i}", "type": "real", "default": 0.0} for i in range(1, nin + 1)],
        "outputs": [{"name": f"y{i}", "type": "real"} for i in range(1, nout + 1)],
        "blocks": [{"id": "mg", "class": CDL, "parameters": {"K": k}}],
        "connections": (
            [{"from": f"u{i}", "to": f"mg.u{i}"} for i in range(1, nin + 1)]
            + [{"from": f"mg.y{i}", "to": f"y{i}"} for i in range(1, nout + 1)]
        ),
    }


def test_matrix_gain_is_mapped() -> None:
    assert CDL not in unmapped_cdl_classes()
    mapping = lookup_cdl_mapping(CDL)
    assert mapping is not None and mapping.supported
    assert not mapping.offline_only
    summary = coverage_summary()
    assert summary["mapped"] >= 112
    assert summary["unsupported"] <= 20
    assert summary["total"] == 132


def test_matrix_gain_2x2_identity_saves_and_simulates(tmp_path) -> None:
    builder = import_cdl_json(_doc([[1.0, 0.0], [0.0, 1.0]]))
    out = tmp_path / "matrix_gain.bog"
    builder.save(str(out))
    assert_valid_bog(out)
    assert "cdlSim" not in out.read_bytes().decode("latin-1", errors="ignore")

    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    result = graph.evaluate({"u1": 3.0, "u2": 5.0})
    assert result["y1"]["out"] == 3.0
    assert result["y2"]["out"] == 5.0


def test_matrix_gain_weighted_rows() -> None:
    # y1 = 2*u1 + 3*u2; y2 = 4*u1 + 5*u2
    builder = import_cdl_json(_doc([[2.0, 3.0], [4.0, 5.0]]))
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    result = graph.evaluate({"u1": 1.0, "u2": 2.0})
    assert result["y1"]["out"] == 8.0
    assert result["y2"]["out"] == 14.0
