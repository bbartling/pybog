"""``bog_builder.analyzer``: reading links and diffing two archives."""

from __future__ import annotations

import json
from pathlib import Path

from bog_builder import BogFolderBuilder
from bog_builder.analyzer import CompareOptions, build_index, compare, diagnose, main


def _sum_bog(path: Path, *, constants_first: bool = True, second_slot: str = "inB") -> Path:
    builder = BogFolderBuilder("Sum", debug=False)
    constants = [("a", 1.0), ("b", 2.0)]
    for name, value in constants if constants_first else []:
        builder.add_numeric_const(name, value)
    builder.add_add("sum")
    for name, value in [] if constants_first else constants:
        builder.add_numeric_const(name, value)
    builder.add_link("a", "out", "sum", "inA")
    builder.add_link("b", "out", "sum", second_slot)
    builder.save(path)
    return path


def test_links_are_read_from_the_archive(tmp_path: Path) -> None:
    nodes = build_index(_sum_bog(tmp_path / "sum.bog"), ignore_ws_annotations=False)
    by_path = {key.path: node for key, node in nodes.items()}
    assert by_path["/Sum/sum"].incoming_links == [
        ("/Sum/a.out", "/Sum/sum.inA"),
        ("/Sum/b.out", "/Sum/sum.inB"),
    ]
    assert by_path["/Sum/a"].outgoing_links == [("/Sum/a.out", "/Sum/sum.inA")]

    report = diagnose(nodes)
    assert report["link_count"] == 2
    assert report["missing_handles"] == []
    assert report["duplicate_handles"] == []
    assert report["unresolved_link_sources"] == []


def test_analyze_command_prints_the_link_count(tmp_path: Path, capsys) -> None:
    assert main(["analyze", str(_sum_bog(tmp_path / "sum.bog")), "--format", "json"]) == 0
    assert json.loads(capsys.readouterr().out)["diagnostics"]["link_count"] == 2


def test_compare_reports_a_rewired_input(tmp_path: Path) -> None:
    left = _sum_bog(tmp_path / "left.bog")
    right = _sum_bog(tmp_path / "right.bog", second_slot="inC")
    report = compare(left, right, CompareOptions(ignore_handles=True))
    changed = {m["key"]["path"]: m for m in report.modified}
    assert changed["/Sum/sum"]["left_links"][1] == ("/Sum/b.out", "/Sum/sum.inB")
    assert changed["/Sum/sum"]["right_links"][1] == ("/Sum/b.out", "/Sum/sum.inC")


def test_compare_ignores_handle_renumbering(tmp_path: Path) -> None:
    left = _sum_bog(tmp_path / "left.bog")
    right = _sum_bog(tmp_path / "right.bog", constants_first=False)
    options = CompareOptions(ignore_handles=True, ignore_ws_annotations=True)
    report = compare(left, right, options)
    assert (report.added, report.removed, report.modified) == ([], [], [])

    strict = compare(left, right, CompareOptions(ignore_ws_annotations=True))
    assert {m["key"]["path"] for m in strict.modified} >= {"/Sum/a", "/Sum/sum"}


def test_compare_reports_a_source_ord_that_is_not_on_a_link(tmp_path: Path) -> None:
    """Only a link's sourceOrd is a handle; another property of that name is data."""

    def graph(ord_value: str) -> Path:
        path = tmp_path / f"{ord_value[-1]}.xml"
        path.write_text(
            '<bajaObjectGraph version="4.0">'
            '<p n="Top" t="b:Folder">'
            '<p n="ext" h="1" t="x:Proxy">'
            f'<p n="sourceOrd" v="{ord_value}"/>'
            "</p></p></bajaObjectGraph>",
            encoding="utf-8",
        )
        return path

    report = compare(graph("slot:/A"), graph("slot:/B"), CompareOptions(ignore_handles=True))
    changed = {m["key"]["path"]: m for m in report.modified}
    assert changed["/Top/ext/sourceOrd"]["left_attrs"]["v"] == "slot:/A"
    assert changed["/Top/ext/sourceOrd"]["right_attrs"]["v"] == "slot:/B"


def test_rewired_input_is_shown_by_every_renderer(tmp_path: Path, capsys) -> None:
    left = str(_sum_bog(tmp_path / "left.bog"))
    right = str(_sum_bog(tmp_path / "right.bog", second_slot="inC"))
    for fmt in ("table", "md", "html"):
        assert main(["compare", left, right, "--format", fmt]) == 0
        out = capsys.readouterr().out
        assert "/Sum/sum.inB" in out, fmt
        assert "/Sum/sum.inC" in out, fmt
