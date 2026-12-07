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


def test_integral_reset_parallel_links_feed_derivative_u() -> None:
    """cos drives intWitRes.u and y_reset_in; der1 must see non-zero u at t=0.1."""
    document = (DOCS / "reals_validation_derivative.json").read_text(encoding="utf-8")
    import json

    graph = timed_graph_from_builder(import_cdl_json(json.loads(document)))
    graph.reset(0.0)
    for _ in range(10):
        graph.advance(0.01)
    out = graph.evaluate()
    assert abs(float(out["der1"]["out"])) > 0.01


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


def test_derivative_consumer_sees_same_step_output() -> None:
    """A block fed by a Derivative must see the value evaluate() returns that step."""
    document = {
        "name": "der_gain",
        "inputs": [],
        "outputs": [],
        "blocks": [
            {
                "id": "ram",
                "class": "Buildings.Controls.OBC.CDL.Reals.Sources.Ramp",
                "parameters": {"duration": 1, "height": 1, "offset": 0},
            },
            {"id": "kk", "class": "Buildings.Controls.OBC.CDL.Reals.Sources.Constant", "parameters": {"k": 1}},
            {"id": "tt", "class": "Buildings.Controls.OBC.CDL.Reals.Sources.Constant", "parameters": {"k": 0.1}},
            {
                "id": "der1",
                "class": "Buildings.Controls.OBC.CDL.Reals.Derivative",
                "parameters": {"y_start": 0},
            },
            {
                "id": "gai",
                "class": "Buildings.Controls.OBC.CDL.Reals.MultiplyByParameter",
                "parameters": {"k": 2},
            },
        ],
        "connections": [
            {"from": "ram.y", "to": "der1.u"},
            {"from": "kk.y", "to": "der1.k"},
            {"from": "tt.y", "to": "der1.T"},
            {"from": "der1.y", "to": "gai.u"},
        ],
    }
    graph = timed_graph_from_builder(import_cdl_json(document))
    graph.reset(0.0)
    graph.evaluate()
    for _ in range(5):
        graph.advance(0.01)
        out = graph.evaluate()
        assert abs(float(out["gai"]["out"]) - 2.0 * float(out["der1"]["out"])) <= 1e-12
    assert abs(float(out["der1"]["out"])) > 0.0
