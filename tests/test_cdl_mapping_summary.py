"""Build-time CDL mapping fidelity summary."""

from __future__ import annotations

from pathlib import Path

from bog_builder import engineering
from bog_builder.cdl import cxf_to_cdl_document


def test_fidelity_summary_lists_offline_only_blocks(tmp_path: Path) -> None:
    document = {
        "blocks": [
            {
                "id": "a",
                "class": "Buildings.Controls.OBC.CDL.Logical.TimerAccumulating",
                "parameters": {},
            },
            {
                "id": "b",
                "class": "Buildings.Controls.OBC.CDL.Reals.Add",
                "parameters": {},
            },
        ],
        "connections": [],
    }
    summary = engineering.cdl_instance_mapping_summary(document)
    assert summary["tiers"]["offline_only"] == 1
    assert summary["tiers"]["exact"] >= 1
    text = engineering.format_cdl_mapping_fidelity_summary(summary)
    assert "TimerAccumulating" in text
    assert "simulation-only" in text.lower()
    assert "ANY Niagara station" in text


def test_format_all_exact_when_no_special_blocks() -> None:
    document = {
        "blocks": [
            {
                "id": "a",
                "class": "Buildings.Controls.OBC.CDL.Reals.Add",
                "parameters": {},
            },
        ],
        "connections": [],
    }
    text = engineering.format_cdl_mapping_fidelity_summary(
        engineering.cdl_instance_mapping_summary(document)
    )
    assert "exact stock" in text