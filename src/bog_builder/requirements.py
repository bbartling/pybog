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
    outputs = data.get("outputs")
    if outputs is None:
        output = data.get("output", "seq.yFan")
        if not isinstance(output, str) or not output:
            raise ValueError(f"{path}: output must be a column name")
        outputs = [output]
    if not isinstance(outputs, list) or not outputs or not all(
        isinstance(name, str) and name for name in outputs
    ):
        raise ValueError(f"{path}: outputs must be a list of column names")
    data["outputs"] = outputs
    data["output"] = outputs[0]
    expected_names = [name.rsplit(".", 1)[-1] for name in outputs]
    data["expected_names"] = expected_names
    data["expected_name"] = expected_names[0]
    kind = data.get("output_kind", "boolean")
    if kind not in {"boolean", "real"}:
        raise ValueError(f"{path}: output_kind must be boolean or real")
    data["output_kind"] = kind
    stop_time = data.get("stop_time")
    if stop_time is not None and (
        isinstance(stop_time, bool)
        or not isinstance(stop_time, (int, float))
        or not math.isfinite(stop_time)
        or stop_time < 0
    ):
        raise ValueError(f"{path}: stop_time must be a finite number")
    tolerance = data.get("output_tolerance", 0.01)
    if (
        isinstance(tolerance, bool)
        or not isinstance(tolerance, (int, float))
        or not math.isfinite(tolerance)
        or tolerance < 0
    ):
        raise ValueError(f"{path}: output_tolerance must be a finite number")
    data["output_tolerance"] = float(tolerance)
    input_tolerance = data.get("input_tolerance", 1e-6)
    if (
        isinstance(input_tolerance, bool)
        or not isinstance(input_tolerance, (int, float))
        or not math.isfinite(input_tolerance)
        or input_tolerance < 0
    ):
        raise ValueError(f"{path}: input_tolerance must be a finite number")
    data["input_tolerance"] = float(input_tolerance)
    for index, case in enumerate(data["cases"]):
        if not isinstance(case, dict):
            raise ValueError(f"{path}: case {index} is not an object")
        time = case.get("time")
        if not isinstance(time, (int, float)) or isinstance(time, bool) or not math.isfinite(time):
            raise ValueError(f"{path}: case {index} time must be a finite number")
        if time < 0 or (stop_time is not None and time > float(stop_time)):
            raise ValueError(f"{path}: case {index} time is outside the simulation range")
        for expected_name in expected_names:
            value = case.get(expected_name)
            if kind == "boolean" and not isinstance(value, bool):
                raise ValueError(f"{path}: case {index} {expected_name} must be true or false")
            if kind == "real" and (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
            ):
                raise ValueError(f"{path}: case {index} {expected_name} must be a finite number")
        for key, value in case.items():
            if key in {"time", *expected_names}:
                continue
            if isinstance(value, bool):
                continue
            if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value):
                continue
            raise ValueError(f"{path}: case {index} {key} must be a boolean or a finite number")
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


def resolve_engineering_trace_outputs(
    output_specs: list[str],
    *,
    driver: str,
    controller_outputs: frozenset[str],
    controller_inputs: frozenset[str],
    csv_columns: frozenset[str],
) -> tuple[list[str], str | None]:
    """Map requirement outputs to ``driver.short`` trace columns from compiler metadata."""
    resolved: list[str] = []
    for spec in output_specs:
        if "." in spec:
            prefix, short = spec.rsplit(".", 1)
        else:
            prefix, short = "", spec
        if prefix and prefix != driver:
            return [], f"output {spec!r} is not under driver instance {driver!r}"
        if short in controller_inputs and short not in controller_outputs:
            return [], f"output {spec!r} names a controller input, not an output"
        if short not in controller_outputs:
            return [], f"output {spec!r} is not a public controller output"
        canonical = f"{driver}.{short}"
        if canonical not in csv_columns:
            return [], f"trace has no column {canonical}"
        aliases = [col for col in csv_columns if col == short or col.endswith(f".{short}")]
        if len(aliases) > 1:
            return [], f"ambiguous trace columns for {short!r}: {sorted(aliases)}"
        if spec in csv_columns and spec != canonical:
            return [], f"compare {canonical}, not unrelated column {spec!r}"
        resolved.append(canonical)
    return resolved, None


