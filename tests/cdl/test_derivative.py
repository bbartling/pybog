"""CDL Derivative import, stock emit, and official-algorithm replay."""

from __future__ import annotations

import zipfile
from pathlib import Path

from bog_builder.cdl import import_cdl_json
from bog_builder.cdl.derivative import DerivativeState
from bog_builder.cdl.timed_simulator import timed_graph_from_builder

REPO = Path(__file__).resolve().parents[2]
DOCS = REPO / "validation" / "cdl_documents"


def test_derivative_step_matches_official_init() -> None:
    state = DerivativeState(y_start=0.0)
    # k=2, T=0.1, u=0 at first call: x = u - (T * y_start) / k = 0, y = 0
    y = state.step(u=0.0, k=2.0, t_const=0.1, dt=0.01)
    assert abs(y) <= 1e-12


def test_lbnl_derivative_import_emits_stock_and_simulates() -> None:
    document = (DOCS / "reals_validation_derivative.json").read_text(encoding="utf-8")
    import json

    builder = import_cdl_json(json.loads(document))
    assert builder._components["der1"]["type"] == "kitControl:Derivative"
    assert builder._sim_types["der1"] == "cdlSim:Derivative"
    assert builder._components["modTim"]["type"] == "cdlSim:CivilTime"
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    graph.last_dt = 0.01
    out = graph.evaluate()
    assert "out" in out["der1"]
    assert "out" in out["der2"]


def test_elementary_derivative_source_saves_without_cdlsim(tmp_path: Path) -> None:
    document = {
        "name": "reals_derivative",
        "inputs": [{"name": "u", "type": "real", "default": 1.0}],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [
            {
                "id": "der1",
                "class": "Buildings.Controls.OBC.CDL.Reals.Derivative",
                "parameters": {"y_start": 0},
            }
        ],
        "connections": [{"from": "u", "to": "der1.u"}, {"from": "der1", "to": "y"}],
    }
    builder = import_cdl_json(document)
    out = tmp_path / "reals_derivative.bog"
    builder.save(str(out))
    with zipfile.ZipFile(out) as zf:
        xml = zf.read("file.xml").decode("utf-8")
    assert "cdlSim" not in xml
    assert "kitControl:Derivative" in xml
