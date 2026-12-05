"""Importer tests for composite and approximate CDL blocks."""

from __future__ import annotations

from bog_builder.cdl import import_cdl_json
from bog_builder.cdl.mapping import coverage_summary


def test_coverage_summary_counts() -> None:
    summary = coverage_summary()
    assert summary["exact"] >= 16
    assert summary["unsupported"] >= 1
    assert summary["total"] == summary["exact"] + summary["approximate"] + summary["unsupported"]


def test_import_gain_and_limiter(tmp_path) -> None:
    doc = {
        "name": "Compose",
        "inputs": [{"name": "u", "type": "real"}],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [
            {
                "id": "g",
                "class": "Buildings.Controls.OBC.CDL.Reals.Gain",
                "parameters": {"k": 2.0},
            },
            {
                "id": "lim",
                "class": "Buildings.Controls.OBC.CDL.Reals.Limiter",
                "parameters": {"uMin": 0.0, "uMax": 10.0},
            },
        ],
        "connections": [
            {"from": "u", "to": "g.u"},
            {"from": "g", "to": "lim.u"},
            {"from": "lim", "to": "y"},
        ],
    }
    builder = import_cdl_json(doc)
    out = tmp_path / "c.bog"
    builder.save(str(out))
    assert out.exists()


def test_trim_and_respond_imports(tmp_path) -> None:
    doc = {
        "name": "TR",
        "inputs": [{"name": "req", "type": "real"}, {"name": "pul", "type": "boolean"}],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [
            {
                "id": "tr",
                "class": "Buildings.Controls.OBC.CDL.Reals.G36.TrimAndRespond",
                "parameters": {"SPtrim": -0.01, "SPres": 0.02},
            }
        ],
        "connections": [
            {"from": "req", "to": "tr.uNumReq"},
            {"from": "pul", "to": "tr.uTim"},
            {"from": "tr", "to": "y"},
        ],
    }
    builder = import_cdl_json(doc)
    builder.save(str(tmp_path / "tr.bog"))