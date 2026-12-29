"""Wire-sheet text notes (b:WsTextBlock) and the CDL developer note."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from bog_builder import BogFolderBuilder
from bog_builder.bog_inspect import inspect_xml, read_bog_xml
from bog_builder.cdl import CommissioningExportError, import_cdl_json
from bog_builder.notes import NOTE_WRAP_COLUMNS, note_box_size, wrap_note_text

REPO = Path(__file__).resolve().parents[1]
SOURCES = REPO / "examples" / "cdl_bogs" / "sources"


def _note(xml: str) -> tuple[str, list[int]]:
    m = re.search(r'<p n="DevNote" h="[0-9a-f]+" t="b:WsTextBlock">(.*?)</p>\s*</p>', xml, re.S)
    assert m, xml[-800:]
    body = m.group(1)
    text = re.search(r'<p n="text" v="([^"]*)"', body).group(1)
    box = re.search(r'WsAnnotation" v="([^"]+)"', body).group(1)
    return text, [int(v) for v in box.split(",")]


def test_wrap_breaks_at_column_and_keeps_blank_lines() -> None:
    text = "word " * 60 + "\n\n- " + "bullet " * 30
    lines = wrap_note_text(text)
    assert all(len(line) <= NOTE_WRAP_COLUMNS for line in lines)
    assert "" in lines
    bullet = [line for line in lines if line.startswith("- ")]
    assert bullet and lines[lines.index(bullet[0]) + 1].startswith("  ")


def test_box_size_matches_workbench_sample() -> None:
    # A note hand-sized in Workbench 4.15: 15 lines, longest 73 chars, box 66 x 18.
    lines = ["x" * 73] + ["y"] * 14
    width, height = note_box_size(lines)
    assert 66 <= width <= 70
    assert 18 <= height <= 20


def test_note_is_below_every_component_on_the_grid(tmp_path: Path) -> None:
    b = BogFolderBuilder("NoteDemo", debug=False)
    b.add_numeric_writable("a")
    b.add_numeric_writable("c")
    b.add_add("sum")
    b.add_link("a", "out", "sum", "inA")
    b.add_link("c", "out", "sum", "inB")
    b.set_text_note("hello\nworld")
    out = tmp_path / "n.bog"
    b.save(str(out))
    xml = read_bog_xml(out).decode("utf-8")
    text, (x, y, w, h) = _note(xml)
    assert text == "hello&#xa;world"
    assert x == b.START_X
    ys = [int(v.split(",")[1]) for v in re.findall(r'WsAnnotation" v="(\d+,\d+,8)"', xml)]
    assert y >= max(ys) + b.Y_INCREMENT
    assert (y - b.START_Y) % b.Y_INCREMENT == 0
    assert w > 0 and h > 0
    assert inspect_xml(read_bog_xml(out)).ok


def test_inspector_flags_overlapping_note() -> None:
    xml = b"""<bajaObjectGraph><p t="b:UnrestrictedFolder"><p n="F" t="b:Folder">
