"""Evidence levels: artifact-bound manifests and honest no-peer verdicts."""

from __future__ import annotations

import json
from pathlib import Path

from bog_builder import BogFolderBuilder
from bog_builder.cdl import import_cdl_json
from validation import validation_note
from validation.evidence import (
    STALE,
    UNTESTED,
    build_manifest,
    evidence_path,
    file_sha256,
    ingest_bogcheck,
    parse_bogcheck_log,
    verify,
    write_manifest,
)
from validation.harness.report import _cell
from validation.harness.runners import ImplResult

REPO = Path(__file__).resolve().parents[1]
SRC = REPO / "examples" / "cdl_bogs" / "sources" / "elementary" / "reals_add.json"


def _export(tmp_path: Path) -> Path:
    builder = import_cdl_json(json.loads(SRC.read_text(encoding="utf-8")))
    bog = tmp_path / "reals_add.bog"
    builder.save(str(bog))
    manifest = build_manifest(
        bog,
        source_path=SRC,
        source_label="examples/cdl_bogs/sources/elementary/reals_add.json",
        policy="exploratory",
        export_diagnostics=builder.export_diagnostics,
        offline=validation_note.offline_evidence_for_source("elementary/reals_add.json", SRC),
        pins_path=REPO / "validation" / "pins.json",
    )
    write_manifest(bog, manifest)
    return bog


def _log_for(bog: Path, status: str = "PASS") -> str:
    return (
        "RUNTIME  baja=4.15.3.28  java=1.8.0_472\n"
        "============================================================\n"
        f"{status}  {bog}\n"
        f"  sha256={file_sha256(bog)}\n"
        "  rootType=baja:UnrestrictedFolder  components=4  links=3  decoderWarnings=0\n"
        "\nSUMMARY  files=1  passed=1  failed=0\n"
    )


def test_manifest_separates_verdicts(tmp_path: Path) -> None:
    bog = _export(tmp_path)
    m = json.loads(evidence_path(bog).read_text(encoding="utf-8"))
    assert m["artifact"]["sha256"] == file_sha256(bog)
    v = m["verdicts"]
    assert v["archive_decode"]["pybog_validator"]["status"] == "pass"
    assert v["archive_decode"]["niagara_decode"]["status"] == UNTESTED
    assert v["native_runtime"]["status"] == UNTESTED
    assert v["visual_inspection"]["status"] == UNTESTED
    assert v["offline_parity"]["case_id"] == "lbnl.reals.add"
    assert v["offline_parity"]["scope"].startswith("block class via")


def test_bogcheck_result_binds_to_digest(tmp_path: Path) -> None:
    bog = _export(tmp_path)
    log = tmp_path / "bogcheck-out.txt"
    log.write_text(_log_for(bog), encoding="utf-8")
    assert ingest_bogcheck(tmp_path, [log])["pass"] == 1
    decode = json.loads(evidence_path(bog).read_text(encoding="utf-8"))["verdicts"]["archive_decode"]
    assert decode["niagara_decode"]["status"] == "pass"
    assert decode["niagara_decode"]["runtime"]["baja"] == "4.15.3.28"
    assert verify(tmp_path) == []


def test_changed_export_cannot_inherit_pass(tmp_path: Path) -> None:
    bog = _export(tmp_path)
    log = tmp_path / "bogcheck-out.txt"
    log.write_text(_log_for(bog), encoding="utf-8")
    # Re-export a different archive under the same name after BogCheck ran.
    other = BogFolderBuilder("Other", debug=False)
    other.add_numeric_writable("x", default_value=1.0)
    other.save(str(bog))
    assert verify(tmp_path) and "changed" in verify(tmp_path)[0]
    counts = ingest_bogcheck(tmp_path, [log])
    assert counts["stale"] == 1 and counts["pass"] == 0
    decode = json.loads(evidence_path(bog).read_text(encoding="utf-8"))["verdicts"]["archive_decode"]
    assert decode["niagara_decode"]["status"] == STALE


def test_log_without_digest_is_ignored() -> None:
    assert parse_bogcheck_log("PASS  C:/x.bog\nSUMMARY  files=1  passed=1  failed=0\n") == {}


def test_no_peer_cell_reports_no_match_count() -> None:
    cell = _cell(ImplResult("unverified", detail="trace produced / unverified (no peer engine ran this case)"))
    assert cell.startswith("unverified")
    assert "max_err" not in cell and "/5" not in cell


def test_offline_parity_goes_stale_when_inputs_change(tmp_path: Path, monkeypatch) -> None:
    recorded = json.loads((REPO / "validation" / "results_sources.json").read_text(encoding="utf-8"))
    case = recorded["g36.import.chiller_staging"]
    case = dict(case, cdl_document_sha256="0" * 64)
    fake = tmp_path / "results_sources.json"
    fake.write_text(json.dumps({"g36.import.chiller_staging": case}), encoding="utf-8")
    monkeypatch.setattr(validation_note, "_RESULTS_SOURCES", fake)
    src = REPO / "examples" / "cdl_bogs" / "sources" / "importer_fixtures" / "chiller_staging.json"
    out = validation_note.offline_evidence_for_source("importer_fixtures/chiller_staging.json", src)
    assert out["status"] == "STALE"
    assert out["scope"] == "this source document"


def test_wire_sheet_note_separates_replay_from_archive() -> None:
    note = validation_note.verdict_note_for_source(
        "importer_fixtures/time_suppression.json",
        export_line="1 blocking finding(s) (offline_substitute); archive differs from replay",
        source_sha256="ab" * 32,
        evidence_file="time_suppression.evidence.json",
    )
    assert "Offline CDL replay of lbnl.g36.time_suppression_pos (not this archive):" in note
    assert "archive differs from replay" in note
    assert "Source sha256: " + "ab" * 8 in note
    assert "see time_suppression.evidence.json" in note
