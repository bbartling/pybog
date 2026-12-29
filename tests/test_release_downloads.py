"""The shipped host launcher, sample and wheel identify the same tested image."""

import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

from bog_builder import __version__
from bog_builder.engineering import image_reference

ROOT = Path(__file__).resolve().parents[1]


def test_downloads_use_tested_image(monkeypatch):
    monkeypatch.delenv("PYBOG_TOOLCHAIN_IMAGE", raising=False)
    monkeypatch.delenv("PYBOG_IN_TOOLCHAIN", raising=False)
    manifest = json.loads((ROOT / "pybog-toolchain.json").read_bytes())
    assert manifest["package_version"] == __version__
    assert image_reference() == manifest["image"] + "@" + manifest["image_digest"]
    for item in (ROOT / "pilot/SHA256SUMS").read_text().splitlines():
        digest, filename = item.split()
        path = ROOT / "pilot" / filename
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
    with ZipFile(ROOT / "pilot/PyBog-Windows.zip") as z:
        assert json.loads(z.read("PyBog-Windows/pybog-toolchain.json")) == manifest
        assert z.read("PyBog-Windows/AGENTS.md")
    with ZipFile(ROOT / "pilot/PyBog-ExhaustFan-Bench.zip") as z:
        prefix = "PyBog-ExhaustFan-Bench/"
        pack = json.loads(z.read(prefix + "manifest.json"))
        assert pack["image_digest"] == manifest["image_digest"]
        assert pack["pybog"] == __version__
        assert pack["niagara_bogcheck"] == pack["niagara_runtime"] == "NOT RUN"
        assert z.read(prefix + "FEEDBACK.md")
        assert pack["archives"]
        for entry in pack["archives"]:
            assert hashlib.sha256(z.read(prefix + entry["file"])).hexdigest() == entry["sha256"]
