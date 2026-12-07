"""Importer tests for composite and approximate CDL blocks."""

from __future__ import annotations

from bog_builder.bog_inspect import assert_valid_bog
from bog_builder.cdl import import_cdl_json
from bog_builder.cdl.mapping import coverage_summary


def test_coverage_summary_counts() -> None:
    summary = coverage_summary()
    assert summary["exact"] >= 16
    assert summary["unsupported"] >= 0
    assert summary["total"] == (
        summary["exact"]
        + summary["approximate"]
        + summary["offline_only"]
        + summary["unsupported"]
    )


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
    assert_valid_bog(out)
