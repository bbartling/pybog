"""build_cdl_bogs.py leaves no archive of a sequence it did not write this run."""

from __future__ import annotations

import importlib.util
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def _build_module():
    spec = importlib.util.spec_from_file_location(
        "build_cdl_bogs", REPO / "examples" / "cdl_bogs" / "build_cdl_bogs.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_archives_at_a_pre_move_path_are_removed(tmp_path: Path) -> None:
    build = _build_module()
    old = tmp_path / "g36"
    old.mkdir()
    moved = old / "time_suppression.bog"  # source now in importer_fixtures/
    moved.write_bytes(b"old")
    (old / "time_suppression.evidence.json").write_text("{}", encoding="utf-8")
    retired = old / "g36_sat_trim_respond.bog"  # source removed outright
    retired.write_bytes(b"old")
    unrelated = old / "not_a_source.bog"
    unrelated.write_bytes(b"keep")
    build.remove_legacy_outputs(tmp_path)
    assert not moved.exists()
    assert not (old / "time_suppression.evidence.json").exists()
    assert not retired.exists()
    assert unrelated.exists()


def test_remove_outputs_deletes_archive_and_sidecar(tmp_path: Path) -> None:
    build = _build_module()
    bog = tmp_path / "official" / "x.bog"
    bog.parent.mkdir()
    bog.write_bytes(b"old")
    build.evidence_path(bog).write_text("{}", encoding="utf-8")
    build.remove_outputs(tmp_path, Path("official/x.json"))
    assert not bog.exists() and not build.evidence_path(bog).exists()