<p n="a" h="1" t="control:NumericWritable"><p n="wsAnnotation" t="b:WsAnnotation" v="10,10,8"/></p>
<p n="N" h="2" t="b:WsTextBlock"><p n="text" v="x"/><p n="wsAnnotation" t="b:WsAnnotation" v="5,5,20,20"/></p>
</p></p></bajaObjectGraph>"""
    report = inspect_xml(xml)
    assert any("overlaps a" in e for e in report.errors)


@pytest.mark.parametrize("policy", ["exploratory", "commissioning"])
def test_every_cdl_import_gets_a_dev_note(policy: str, tmp_path: Path) -> None:
    doc = json.loads((SOURCES / "elementary" / "reals_greater.json").read_text(encoding="utf-8"))
    b = import_cdl_json(doc, policy=policy)
    note = b.get_text_note()
    assert "What it does:" in note and "Inputs:" in note and "Outputs:" in note
    assert "greater" in note.lower()
    b.save(str(tmp_path / "g.bog"))
    xml = read_bog_xml(tmp_path / "g.bog").decode("utf-8")
    assert 't="b:WsTextBlock"' in xml
    assert "StringWritable" not in xml


def test_dev_note_links_glossary_and_simulation_only_wording() -> None:
    from bog_builder.cdl.export_policy import Fidelity
    from bog_builder.cdl.mapping import CDL_PACKAGE

    doc = {
        "name": "tog",
        "blocks": [
            {
                "id": "tog1",
                "class": CDL_PACKAGE + "Logical.Toggle",
                "parameters": {},
            }
        ],
        "connections": [],
        "inputs": [],
        "outputs": [{"name": "y", "type": "boolean"}],
    }
    note = import_cdl_json(doc, policy="exploratory").get_text_note()
    assert "cdl-kitcontrol-glossary.md" in note
    assert "simulation-only" in note.lower()
    diags = import_cdl_json(doc, policy="exploratory", dev_note=False).export_diagnostics
    assert any(d.fidelity == Fidelity.SIMULATION_ONLY for d in diags)


def test_time_suppression_stand_in_says_approximation() -> None:
    doc = json.loads((SOURCES / "importer_fixtures" / "time_suppression.json").read_text(encoding="utf-8"))
    note = import_cdl_json(doc).get_text_note()
    assert "APPROXIMATION" in note
    assert "NOT equivalent" in note
    with pytest.raises(CommissioningExportError):
        import_cdl_json(doc, policy="commissioning")


def test_dev_note_can_be_turned_off() -> None:
    doc = json.loads((SOURCES / "elementary" / "reals_add.json").read_text(encoding="utf-8"))
    assert import_cdl_json(doc, dev_note=False).get_text_note() is None

def test_deep_indent_stays_within_wrap_width() -> None:
    lines = wrap_note_text(" " * 70 + "- " + "word " * 40)
    assert all(len(line) <= NOTE_WRAP_COLUMNS for line in lines)


def test_literal_private_use_text_survives_save(tmp_path: Path) -> None:
    b = BogFolderBuilder("Pua", debug=False)
    b.add_string_writable("s", default_value="a\ue000b")
    b.set_text_note("one\ntwo \ue001")
    b.save(str(tmp_path / "p.bog"))
    xml = read_bog_xml(tmp_path / "p.bog").decode("utf-8")
    assert "a\ue000b" in xml
    text, _ = _note(xml)
    assert text == "one&#xa;two \ue001"


def test_note_name_never_shadows_a_component(tmp_path: Path) -> None:
    b = BogFolderBuilder("Clash", debug=False)
    b.add_numeric_writable("DevNote")
    b.set_text_note("hello")
    b.save(str(tmp_path / "c.bog"))
    xml = read_bog_xml(tmp_path / "c.bog").decode("utf-8")
    assert '<p n="DevNote1" h="' in xml and 't="b:WsTextBlock"' in xml
    assert inspect_xml(read_bog_xml(tmp_path / "c.bog")).ok


def test_large_sequence_note_keeps_every_block_mapping() -> None:
    blocks = [{"id": f"g{i}", "class": "Buildings.Controls.OBC.CDL.Reals.Greater"} for i in range(15)]
    doc = {
        "name": "big",
        "inputs": [{"name": "u", "type": "real"}],
        "outputs": [{"name": f"y{i}", "type": "boolean"} for i in range(15)],
        "blocks": blocks,
        "connections": [{"from": "u", "to": f"g{i}.u1"} for i in range(15)]
        + [{"from": "u", "to": f"g{i}.u2"} for i in range(15)]
        + [{"from": f"g{i}", "to": f"y{i}"} for i in range(15)],
    }
    note = import_cdl_json(doc).get_text_note()
    assert "15 x CDL.Reals.Greater -> kitControl:GreaterThan" in note
    assert all(f"g{i}" in note for i in range(15))