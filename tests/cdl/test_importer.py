"""Tests for the minimal CDL-JSON importer."""

from __future__ import annotations

from bog_builder.cdl import MappingKind, import_cdl_json, lookup_cdl_mapping


def test_exact_mapping_lookup() -> None:
    mapping = lookup_cdl_mapping("Buildings.Controls.OBC.CDL.Reals.Greater")
    assert mapping is not None
    assert mapping.kind == MappingKind.EXACT
    assert mapping.kitcontrol_type == "kitControl:GreaterThan"


def test_import_builds_bog(tmp_path) -> None:
    doc = {
        "name": "T",
        "inputs": [{"name": "u", "type": "real"}],
        "outputs": [{"name": "y", "type": "boolean"}],
        "blocks": [
            {"id": "k", "class": "Buildings.Controls.OBC.CDL.Reals.Sources.Constant", "parameters": {"k": 1.0}},
            {"id": "gt", "class": "Buildings.Controls.OBC.CDL.Reals.Greater"},
        ],
        "connections": [
            {"from": "u", "to": "gt.u1"},
            {"from": "k", "to": "gt.u2"},
            {"from": "gt", "to": "y"},
        ],
    }
    builder = import_cdl_json(doc)
    out = tmp_path / "t.bog"
    builder.save(str(out))
    assert out.exists()