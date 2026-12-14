"""HandleAudit: colliding h: across archives breaks Application Director paste."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from bog_builder import BogFolderBuilder

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "wb_queue"))

from handle_audit import audit_handle_collisions  # noqa: E402


def _tiny_bog(path: Path, *, handle_base: int, name: str) -> None:
    b = BogFolderBuilder(name, handle_base=handle_base)
    b.add_numeric_writable("x", default_value=1.0)
    b.save(str(path))


def test_handle_audit_ok_disjoint(tmp_path: Path) -> None:
    a = tmp_path / "a.bog"
    b = tmp_path / "b.bog"
    _tiny_bog(a, handle_base=0x1000, name="A")
    _tiny_bog(b, handle_base=0x2000, name="B")
    assert audit_handle_collisions([tmp_path], label="test") == []


def test_handle_audit_detects_collision(tmp_path: Path) -> None:
    a = tmp_path / "a.bog"
    b = tmp_path / "b.bog"
    _tiny_bog(a, handle_base=0x1000, name="A")
    _tiny_bog(b, handle_base=0x1000, name="B")
    clashes = audit_handle_collisions([tmp_path], label="test")
    assert clashes
    assert any("reused" in line for line in clashes)


def test_handle_audit_skips_committed_copies(tmp_path: Path) -> None:
    live = tmp_path / "sample.bog"
    copy = tmp_path / "sample_committed.bog"
    _tiny_bog(live, handle_base=0x1000, name="Sample")
    copy.write_bytes(live.read_bytes())
    assert audit_handle_collisions([tmp_path], label="test") == []
