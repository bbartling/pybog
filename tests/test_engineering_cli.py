"""Engineering CLI commands that do not need OpenModelica."""

from pathlib import Path

from bog_builder.cli import main
from bog_builder.engineering import discover_class, source_root

REPO = Path(__file__).resolve().parents[1]
EXAMPLE = REPO / "examples" / "cdl_bogs" / "making_cdl" / "PyBogExamples" / "ZoneCoolingThermostat.mo"


def test_discover_class_and_source_root():
    assert discover_class(EXAMPLE) == "PyBogExamples.ZoneCoolingThermostat"
    assert source_root(EXAMPLE, "PyBogExamples.ZoneCoolingThermostat") == EXAMPLE.parents[1]


def test_doctor_reports_image(capsys, monkeypatch):
    monkeypatch.delenv("PYBOG_TOOLCHAIN_IMAGE", raising=False)
    code = main(["doctor"])
    out = capsys.readouterr().out
    assert "ghcr.io/bbartling/pybog-toolchain@sha256:" in out
    assert "latest" not in out
    assert code in (0, 1)


def test_validate_missing_archive(tmp_path: Path, capsys):
    assert main(["validate", str(tmp_path / "missing.bog")]) == 2
    assert "cannot read" in capsys.readouterr().err


def test_report_missing(tmp_path: Path, capsys):
    assert main(["report", str(tmp_path)]) == 2
    assert "no report" in capsys.readouterr().err


def test_check_without_toolchain_or_native_fails_cleanly(tmp_path: Path, monkeypatch, capsys):
    monkeypatch.setenv("PYBOG_IN_TOOLCHAIN", "0")
    monkeypatch.setattr("bog_builder.engineering.docker_available", lambda: False)
    source = tmp_path / "Seq.mo"
    source.write_text("block Seq\nend Seq;\n", encoding="utf-8")
    assert main(["check", str(source), "--backend", "container"]) == 2
    assert "Docker is not available" in capsys.readouterr().err
