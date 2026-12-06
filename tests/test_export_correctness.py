"""Regression tests for archive validation, link drivers and console encoding."""

from __future__ import annotations

import io
import json
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

from bog_builder import BogFolderBuilder
from bog_builder.bog_inspect import inspect_bog_archive, read_bog_xml, validate_bog_archive
from bog_builder.cdl import import_cdl_json

REPO = Path(__file__).resolve().parents[1]
SOURCES = REPO / "examples" / "cdl_bogs" / "sources"


@pytest.fixture()
def equal_bog(tmp_path: Path) -> Path:
    doc = json.loads((SOURCES / "elementary" / "integers_equal.json").read_text(encoding="utf-8"))
    path = tmp_path / "integers_equal.bog"
    import_cdl_json(doc).save(str(path))
    return path


def _rewrite(src: Path, dst: Path, fn) -> Path:
    xml = read_bog_xml(src).decode("utf-8")
    new = fn(xml)
    assert new != xml, "mutation did not change the archive"
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "file.xml":
                data = new.encode("utf-8")
            zout.writestr(item, data)
    return dst


_CONV = r'(t="b:ConversionLink">(?:(?!</p>\s*</p>).)*?'
_PLAIN = r'(t="b:Link">(?:(?!</p>\s*</p>).)*?'


def test_emitted_archive_is_clean(equal_bog: Path) -> None:
    report = inspect_bog_archive(equal_bog)
    assert report.errors == []
    kinds = {link.link_type for link in report.links}
    assert kinds == {"b:Link", "b:ConversionLink"}


@pytest.mark.parametrize(
    ("pattern", "replacement", "expected"),
    [
        (_CONV + r'<p n="sourceOrd" v="h:)[0-9a-f]+', r"\1ffff", "unknown handle h:ffff"),
        (_CONV + r'<p n="sourceSlotName" v=")out', r"\1bogusSlot", "not an output"),
        (_PLAIN + r'<p n="sourceSlotName" v=")out', r"\1bogusSlot", "not an output"),
        (_PLAIN + r'<p n="sourceOrd" v="h:)[0-9a-f]+', r"\1ffff", "unknown handle h:ffff"),
        (_CONV + r'<p n="targetSlotName" v=")in[AB]', r"\1inZ", "unknown slot"),
        (_CONV + r')<p n="sourceOrd" v="h:[0-9a-f]+"/>', r"\1", "missing sourceOrd"),
        (_CONV + r't="conv:)StatusBooleanToStatusNumeric', r"\1StatusNumericToRelTime", "does not convert"),
        (r't="b:ConversionLink">', 't="b:Link">', "b:Link joins StatusBoolean to StatusNumeric"),
    ],
    ids=[
        "conversion-bad-handle",
        "conversion-bad-source-slot",
        "plain-bad-source-slot",
        "plain-bad-handle",
        "conversion-bad-target-slot",
        "conversion-missing-endpoint",
        "wrong-converter",
        "missing-converter",
    ],
)
def test_mutated_archive_is_rejected(
    equal_bog: Path, tmp_path: Path, pattern: str, replacement: str, expected: str
) -> None:
    bad = _rewrite(
        equal_bog,
        tmp_path / "bad.bog",
        lambda x: re.sub(pattern, replacement, x, count=1, flags=re.S),
    )
    errors = validate_bog_archive(bad)
    assert any(expected in e for e in errors), errors


def test_second_driver_in_archive_is_rejected(equal_bog: Path, tmp_path: Path) -> None:
    # Retarget the inB conversion link at inA so inA has two drivers.
    bad = _rewrite(
        equal_bog,
        tmp_path / "dup.bog",
        lambda x: x.replace('<p n="targetSlotName" v="inB"/>', '<p n="targetSlotName" v="inA"/>', 1),
    )
    errors = validate_bog_archive(bad)
    assert any(e.startswith("Multiple drivers for") and ".inA" in e for e in errors), errors


def _two_driver_doc() -> dict:
    return {
        "name": "dup",
        "inputs": [
            {"name": "a", "type": "real", "default": 1.0},
            {"name": "b", "type": "real", "default": 2.0},
        ],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [{"id": "add", "class": "Buildings.Controls.OBC.CDL.Reals.Add"}],
        "connections": [
            {"from": "a", "to": "add.u1"},
            {"from": "b", "to": "add.u1"},
            {"from": "add", "to": "y"},
        ],
    }


def test_importer_rejects_two_drivers_naming_both() -> None:
    with pytest.raises(ValueError) as info:
        import_cdl_json(_two_driver_doc())
    msg = str(info.value)
    assert "add.inA" in msg and "a.out" in msg and "b.out" in msg


def test_fan_out_and_priority_slots_still_allowed(tmp_path: Path) -> None:
    b = BogFolderBuilder("fanout", debug=False)
    b.add_numeric_writable("u", default_value=1.0)
    b.add_numeric_writable("v", default_value=2.0)
    b.add_add("s1")
    b.add_add("s2")
    b.add_numeric_writable("y")
    b.add_link("u", "out", "s1", "inA")  # fan-out: u drives two blocks
    b.add_link("u", "out", "s2", "inA")
    b.add_link("v", "out", "s1", "inB")  # multiple input slots on one block
    b.add_link("v", "out", "s2", "inB")
    b.add_link("s1", "out", "y", "in10")  # separate writable priorities
    b.add_link("s2", "out", "y", "in16")
    path = tmp_path / "fanout.bog"
    b.save(str(path))
    assert validate_bog_archive(path) == []
    with pytest.raises(ValueError, match="Multiple drivers for y.in16"):
        b.add_link("u", "out", "y", "in16")


def test_debug_print_survives_cp1252_stdout(monkeypatch) -> None:
    from bog_builder import builder as builder_mod

    raw = io.BytesIO()
    stream = io.TextIOWrapper(raw, encoding="cp1252")
    monkeypatch.setattr(sys, "stdout", stream)
    builder_mod._debug_print("sub\u2011folder")
    stream.flush()
    assert b"sub\\u2011folder" in raw.getvalue()


def test_debug_example_runs_with_cp1252_redirected_output(tmp_path: Path) -> None:
    env = dict(os.environ, PYTHONIOENCODING="cp1252", PYTHONUTF8="0")
    env["PYTHONPATH"] = os.pathsep.join([str(REPO / "src"), str(REPO)])
    result = subprocess.run(
        [sys.executable, str(REPO / "examples" / "complex_modular_data_center_control.py"), "-o", str(tmp_path)],
        cwd=REPO,
        env=env,
        capture_output=True,
    )
    assert result.returncode == 0, result.stderr.decode("cp1252", errors="replace")
    assert list(tmp_path.glob("*.bog"))
