"""CDL MultiOr composition and official validation import."""

from __future__ import annotations

import json
from pathlib import Path

from bog_builder.cdl import import_cdl_json
from bog_builder.cdl.timed_simulator import timed_graph_from_builder

REPO = Path(__file__).resolve().parents[2]
DOCS = REPO / "validation" / "cdl_documents"


def test_multi_or_validation_import_and_nin0_false() -> None:
    document = json.loads((DOCS / "logical_validation_multi_or.json").read_text(encoding="utf-8"))
    builder = import_cdl_json(document)
    assert builder._components["mulOr0"]["type"] == "kitControl:BooleanConst"
    assert "mulOr2__or0" in builder._components
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    out = graph.evaluate()
    assert out["mulOr0"]["out"] is False
