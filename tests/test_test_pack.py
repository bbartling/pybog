"""Niagara test pack generation does not claim a Niagara result."""

import zipfile
from pathlib import Path

from bog_builder import test_pack
from bog_builder.cli import main


def _archive(path: Path) -> None:
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("file.xml", "<bajaObjectGraph version='4.0'/>")


def _fake_image(monkeypatch, tmp_path: Path) -> None:
    bogcheck = tmp_path / "bogcheck-src"
    bogcheck.mkdir()
    (bogcheck / "run.ps1").write_text("ok", encoding="utf-8")
    script = tmp_path / "Test-PyBogNiagara.ps1"
    script.write_text("ok", encoding="utf-8")
    monkeypatch.setattr(test_pack, "IMAGE_BOGCHECK", bogcheck)
    monkeypatch.setattr(test_pack, "IMAGE_SCRIPT", script)


def test_generate_test_pack_records_hashes_and_not_run(tmp_path: Path, monkeypatch):
    _fake_image(monkeypatch, tmp_path)
    archive = tmp_path / "Example.bog"
    _archive(archive)
    output = tmp_path / "test-pack"
    manifest = test_pack.generate_test_pack([archive], output)
    assert manifest["niagara_bogcheck"] == "NOT RUN"
    assert manifest["niagara_runtime"] == "NOT RUN"
    assert (output / "bogs" / "Example.bog").is_file()
    assert (output / "bogcheck" / "run.ps1").is_file()
    assert (output / "Test-PyBogNiagara.ps1").is_file()
    assert "have not been decoded" in (output / "README.md").read_text(encoding="utf-8")


def test_generate_test_pack_cli_requires_toolchain(tmp_path: Path, monkeypatch, capsys):
    monkeypatch.setattr("bog_builder.engineering.in_toolchain", lambda: False)
    monkeypatch.setattr("bog_builder.engineering.docker_available", lambda: False)
    archive = tmp_path / "Example.bog"
    _archive(archive)
    assert main(["generate-test-pack", str(archive), "-o", str(tmp_path / "pack")]) == 2
    assert "toolchain image" in capsys.readouterr().err
