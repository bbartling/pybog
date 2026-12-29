"""Massive Workbench batch inventory and receipts (#125)."""

import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
WB = REPO / "tools" / "wb_queue"
sys.path.insert(0, str(WB))

from wb_batch_core import BatchJob, plan_sources, run_batch  # noqa: E402


def test_missing_source_directory_raises(tmp_path: Path):
    job = BatchJob("t", (tmp_path / "missing",), tmp_path / "out", 0x1000, ("a.json",))
    with pytest.raises(FileNotFoundError, match="missing source"):
        plan_sources(job)


def test_duplicate_stem_rejected(tmp_path: Path):
    src = tmp_path / "src"
    src.mkdir()
    (src / "dup.json").write_text('{"name":"x","blocks":[],"connections":[]}', encoding="utf-8")
    job = BatchJob("t", (src,), tmp_path / "out", 0x1000, ("dup.json", "dup.json"))
    with pytest.raises(ValueError, match="duplicate output identity"):
        plan_sources(job)


def test_inventory_missing_file(tmp_path: Path):
    src = tmp_path / "src"
    src.mkdir()
    (src / "one.json").write_text("{}", encoding="utf-8")
    job = BatchJob("t", (src,), tmp_path / "out", 0x1000, ("one.json", "two.json"))
    with pytest.raises(ValueError, match="inventory missing"):
        plan_sources(job)


def test_empty_inventory_run_raises(tmp_path: Path):
    src = tmp_path / "src"
    src.mkdir()
    job = BatchJob("t", (src,), tmp_path / "out", 0x1000, ())

    def save(_d, _o, _h):
        pass

    with pytest.raises(ValueError, match="empty batch"):
        run_batch(job, save=save, refusal_allowlist=frozenset())


def test_receipts_and_refusal_allowlist(tmp_path: Path):
    src = tmp_path / "src"
    src.mkdir()
    doc = {"name": "x", "blocks": [], "connections": []}
    (src / "ok.json").write_text(json.dumps(doc), encoding="utf-8")
    (src / "skip.json").write_text(json.dumps(doc), encoding="utf-8")
    out = tmp_path / "out"
    job = BatchJob("t", (src,), out, 0x2000, ("ok.json", "skip.json"))

    def save(document, path, handle_base):
        path.write_bytes(b"bog")

    ok, bad = run_batch(job, save=save, refusal_allowlist=frozenset({"skip"}))
    assert len(ok) == 1
    assert ok[0].handle_base == 0x2000
    assert ok[0].sha256
    assert any("skip" in line for line in bad)