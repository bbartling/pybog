"""The ``pybog`` command."""

from __future__ import annotations

import json
import subprocess
import sys
from importlib.metadata import entry_points
from pathlib import Path

import pytest

import bog_builder
from bog_builder.bog_inspect import assert_valid_bog, read_bog_xml
from bog_builder.cli import main

REPO = Path(__file__).resolve().parents[1]
SOURCES = REPO / "examples" / "cdl_bogs" / "sources"
CDL = "Buildings.Controls.OBC.CDL."
EX = "http://example.org#"


def _cxf(tmp_path: Path, uhigh: object) -> Path:
    """A one-block sequence in the layout modelica-json writes."""
    root = f"{EX}Demo.Alarm"
    graph = [
        {
            "@id": root,
            "@type": "S231P:Block",
            "S231P:containsBlock": {"@id": f"{root}.hys"},
            "S231P:hasInput": {"@id": f"{root}.u"},
            "S231P:hasOutput": {"@id": f"{root}.y"},
            "S231P:hasParameter": {"@id": f"{root}.limit"},
            "S231P:label": "Alarm",
        },
        {"@id": f"{root}.limit", "@type": "S231P:Parameter", "S231P:label": "limit"},
        {
            "@id": f"{root}.hys",
            "@type": f"https://data.ashrae.org/S231P#{CDL}Reals.Hysteresis",
            "S231P:hasInstance": [
                {"@id": f"{root}.hys.u"},
                {"@id": f"{root}.hys.uHigh"},
                {"@id": f"{root}.hys.uLow"},
                {"@id": f"{root}.hys.y"},
            ],
        },
        {"@id": f"{root}.hys.uLow", "S231P:value": 1},
        {"@id": f"{root}.hys.uHigh", "S231P:value": uhigh},
        {"@id": f"{root}.hys.y", "S231P:isConnectedTo": {"@id": f"{root}.y"}},
        {
            "@id": f"{root}.u",
            "@type": "S231P:RealInput",
            "S231P:label": "u",
            "S231P:isConnectedTo": {"@id": f"{root}.hys.u"},
        },
        {"@id": f"{root}.y", "@type": "S231P:BooleanOutput", "S231P:label": "y"},
    ]
    path = tmp_path / "Alarm.jsonld"
    path.write_text(
        json.dumps({"@context": {"S231P": "https://data.ashrae.org/S231P#"}, "@graph": graph}),
        encoding="utf-8",
    )
    return path


def test_convert_cxf_writes_the_archive_next_to_the_input(tmp_path: Path, capsys) -> None:
    source = _cxf(tmp_path, 2)
    assert main(["convert", str(source)]) == 0
    out = tmp_path / "Alarm.bog"
    assert_valid_bog(out)
    assert b'n="hys__gt" t="kitControl:GreaterThan"' in read_bog_xml(out)
    assert f"Wrote {out} (1 CDL block(s))" in capsys.readouterr().out


def test_convert_cdl_json_to_a_named_output(tmp_path: Path) -> None:
    out = tmp_path / "sub.bog"
    source = SOURCES / "elementary" / "reals_subtract.json"
    assert main(["convert", str(source), "-o", str(out), "--no-note"]) == 0
    assert_valid_bog(out)


def test_param_supplies_a_parameter_without_a_default(tmp_path: Path, capsys) -> None:
    source = _cxf(tmp_path, "limit")
    assert main(["convert", str(source)]) == 1
    err = capsys.readouterr().err
    assert "Block 'hys'" in err and "'limit'" in err
    assert not (tmp_path / "Alarm.bog").exists()
    assert main(["convert", str(source), "--param", "limit=2.5"]) == 0
    assert_valid_bog(tmp_path / "Alarm.bog")


def test_commissioning_rejection_writes_nothing(tmp_path: Path, capsys) -> None:
    out = tmp_path / "ts.bog"
    source = SOURCES / "importer_fixtures" / "time_suppression.json"
    assert main(["convert", str(source), "-o", str(out), "--policy", "commissioning"]) == 1
    assert "Commissioning export rejected" in capsys.readouterr().err
    assert not out.exists()


def test_exploratory_export_reports_blocking_findings(tmp_path: Path, capsys) -> None:
    out = tmp_path / "ts.bog"
    source = SOURCES / "importer_fixtures" / "time_suppression.json"
    assert main(["convert", str(source), "-o", str(out)]) == 0
    captured = capsys.readouterr()
    assert "[BLOCKING] timSup" in captured.err
    assert "would stop a commissioning export" in captured.out


