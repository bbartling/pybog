"""docs/kitcontrol/ site reference is generated and must match the mapping registry."""

from __future__ import annotations

import importlib.util
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SITE = REPO / "docs" / "kitcontrol"
INDEX = (SITE / "index.md").read_text(encoding="utf-8")
UNSUPPORTED = (SITE / "unsupported.md").read_text(encoding="utf-8")


def _tool():
    spec = importlib.util.spec_from_file_location("kitcontrol_coverage", REPO / "tools" / "kitcontrol_coverage.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_coverage_doc_is_current() -> None:
    assert _tool().main(["--check"]) == 0, "run python tools/kitcontrol_coverage.py"


def test_every_mapping_has_a_row() -> None:
    from bog_builder.cdl.mapping import CDL_KITCONTROL_MAPPINGS

    for m in CDL_KITCONTROL_MAPPINGS:
        short = m.cdl_class.removeprefix("Buildings.Controls.OBC.CDL.").removeprefix("Buildings.Controls.OBC.")
        if m.supported:
            assert f"| {short} |" in INDEX
        else:
            assert f"| {short} |" in UNSUPPORTED


def test_table_kinds_agree_with_the_registry() -> None:
    from bog_builder.cdl.mapping import coverage_summary

    summary = coverage_summary()
    for label, key in (
        ("exact", "exact"),
        ("approximate", "approximate"),
        ("simulation-only", "offline_only"),
        ("unsupported", "unsupported"),
    ):
        assert f"| {label} | {summary[key]} |" in INDEX
    assert f"| total v14 classes | {summary['total']} |" in INDEX


def test_unmapped_classes_listed_on_unsupported_page() -> None:
    from bog_builder.cdl.mapping import unmapped_cdl_classes

    prefix = "Buildings.Controls.OBC."
    for name in unmapped_cdl_classes():
        row = f"| {name.removeprefix(prefix + 'CDL.')} |"
        assert row in UNSUPPORTED