def _input_columns(requirements: dict[str, Any]) -> list[str]:
    names = []
    for name in requirements.get("observe", []):
        if name != "time" and name not in names:
            names.append(name)
    expected = set(requirements.get("expected_names", []))
    for case in requirements["cases"]:
        for key in case:
            if key == "time" or key in expected:
                continue
            column = key
            observed = requirements.get("observe", [])
            for name in observed:
                if name == key or name.rsplit(".", 1)[-1] == key:
                    column = name
                    break
            if column not in names:
                names.append(column)
    return names


def check_trace(
    requirements: dict[str, Any],
    csv_path: Path,
    output_column: str,
    *,
    tolerance: float = 1e-6,
    engineering_mode: bool = False,
    driver: str = "seq",
    controller_outputs: frozenset[str] | None = None,
    controller_inputs: frozenset[str] | None = None,
) -> dict[str, Any]:
    with csv_path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if "expected_names" not in requirements:
        requirements = dict(requirements)
        requirements["expected_names"] = [
            name.rsplit(".", 1)[-1] for name in (requirements.get("outputs") or [output_column])
        ]
        requirements.setdefault("expected_name", requirements["expected_names"][0])
    output_specs = list(requirements.get("outputs") or [output_column])
    outputs = output_specs
    if engineering_mode:
        if controller_outputs is None or controller_inputs is None:
            return {
                "status": "FAIL",
                "diagnostics": "engineering trace check missing controller connector metadata",
                "failures": [],
            }
        header = frozenset(rows[0]) if rows else frozenset()
        resolved, err = resolve_engineering_trace_outputs(
            output_specs,
            driver=driver,
            controller_outputs=controller_outputs,
            controller_inputs=controller_inputs,
            csv_columns=header,
        )
        if err:
            return {"status": "FAIL", "diagnostics": err, "failures": []}
        outputs = resolved
    if not rows or "time" not in rows[0] or any(name not in rows[0] for name in outputs):
        missing = next((name for name in outputs if not rows or name not in rows[0]), output_column)
        return {
            "status": "FAIL",
            "diagnostics": f"{csv_path} has no column {missing}",
            "failures": [],
        }
    failures = []
    observed = _input_columns(requirements)
    column_for = {}
    for name in observed:
        exact = name if "." in name else f"{requirements.get('driver', 'seq')}.{name}"
        if exact in rows[0]:
            column_for[name] = exact
            continue
        return {"status": "FAIL", "diagnostics": f"{csv_path} has no exact column {name}", "failures": []}
    kind = requirements.get("output_kind", "boolean")
    output_tolerance = float(requirements.get("output_tolerance", 0.01))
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
            tuple(row.get(name, "") for name in ["time", *outputs, *[column_for[item] for item in observed]])
            for row in matches
        }
        if len(signatures) != 1:
            failures.append({"time": target, "reason": "ambiguous sample at this time"})
            continue
        sample = matches[0]
        for column in outputs:
            expected_name = column.rsplit(".", 1)[-1]
            try:
                if kind == "boolean":
                    actual: Any = _as_bool(sample[column])
                    matched = actual == case[expected_name]
                else:
                    actual = _as_number(sample[column])
                    matched = abs(actual - float(case[expected_name])) <= output_tolerance
            except (TypeError, ValueError) as exc:
                failures.append({"time": target, "reason": str(exc)})
                continue
            if not matched:
                failures.append(
                    {
                        "time": target,
                        "output": expected_name,
                        "expected": case[expected_name],
                        "actual": actual,
                        "sample_time": float(sample["time"]),
                    }
                )
        for name in observed:
            expected = _case_value(case, name)
            column = column_for.get(name, name)
            if expected is None or column not in sample:
                failures.append({"time": target, "reason": f"missing observed input {name}"})
                continue
            raw = sample[column]
            try:
                if isinstance(expected, bool):
                    if _as_bool(raw) != expected:
                        failures.append({"time": target, "reason": f"{name} was {raw}"})
                elif abs(_as_number(raw) - float(expected)) > float(
                    requirements.get("input_tolerance", 1e-6)
                ):
                    failures.append({"time": target, "reason": f"{name} was {raw}"})
            except (TypeError, ValueError) as exc:
                failures.append({"time": target, "reason": f"{name}: {exc}"})
    return {
        "status": "PASS" if not failures else "FAIL",
        "cases": len(requirements["cases"]),
        "failures": failures,
    }