def test_unreadable_input_exits_2(tmp_path: Path, capsys) -> None:
    assert main(["convert", str(tmp_path / "missing.jsonld")]) == 2
    assert "cannot read" in capsys.readouterr().err


def test_unwritable_output_exits_2_without_a_traceback(tmp_path: Path, capsys) -> None:
    source = SOURCES / "elementary" / "reals_subtract.json"
    out = tmp_path / "no_such_folder" / "x.bog"
    assert main(["convert", str(source), "-o", str(out)]) == 2
    assert f"cannot write {out}" in capsys.readouterr().err


def test_param_is_refused_for_cdl_json(tmp_path: Path, capsys) -> None:
    source = SOURCES / "elementary" / "reals_subtract.json"
    assert main(["convert", str(source), "-o", str(tmp_path / "x.bog"), "--param", "k=1"]) == 2
    assert "--param applies to CXF input only" in capsys.readouterr().err
    assert not (tmp_path / "x.bog").exists()


def test_package_file_is_refused_not_written_as_an_empty_archive(tmp_path: Path, capsys) -> None:
    source = tmp_path / "package.jsonld"
    source.write_text(
        json.dumps(
            {
                "@context": {"S231P": "https://data.ashrae.org/S231P#"},
                "@id": f"{EX}Demo.package",
                "@type": "S231P:Block",
            }
        ),
        encoding="utf-8",
    )
    assert main(["convert", str(source)]) == 1
    assert "no @graph array" in capsys.readouterr().err
    assert not source.with_suffix(".bog").exists()


@pytest.mark.parametrize("text", ["{}", '{"name": "Empty", "blocks": []}'])
def test_document_without_blocks_is_refused(tmp_path: Path, capsys, text: str) -> None:
    source = tmp_path / "empty.json"
    source.write_text(text, encoding="utf-8")
    assert main(["convert", str(source)]) == 1
    assert "no CDL blocks" in capsys.readouterr().err
    assert not source.with_suffix(".bog").exists()


def _write_graph(tmp_path: Path, graph: list[dict]) -> Path:
    source = tmp_path / "Shell.jsonld"
    source.write_text(
        json.dumps({"@context": {"S231P": "https://data.ashrae.org/S231P#"}, "@graph": graph}),
        encoding="utf-8",
    )
    return source


def test_cxf_block_with_nothing_in_it_is_refused(tmp_path: Path, capsys) -> None:
    graph = [{"@id": f"{EX}Demo.Shell", "@type": "S231P:Block", "S231P:label": "Shell"}]
    source = _write_graph(tmp_path, graph)
    assert main(["convert", str(source)]) == 1
    captured = capsys.readouterr()
    assert captured.err.strip() == f"pybog: {source} has no CDL blocks to convert"
    assert captured.out == ""
    assert not source.with_suffix(".bog").exists()


def test_cxf_block_that_only_wires_an_input_to_an_output_is_converted(tmp_path: Path, capsys) -> None:
    root = f"{EX}Demo.Shell"
    graph = [
        {
            "@id": root,
            "@type": "S231P:Block",
            "S231P:hasInput": {"@id": f"{root}.u"},
            "S231P:hasOutput": {"@id": f"{root}.y"},
            "S231P:label": "Shell",
        },
        {
            "@id": f"{root}.u",
            "@type": "S231P:RealInput",
            "S231P:label": "u",
            "S231P:isConnectedTo": {"@id": f"{root}.y"},
        },
        {"@id": f"{root}.y", "@type": "S231P:RealOutput", "S231P:label": "y"},
    ]
    source = _write_graph(tmp_path, graph)
    assert main(["convert", str(source), "--no-note"]) == 0
    assert "(0 CDL block(s))" in capsys.readouterr().out
    xml = read_bog_xml(source.with_suffix(".bog"))
    assert b'n="u"' in xml and b'n="y"' in xml and b"b:Link" in xml


def test_version_flag(capsys) -> None:
    with pytest.raises(SystemExit) as info:
        main(["--version"])
    assert info.value.code == 0
    assert capsys.readouterr().out.strip() == f"pybog {bog_builder.__version__}"


def test_console_script_is_declared() -> None:
    (script,) = [ep for ep in entry_points(group="console_scripts") if ep.name == "pybog"]
    assert script.value == "bog_builder.cli:main"


def test_module_entry_point(tmp_path: Path) -> None:
    proc = subprocess.run(
        [sys.executable, "-m", "bog_builder", "convert", str(_cxf(tmp_path, 2))],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert_valid_bog(tmp_path / "Alarm.bog")
