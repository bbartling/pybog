"""Independent sequence requirements checked against an OpenModelica trace.

Expected values come from the requirement file, not from the generated archive
and not from a second run of the same lowering.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any


def load_requirements(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not data.get("cases"):
        raise ValueError(f"{path}: requirement file has no cases")
    return data


def _as_bool(value: str) -> bool:
    text = value.strip().lower()
    if text in {"1", "1.0", "true"}:
        return True
    if text in {"0", "0.0", "false"}:
        return False
    raise ValueError(f"not a boolean sample: {value}")


def check_trace(requirements: dict[str, Any], csv_path: Path, output_column: str) -> dict[str, Any]:
    with csv_path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if not rows or output_column not in rows[0]:
        return {
            "status": "FAIL",
            "diagnostics": f"{csv_path} has no column {output_column}",
            "failures": [],
        }
    failures = []
    for case in requirements["cases"]:
        target = float(case["time"])
        sample = min(rows, key=lambda row: abs(float(row["time"]) - target))
        actual = _as_bool(sample[output_column])
        if actual != bool(case["yFan"]):
            failures.append(
                {
                    "time": target,
                    "expected": bool(case["yFan"]),
                    "actual": actual,
                    "sample_time": float(sample["time"]),
                }
            )
    return {
        "status": "PASS" if not failures else "FAIL",
        "cases": len(requirements["cases"]),
        "failures": failures,
    }
