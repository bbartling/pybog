"""CDL unary/binary math import, stock emit, and formula replay."""

from __future__ import annotations

import json
import math
import zipfile
from pathlib import Path

from bog_builder.cdl import import_cdl_json
from bog_builder.cdl.timed_simulator import timed_graph_from_builder

REPO = Path(__file__).resolve().parents[2]
DOCS = REPO / "validation" / "cdl_documents"

CASES = [
    ("reals_validation_sin.json", "sin1", math.sin),
    ("reals_validation_cos.json", "cos1", math.cos),
    ("reals_validation_exp.json", "Exp1", math.exp),
    ("reals_validation_sqrt.json", "sqrt1", math.sqrt),
    ("reals_validation_log.json", "log1", math.log),
    ("reals_validation_log10.json", "log10_1", math.log10),
]


def test_math_validation_documents_match_formulas_at_t0() -> None:
    for name, block, fn in CASES:
        document = json.loads((DOCS / name).read_text(encoding="utf-8"))
        builder = import_cdl_json(document)
        graph = timed_graph_from_builder(builder)
        graph.reset(0.0)
        out = graph.evaluate()
        # Ramp at t=0 equals its offset.
        offset = 0.0
        for blk in document["blocks"]:
            if blk["id"] == "ramp1":
                offset = float(blk["parameters"].get("offset", 0.0))
        expected = fn(offset)
        assert abs(out[block]["out"] - expected) <= 1e-12, name


def test_elementary_sine_source_saves_without_cdlsim(tmp_path: Path) -> None:
    document = {
        "name": "reals_sin",
        "inputs": [{"name": "u", "type": "real", "default": 0.5}],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [{"id": "sin1", "class": "Buildings.Controls.OBC.CDL.Reals.Sin"}],
        "connections": [{"from": "u", "to": "sin1.u"}, {"from": "sin1", "to": "y"}],
    }
    builder = import_cdl_json(document)
    assert builder._components["sin1"]["type"] == "kitControl:Sine"
    out = tmp_path / "reals_sin.bog"
    builder.save(str(out))
    with zipfile.ZipFile(out) as zf:
        xml = zf.read("file.xml").decode("utf-8")
    assert "cdlSim" not in xml
    assert "kitControl:Sine" in xml
