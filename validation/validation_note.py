"""Cross-engine validation notes for CDL/G36 example wire sheets.

PyBog emits the .bog; obc is the reference compiler/structure check; OCE is
an independent simulation check. Verdicts are read from validation/RESULTS.md
and pinned revisions from validation/pins.json.

This module reads those files from the repository, so it lives beside them and
is not part of the installed ``bog_builder`` package.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

_REPO = Path(__file__).resolve().parents[1]
_RESULTS = _REPO / "validation" / "RESULTS.md"
_PINS = _REPO / "validation" / "pins.json"
_RESULTS_SOURCES = _REPO / "validation" / "results_sources.json"
_CASES = _REPO / "validation" / "cases.json"

# Elementary example stems that have a dedicated RESULTS.md row.
# Prefer the LBNL replay case when both a step fixture and an LBNL case exist.
ELEMENTARY_CASE_IDS = {
    "reals_add": "lbnl.reals.add",
    "reals_greater": "lbnl.reals.greater",
    "logical_and": "lbnl.logical.and",
    "logical_xor": "lbnl.logical.xor",
    "reals_modulo": "lbnl.reals.modulo",
    "reals_limit_slew_rate": "lbnl.reals.limit_slew",
    "psychrometrics_wetbulb": "lbnl.psychrometrics.wetbulb",
    "psychrometrics_dewpoint": "lbnl.psychrometrics.dewpoint",
    "psychrometrics_enthalpy": "lbnl.psychrometrics.enthalpy",
    "time_suppression": "lbnl.g36.time_suppression_pos",
    "reals_sin": "lbnl.reals.sin",
    "reals_cos": "lbnl.reals.cos",
    "reals_tan": "lbnl.reals.tan",
    "reals_asin": "lbnl.reals.asin",
    "reals_acos": "lbnl.reals.acos",
    "reals_atan": "lbnl.reals.atan",
    "reals_atan2": "lbnl.reals.atan2",
    "reals_exp": "lbnl.reals.exp",
    "reals_log": "lbnl.reals.log",
    "reals_log10": "lbnl.reals.log10",
    "reals_sqrt": "lbnl.reals.sqrt",
    "reals_derivative": "lbnl.reals.derivative",
    "logical_multi_or": "lbnl.logical.multi_or",
    "reals_multiply": "lbnl.reals.multiply",
    "reals_divide": "lbnl.reals.divide",
    "reals_add_parameter": "lbnl.reals.add_parameter",
    "reals_greater_threshold": "lbnl.reals.greater_threshold",
    "reals_less_threshold": "lbnl.reals.less_threshold",
    "reals_less": "lbnl.reals.less",
    "reals_multi_max": "lbnl.reals.multi_max",
    "reals_multi_min": "lbnl.reals.multi_min",
    "reals_round": "lbnl.reals.round",
    "conversion_boolean_to_integer": "lbnl.conversions.boolean_to_integer",
    "conversion_real_to_integer": "lbnl.conversions.real_to_integer",
    "integers_abs": "lbnl.integers.abs",
    "integers_add_parameter": "lbnl.integers.add_parameter",
    "integers_equal": "lbnl.integers.equal",
    "integers_greater_equal": "lbnl.integers.greater_equal",
    "integers_greater_threshold": "lbnl.integers.greater_threshold",
    "integers_greater_equal_threshold": "lbnl.integers.greater_equal_threshold",
    "integers_less": "lbnl.integers.less",
    "integers_less_equal": "lbnl.integers.less_equal",
    "integers_less_threshold": "lbnl.integers.less_threshold",
    "integers_less_equal_threshold": "lbnl.integers.less_equal_threshold",
    "integers_max": "lbnl.integers.max",
    "integers_min": "lbnl.integers.min",
    "integers_multiply": "lbnl.integers.multiply",
    "integers_multi_sum": "lbnl.integers.multi_sum",
    "logical_edge": "lbnl.logical.edge",
    "logical_falling_edge": "lbnl.logical.falling_edge",
    "logical_change": "lbnl.logical.change",
    "discrete_triggered_sampler": "lbnl.discrete.triggered_sampler",
}

_STATUS_WORDS = frozenset({"pass", "fail", "skip", "unsupported", "error", "unverified"})
_ROW = re.compile(
    r"^\|\s*`([^`]+)`\s*[—-]\s*([^|]+)\|\s*([^|]+)\|\s*([^|]+)\|\s*([^|]+)\s*\|\s*$"
)


def _status(cell: str) -> str:
    parts = cell.split(";")[0].strip().split()
    if not parts:
        return "skip"
    token = parts[0].lower()
    return token if token in _STATUS_WORDS else "skip"


def parse_results_table(text: str) -> dict[str, dict[str, str]]:
    """Parse the RESULTS.md case table into id -> engine status cells."""
    rows: dict[str, dict[str, str]] = {}
    for line in text.splitlines():
        match = _ROW.match(line.strip())
        if not match:
            continue
        case_id, name, pybog, oce, obc = (part.strip() for part in match.groups())
        rows[case_id] = {
            "name": name,
            "pybog": _status(pybog),
            "oce": _status(oce),
            "obc": _status(obc),
        }
    return rows


def load_pins(path: Path | None = None) -> dict[str, Any]:
    pin_path = path or _PINS
    if not pin_path.is_file():
        return {}
    return json.loads(pin_path.read_text(encoding="utf-8"))


def short_sha(value: str, length: int = 7) -> str:
    value = value.strip()
    return value[:length] if value else "unknown"


def pin_labels(pins: dict[str, Any] | None = None) -> tuple[str, str]:
    pins = pins if pins is not None else load_pins()
    oce = pins.get("open_control_engine") or {}
    obc = pins.get("obc") or {}
    oce_tag = oce.get("tag") or ""
    oce_sha = short_sha(str(oce.get("commit", "")))
    obc_sha = short_sha(str(obc.get("commit", "")))
    oce_label = " ".join(part for part in (oce_tag, oce_sha) if part) or "unpinned"
    return oce_label, obc_sha or "unpinned"


def case_id_for_source(relative_source: Path | str) -> str | None:
    path = Path(relative_source)
    stem = path.stem
    parent = path.parent.name
    if parent in ("g36", "importer_fixtures"):
        if stem in ELEMENTARY_CASE_IDS:
            return ELEMENTARY_CASE_IDS[stem]
        return f"g36.import.{stem}"
    if parent == "elementary":
        return ELEMENTARY_CASE_IDS.get(stem)
    return ELEMENTARY_CASE_IDS.get(stem)


def format_validation_note(
    *,
    pybog: str,
    obc: str,
    oce: str,
    oce_label: str,
    obc_label: str,
    case_id: str | None = None,
    export_line: str | None = None,
    source_sha256: str | None = None,
    evidence_file: str | None = None,
) -> str:
    lines = [
        "Validation (cross-engine)",
        f"Offline CDL replay{f' of {case_id}' if case_id else ''} (not this archive):",
        f"PyBog: {pybog}",
        f"obc ({obc_label}): {obc}",
        f"OCE ({oce_label}): {oce}",
    ]
    if export_line:
        lines.append(f"Export: {export_line}")
    if source_sha256:
        lines.append(f"Source sha256: {source_sha256[:16]}")
    lines.append(
        "Archive decode, station runtime and visual review: "
        + (f"see {evidence_file}" if evidence_file else "UNTESTED")
    )
    return "\n".join(lines)


def export_summary(diagnostics) -> str:
    """One line for the wire sheet: does the archive behave like the replay?"""
    blocking = [d for d in diagnostics if d.blocking]
    if not blocking:
        return "stock blocks; replay evaluates the exported blocks"
    kinds = ", ".join(sorted({d.fidelity.value for d in blocking}))
    return f"{len(blocking)} blocking finding(s) ({kinds}); archive differs from replay"


def offline_evidence_for_source(
    relative_source: Path | str,
    source_path: Path,
    *,
    results_text: str | None = None,
) -> dict[str, Any]:
    """Offline-parity verdict for a source, bound to the inputs the harness used.

    The verdict is ``STALE`` when any input the harness hashed has changed
    since RESULTS.md was generated.
    """
    from .evidence import text_sha256

    case_id = case_id_for_source(relative_source)
    if case_id is None:
        return {"status": "none", "detail": "no validation case for this source"}
    text = results_text
    if text is None:
        text = _RESULTS.read_text(encoding="utf-8") if _RESULTS.is_file() else ""
    row = parse_results_table(text).get(case_id)
    if row is None:
        return {"status": "none", "case_id": case_id, "detail": "case missing from RESULTS.md"}
    recorded = (
        json.loads(_RESULTS_SOURCES.read_text(encoding="utf-8")).get(case_id, {})
        if _RESULTS_SOURCES.is_file()
        else {}
    )
    stale = []
    for key in ("cdl_document", "reference", "fixture"):
        rel = recorded.get(key)
        if not rel:
            continue
        for base in (_REPO / "validation", _REPO):
            candidate = base / rel
            if candidate.is_file():
                if text_sha256(candidate) != recorded.get(f"{key}_sha256"):
                    stale.append(rel)
                break
    doc = recorded.get("cdl_document")
    same_doc = bool(doc) and (_REPO / doc).resolve() == Path(source_path).resolve()
    out: dict[str, Any] = {
        "status": "STALE" if stale or not recorded else "recorded",
        "case_id": case_id,
        "scope": "this source document" if same_doc else f"block class via {doc or 'step fixture'}",
        "engines": {"pybog": row["pybog"], "obc": row["obc"], "oce": row["oce"]},
        "inputs": recorded,
    }
    if stale:
        out["detail"] = f"inputs changed since RESULTS.md: {', '.join(stale)}"
    elif not recorded:
        out["detail"] = "results_sources.json has no digests for this case"
    return out


def verdict_note_for_source(
    relative_source: Path | str,
    *,
    results_text: str | None = None,
    pins: dict[str, Any] | None = None,
    export_line: str | None = None,
    source_sha256: str | None = None,
    evidence_file: str | None = None,
) -> str:
    text = results_text
    if text is None:
        text = _RESULTS.read_text(encoding="utf-8") if _RESULTS.is_file() else ""
    rows = parse_results_table(text)
    case_id = case_id_for_source(relative_source)
    row = rows.get(case_id or "")
    if row is None:
        pybog = obc = oce = "skip"
    else:
        pybog, obc, oce = row["pybog"], row["obc"], row["oce"]
    oce_label, obc_label = pin_labels(pins)
    return format_validation_note(
        pybog=pybog,
        obc=obc,
        oce=oce,
        oce_label=oce_label,
        obc_label=obc_label,
        case_id=case_id if row is not None else None,
        export_line=export_line,
        source_sha256=source_sha256,
        evidence_file=evidence_file,
    )


def add_cross_engine_validation_note(
    builder,
    relative_source: Path | str,
    *,
    results_text: str | None = None,
    pins: dict[str, Any] | None = None,
    export_line: str | None = None,
    source_sha256: str | None = None,
    evidence_file: str | None = None,
) -> str:
    """Append the three-engine verdict and source fingerprint to the wire-sheet note.

    The verdict goes into the folder's ``b:WsTextBlock`` developer note (see
    :meth:`BogFolderBuilder.append_text_note`), not into a control point. It
    carries the source digest but not the archive digest (writing the note
    changes the archive); the archive digest is in the sidecar
    ``<name>.evidence.json`` named by ``evidence_file``.
    """
    note = verdict_note_for_source(
        relative_source,
        results_text=results_text,
        pins=pins,
        export_line=export_line,
        source_sha256=source_sha256,
        evidence_file=evidence_file,
    )
    builder.append_text_note(note)
    return note
