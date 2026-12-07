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


def test_table_kinds_agree_with_the_registry() -> None:
    from bog_builder.cdl.mapping import CDL_KITCONTROL_MAPPINGS, coverage_summary

    tool = _tool()
    by_class = {m.cdl_class: m for m in CDL_KITCONTROL_MAPPINGS}
    rows = [r for r in tool.collect() if not r["alias"]]
    assert {r["cls"] for r in rows} == set(by_class)
    for row in rows:
        m = by_class[row["cls"]]
        if not m.supported:
            assert row["emitted"] == [] and row["bog"] == ""
            continue
        assert (tool._kind_label(row) == "offline only") == m.offline_only, row["cls"]
    summary = coverage_summary()
    text = (REPO / "docs" / "kitcontrol-coverage.md").read_text(encoding="utf-8")
    for label, key in (
        ("exact", "exact"),
        ("approximate", "approximate"),
        ("offline only", "offline_only"),
        ("not mapped", "unsupported"),
        ("total", "total"),
    ):
        assert f"| {label} | {summary[key]} |" in text
    assert f"also accepts {summary['aliases']} names" in text


def test_unmapped_classes_and_aliases_have_their_own_sections() -> None:
    from bog_builder.cdl.mapping import CDL_ALIAS_MAPPINGS, unmapped_cdl_classes

    text = (REPO / "docs" / "kitcontrol-coverage.md").read_text(encoding="utf-8")
    by_class, rest = text.split("\n## Not mapped\n")
    not_mapped, rest = rest.split("\n## Other accepted names\n")
    aliases = rest.split("\n## By kitControl component\n")[0]
    prefix = "Buildings.Controls.OBC."
    for name in unmapped_cdl_classes():
        row = f"| `{name.removeprefix(prefix + 'CDL.')}` |"
        assert row in not_mapped and row not in by_class
    for alias in CDL_ALIAS_MAPPINGS:
        row = f"| `{alias.cdl_class.removeprefix(prefix + 'CDL.').removeprefix(prefix)}` |"
        assert row in aliases and row not in by_class and row not in not_mapped


def test_class_list_is_checked_against_a_library_checkout(tmp_path, capsys) -> None:
    from bog_builder.cdl.mapping import CDL_V14_ELEMENTARY_CLASSES

    tool = _tool()
    root = tmp_path / "Buildings" / "Controls" / "OBC" / "CDL"
    for name in CDL_V14_ELEMENTARY_CLASSES:
        path = root.joinpath(*name.removeprefix(tool.CDL).split(".")).with_suffix(".mo")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
    for extra in (
        "package.mo",
        "Constants.mo",
        "Reals/package.mo",
        "Reals/Validation/Add.mo",
        "Reals/Sources/Validation/Ramp.mo",
        "Interfaces/RealInput.mo",
        "Types/Smoothness.mo",
        "Utilities/BaseClasses/Helper.mo",
    ):
        path = root / extra
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
    assert tool.main(["--buildings", str(tmp_path)]) == 0
    (root / "Reals" / "NewBlock.mo").touch()
    (root / "Reals" / "Add.mo").unlink()
    assert tool.main(["--buildings", str(tmp_path)]) == 1
    out = capsys.readouterr().out
    assert "in the library, not in CDL_V14_ELEMENTARY_CLASSES: Buildings.Controls.OBC.CDL.Reals.NewBlock" in out
    assert "in CDL_V14_ELEMENTARY_CLASSES, not in the library: Buildings.Controls.OBC.CDL.Reals.Add" in out
