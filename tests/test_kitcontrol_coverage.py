"""docs/kitcontrol-coverage.md is generated and must match the mapping registry."""

from __future__ import annotations

import importlib.util
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def _tool():
    spec = importlib.util.spec_from_file_location("kitcontrol_coverage", REPO / "tools" / "kitcontrol_coverage.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_coverage_doc_is_current() -> None:
    assert _tool().main(["--check"]) == 0, "run python tools/kitcontrol_coverage.py"


def test_every_mapping_has_a_row() -> None:
    from bog_builder.cdl.mapping import CDL_KITCONTROL_MAPPINGS

    text = (REPO / "docs" / "kitcontrol-coverage.md").read_text(encoding="utf-8")
    for m in CDL_KITCONTROL_MAPPINGS:
        short = m.cdl_class.removeprefix("Buildings.Controls.OBC.CDL.").removeprefix("Buildings.Controls.OBC.")
        assert f"| `{short}` |" in text
