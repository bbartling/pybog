"""G36 TimeSuppression import, stock emit, flatten, and replay hooks."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

from bog_builder.cdl import import_cdl_json
from bog_builder.cdl.timed_simulator import timed_graph_from_builder
from validation.harness.cdl_normalize import expand_time_suppression, normalize_cdl_document

REPO = Path(__file__).resolve().parents[2]
DOCS = REPO / "validation" / "cdl_documents"
SOURCES = REPO / "examples" / "cdl_bogs" / "sources" / "importer_fixtures"


def test_time_suppression_import_emits_greater_than_and_simulates(tmp_path: Path) -> None:
    document = json.loads((DOCS / "g36_time_suppression_validation.json").read_text(encoding="utf-8"))
    builder = import_cdl_json(document)
    assert builder._components["timSupCooReq"]["type"] == "kitControl:GreaterThan"
    assert builder._sim_types["timSupCooReq"] == "cdlSim:TimeSuppression"
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    out = graph.evaluate()
    assert "yAftSup" in out["timSupCooReq"]
    assert isinstance(out["timSupCooReq"]["yAftSup"], bool)

    example = {
        "name": "G36_TimeSuppression",
        "inputs": [
            {"name": "TSet", "type": "real", "default": 295.15},
            {"name": "TZon", "type": "real", "default": 298.15},
        ],
        "outputs": [{"name": "yAftSup", "type": "boolean"}],
        "blocks": [
            {
                "id": "timSup",
                "class": "Buildings.Controls.OBC.ASHRAE.G36.Generic.TimeSuppression",
            }
        ],
        "connections": [
            {"from": "TSet", "to": "timSup.TSet"},
            {"from": "TZon", "to": "timSup.TZon"},
            {"from": "timSup.yAftSup", "to": "yAftSup"},
        ],
    }
    example_builder = import_cdl_json(example)
    example_builder.save(str(tmp_path / "timesup.bog"))
    with zipfile.ZipFile(tmp_path / "timesup.bog") as zf:
        xml = zf.read("file.xml").decode("utf-8")
    assert "cdlSim" not in xml
    assert "kitControl:GreaterThan" in xml


def test_time_suppression_flatten_rewrites_ports() -> None:
    document = json.loads((DOCS / "g36_time_suppression_validation.json").read_text(encoding="utf-8"))
    official = normalize_cdl_document(document)
    classes = {block["class"] for block in official["blocks"]}
    assert "Buildings.Controls.OBC.ASHRAE.G36.Generic.TimeSuppression" not in classes
    assert "Buildings.Controls.OBC.CDL.Logical.TrueDelay" in classes
    assert "Buildings.Controls.OBC.CDL.Discrete.TriggeredSampler" in classes
    aliases = official["output_aliases"]
    assert aliases["timSupCooReq.yAftSup"].endswith("pasSupTim.y")
    assert aliases["timSupAla.yAftSup"].endswith("pasSupTim.y")
    # Interface sources still reach a sampler / triggered sampler.
    targets = {c["to"] for c in official["connections"]}
    assert any(t.endswith("samSet.u") for t in targets)
    assert any(t.endswith("triSam1.u") for t in targets)


def test_expand_is_idempotent_on_already_flat_documents() -> None:
    document = json.loads((DOCS / "g36_time_suppression_validation.json").read_text(encoding="utf-8"))
    once = normalize_cdl_document(document)
    twice = expand_time_suppression(once)
    assert [b["id"] for b in once["blocks"]] == [b["id"] for b in twice["blocks"]]
