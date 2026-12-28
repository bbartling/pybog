"""Niagara test pack generation does not claim a Niagara result."""

import json
import zipfile
from pathlib import Path

from bog_builder.cli import main
from bog_builder.test_pack import generate_test_pack


def _archive(path: Path) -> None:
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("file.xml", "<bajaObjectGraph version='4.0'/>")


def test_generate_test_pack_records_hashes_and_not_run(tmp_path: Path):
    archive = tmp_path / "Example.bog"
    _archive(archive)
    output = tmp_path / "test-pack"
    manifest = generate_test_pack([archive], output)
    assert manifest["niagara_bogcheck"] == "NOT RUN"
    assert manifest["niagara_runtime"] == "NOT RUN"
    written = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    assert written["archives"][0]["sha256"] == manifest["archives"][0]["sha256"]
    assert (output / "bogs" / "Example.bog").is_file()
    assert (output / "bogcheck" / "run.ps1").is_file()
    assert (output / "Test-PyBogNiagara.ps1").is_file()
    assert "have not been decoded" in (output / "README.md").read_text(encoding="utf-8")


def test_generate_test_pack_cli(tmp_path: Path, capsys):
    archive = tmp_path / "Example.bog"
    _archive(archive)
    output = tmp_path / "pack"
    assert main(["generate-test-pack", str(archive), "-o", str(output)]) == 0
    assert "NOT RUN" in capsys.readouterr().out
