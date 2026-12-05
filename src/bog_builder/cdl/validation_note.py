"""Cross-engine validation notes for CDL/G36 example wire sheets.

PyBog emits the .bog; obc is the reference compiler/structure check; OCE is
an independent simulation check. Verdicts are read from validation/RESULTS.md
and pinned revisions from validation/pins.json.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

_REPO = Path(__file__).resolve().parents[3]
_RESULTS = _REPO / "validation" / "RESULTS.md"
_PINS = _REPO / "validation" / "pins.json"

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
}

_STATUS_WORDS = frozenset({"pass", "fail", "skip", "unsupported", "error"})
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
    if parent == "g36":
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
) -> str:
    return (
        "Validation (cross-engine)\n"
        f"PyBog: {pybog}\n"
        f"obc ({obc_label}): {obc}\n"
        f"OCE ({oce_label}): {oce}"
    )


def verdict_note_for_source(
    relative_source: Path | str,
    *,
    results_text: str | None = None,
    pins: dict[str, Any] | None = None,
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
    )


def add_cross_engine_validation_note(
    builder,
    relative_source: Path | str,
    *,
    results_text: str | None = None,
    pins: dict[str, Any] | None = None,
    component_name: str = "Validation",
) -> str:
    """Add a stock control:StringWritable with the three-engine verdict."""
    note = verdict_note_for_source(
        relative_source, results_text=results_text, pins=pins
    )
    builder.add_string_writable(component_name, default_value=note)
    return note