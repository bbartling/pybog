"""Independent sequence requirements checked against an OpenModelica trace.

Expected values come from the requirement file, not from the generated archive
and not from a second run of the same lowering.
"""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from typing import Any

_TRUE = {"1", "1.0", "true"}
_FALSE = {"0", "0.0", "false"}


def load_requirements(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not data.get("cases"):
        raise ValueError(f"{path}: requirement file has no cases")
    if not isinstance(data.get("class"), str) or not data["class"]:
        raise ValueError(f"{path}: requirement file needs a class name")
    for index, case in enumerate(data["cases"]):
        if not isinstance(case, dict):
            raise ValueError(f"{path}: case {index} is not an object")
        time = case.get("time")
        if not isinstance(time, (int, float)) or isinstance(time, bool) or not math.isfinite(time):
            raise ValueError(f"{path}: case {index} time must be a finite number")
        if not isinstance(case.get("yFan"), bool):
            raise ValueError(f"{path}: case {index} yFan must be true or false")
    parameters = data.get("parameters", {})
    if parameters is None:
        parameters = {}
    if not isinstance(parameters, dict):
        raise ValueError(f"{path}: parameters must be an object")
    for key, value in parameters.items():
        if not isinstance(key, str) or not key:
            raise ValueError(f"{path}: parameter names must be strings")
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError(f"{path}: parameter {key} must be a finite number")
    data["parameters"] = parameters
    observe = data.get("observe", [])
    if observe is None:
        observe = []
    if not isinstance(observe, list) or not all(isinstance(name, str) and name for name in observe):
        raise ValueError(f"{path}: observe must be a list of column names")
    data["observe"] = observe
    return data


def _case_value(case: dict[str, Any], column: str) -> Any:
    if column in case:
        return case[column]
    return case.get(column.rsplit(".", 1)[-1])


def _as_bool(value: str) -> bool:
    text = value.strip().lower()
    if text in _TRUE:
        return True
    if text in _FALSE:
        return False
    raise ValueError(f"not a boolean sample: {value}")


def _as_number(value: str) -> float:
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"not a finite sample: {value}")
    return number


def check_trace(
    requirements: dict[str, Any],
    csv_path: Path,
    output_column: str,
    *,
    tolerance: float = 1e-6,
) -> dict[str, Any]:
    with csv_path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if not rows or output_column not in rows[0] or "time" not in rows[0]:
        return {
            "status": "FAIL",
            "diagnostics": f"{csv_path} has no column {output_column}",
            "failures": [],
        }
    failures = []
    observed = [name for name in requirements.get("observe", []) if name != "time"]
    missing_columns = [name for name in observed if name not in rows[0]]
    if missing_columns:
        return {
            "status": "FAIL",
            "diagnostics": f"{csv_path} has no column {missing_columns[0]}",
            "failures": [],
        }
    for case in requirements["cases"]:
        target = float(case["time"])
        matches = []
        for row in rows:
            try:
                sample_time = float(row["time"])
            except (TypeError, ValueError):
                failures.append({"time": target, "reason": "trace time is not a number"})
                matches = []
                break
            if not math.isfinite(sample_time):
                failures.append({"time": target, "reason": "trace time is not finite"})
                matches = []
                break
            if abs(sample_time - target) <= tolerance:
                matches.append(row)
        if failures and failures[-1].get("reason", "").startswith("trace time"):
            break
        if not matches:
            failures.append({"time": target, "reason": "no sample at this time"})
            continue
        signatures = {
            tuple(row.get(name, "") for name in ["time", output_column, *observed])
            for row in matches
        }
        if len(signatures) != 1:
            failures.append({"time": target, "reason": "ambiguous sample at this time"})
            continue
        sample = matches[0]
        try:
            actual = _as_bool(sample[output_column])
        except ValueError as exc:
            failures.append({"time": target, "reason": str(exc)})
            continue
        if actual != case["yFan"]:
            failures.append(
                {
                    "time": target,
                    "expected": case["yFan"],
                    "actual": actual,
                    "sample_time": float(sample["time"]),
                }
            )
        for name in observed:
            expected = _case_value(case, name)
            if expected is None or name not in sample:
                failures.append({"time": target, "reason": f"missing observed input {name}"})
                continue
            raw = sample[name]
            if isinstance(expected, bool):
                if _as_bool(raw) != expected:
                    failures.append({"time": target, "reason": f"{name} was {raw}"})
            elif abs(_as_number(raw) - float(expected)) > float(
                requirements.get("input_tolerance", 1e-6)
            ):
                failures.append({"time": target, "reason": f"{name} was {raw}"})
    return {
        "status": "PASS" if not failures else "FAIL",
        "cases": len(requirements["cases"]),
        "failures": failures,
    }
