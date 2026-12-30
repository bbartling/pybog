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
_OUTPUT_KINDS = frozenset({"boolean", "real"})


def _finite_number(value: Any, *, label: str, path: Path) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{path}: {label} must be a finite number")
    return float(value)


def _normalize_output_entry(
    entry: Any,
    *,
    path: Path,
    index: int,
    default_kind: str,
    default_tolerance: float,
) -> dict[str, Any]:
    if isinstance(entry, str):
        if not entry:
            raise ValueError(f"{path}: outputs[{index}] must be a non-empty column name")
        short = entry.rsplit(".", 1)[-1]
        return {
            "column": entry,
            "expected_key": short,
            "kind": default_kind,
            "unit": None,
            "tolerance": default_tolerance,
        }
    if not isinstance(entry, dict):
        raise ValueError(f"{path}: outputs[{index}] must be a string or object")
    column = entry.get("column") or entry.get("name") or entry.get("output")
    if not isinstance(column, str) or not column:
        raise ValueError(f"{path}: outputs[{index}] needs column (trace column name)")
    kind = entry.get("kind") or entry.get("type") or default_kind
    if kind not in _OUTPUT_KINDS:
        raise ValueError(f"{path}: outputs[{index}] kind must be boolean or real")
    expected_key = entry.get("expected_key") or column.rsplit(".", 1)[-1]
    if not isinstance(expected_key, str) or not expected_key:
        raise ValueError(f"{path}: outputs[{index}] expected_key must be a non-empty string")
    unit = entry.get("unit")
    if unit is not None and (not isinstance(unit, str) or not unit):
        raise ValueError(f"{path}: outputs[{index}] unit must be a non-empty string")
    tolerance = entry.get("tolerance", default_tolerance)
    tolerance = _finite_number(tolerance, label=f"outputs[{index}].tolerance", path=path)
    if tolerance < 0:
        raise ValueError(f"{path}: outputs[{index}].tolerance must be non-negative")
    return {
        "column": column,
        "expected_key": expected_key,
        "kind": kind,
        "unit": unit,
        "tolerance": tolerance,
    }


def validate_requirements(data: dict[str, Any], path: Path) -> dict[str, Any]:
    """Normalize and validate a requirement payload (shared by load and tests)."""
    if not isinstance(data, dict) or not data.get("cases"):
        raise ValueError(f"{path}: requirement file has no cases")
    if not isinstance(data.get("class"), str) or not data["class"]:
        raise ValueError(f"{path}: requirement file needs a class name")

    default_kind = data.get("output_kind", "boolean")
    if default_kind not in _OUTPUT_KINDS:
        raise ValueError(f"{path}: output_kind must be boolean or real")
    default_tolerance = _finite_number(
        data.get("output_tolerance", 0.01),
        label="output_tolerance",
        path=path,
    )
    if default_tolerance < 0:
        raise ValueError(f"{path}: output_tolerance must be non-negative")

    outputs_raw = data.get("outputs")
    if outputs_raw is None:
        output = data.get("output", "seq.yFan")
        if not isinstance(output, str) or not output:
            raise ValueError(f"{path}: output must be a column name")
        outputs_raw = [output]
    if not isinstance(outputs_raw, list) or not outputs_raw:
        raise ValueError(f"{path}: outputs must be a non-empty list")

    output_specs = [
        _normalize_output_entry(
            item,
            path=path,
            index=index,
            default_kind=default_kind,
            default_tolerance=default_tolerance,
        )
        for index, item in enumerate(outputs_raw)
    ]
    expected_keys = [spec["expected_key"] for spec in output_specs]
    if len(expected_keys) != len(set(expected_keys)):
        raise ValueError(f"{path}: duplicate expected_key in outputs")

    columns = [spec["column"] for spec in output_specs]
    data["output_specs"] = output_specs
    data["outputs"] = columns
    data["output"] = columns[0]
    data["expected_names"] = expected_keys
    data["expected_name"] = expected_keys[0]
    data["output_kind"] = default_kind
    data["output_tolerance"] = default_tolerance

    stop_time = data.get("stop_time")
    if stop_time is not None:
        stop = _finite_number(stop_time, label="stop_time", path=path)
        if stop < 0:
            raise ValueError(f"{path}: stop_time must be non-negative")
        data["stop_time"] = stop

    input_tolerance = _finite_number(
        data.get("input_tolerance", 1e-6),
        label="input_tolerance",
        path=path,
    )
    if input_tolerance < 0:
        raise ValueError(f"{path}: input_tolerance must be non-negative")
    data["input_tolerance"] = input_tolerance

    spec_by_key = {spec["expected_key"]: spec for spec in output_specs}
    for index, case in enumerate(data["cases"]):
        if not isinstance(case, dict):
            raise ValueError(f"{path}: case {index} is not an object")
        time = case.get("time")
        if not isinstance(time, (int, float)) or isinstance(time, bool) or not math.isfinite(time):
            raise ValueError(f"{path}: case {index} time must be a finite number")
        if time < 0 or (stop_time is not None and time > float(data["stop_time"])):
            raise ValueError(f"{path}: case {index} time is outside the simulation range")
        for expected_key in expected_keys:
            spec = spec_by_key[expected_key]
            value = case.get(expected_key)
            if spec["kind"] == "boolean":
                if not isinstance(value, bool):
                    raise ValueError(f"{path}: case {index} {expected_key} must be true or false")
            elif isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ValueError(f"{path}: case {index} {expected_key} must be a finite number")
        for key, value in case.items():
            if key in {"time", *expected_keys}:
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
        _finite_number(value, label=f"parameter {key}", path=path)
    data["parameters"] = parameters

    observe = data.get("observe", [])
    if observe is None:
        observe = []
    if not isinstance(observe, list) or not all(isinstance(name, str) and name for name in observe):
        raise ValueError(f"{path}: observe must be a list of column names")
    data["observe"] = observe
    return data


def load_requirements(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return validate_requirements(data, path)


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
    requirements = dict(requirements)
    if "output_specs" not in requirements and requirements.get("outputs"):
        path = Path("<trace>")
        try:
            requirements = validate_requirements(requirements, path)
        except ValueError:
            requirements["expected_names"] = [
                name.rsplit(".", 1)[-1]
                for name in (requirements.get("outputs") or [output_column])
            ]
            requirements.setdefault("expected_name", requirements["expected_names"][0])
    output_specs = list(requirements.get("output_specs") or [])
    if not output_specs:
        columns = list(requirements.get("outputs") or [output_column])
        default_kind = requirements.get("output_kind", "boolean")
        default_tol = float(requirements.get("output_tolerance", 0.01))
        output_specs = [
            {
                "column": column,
                "expected_key": column.rsplit(".", 1)[-1],
                "kind": default_kind,
                "tolerance": default_tol,
            }
            for column in columns
        ]
    output_columns = [spec["column"] for spec in output_specs]
    resolved_columns = output_columns
    if engineering_mode:
        if controller_outputs is None or controller_inputs is None:
            return {
                "status": "FAIL",
                "diagnostics": "engineering trace check missing controller connector metadata",
                "failures": [],
            }
        header = frozenset(rows[0]) if rows else frozenset()
        resolved, err = resolve_engineering_trace_outputs(
            output_columns,
            driver=driver,
            controller_outputs=controller_outputs,
            controller_inputs=controller_inputs,
            csv_columns=header,
        )
        if err:
            return {"status": "FAIL", "diagnostics": err, "failures": []}
        resolved_columns = resolved
    column_spec: dict[str, dict[str, Any]] = {}
    for spec, trace_col in zip(output_specs, resolved_columns, strict=True):
        column_spec[trace_col] = spec
    if not rows or "time" not in rows[0] or any(name not in rows[0] for name in resolved_columns):
        missing = next(
            (name for name in resolved_columns if not rows or name not in rows[0]),
            output_column,
        )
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
            tuple(row.get(name, "") for name in ["time", *resolved_columns, *[column_for[item] for item in observed]])
            for row in matches
        }
        if len(signatures) != 1:
            failures.append({"time": target, "reason": "ambiguous sample at this time"})
            continue
        sample = matches[0]
        for trace_col, spec in column_spec.items():
            expected_key = spec["expected_key"]
            kind = spec["kind"]
            output_tolerance = float(spec["tolerance"])
            try:
                if kind == "boolean":
                    actual: Any = _as_bool(sample[trace_col])
                    matched = actual == case[expected_key]
                else:
                    actual = _as_number(sample[trace_col])
                    matched = abs(actual - float(case[expected_key])) <= output_tolerance
            except (TypeError, ValueError) as exc:
                failures.append({"time": target, "reason": str(exc)})
                continue
            if not matched:
                failures.append(
                    {
                        "time": target,
                        "output": expected_key,
                        "expected": case[expected_key],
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
                elif abs(_as_number(raw) - float(expected)) > float(requirements.get("input_tolerance", 1e-6)):
                    failures.append({"time": target, "reason": f"{name} was {raw}"})
            except (TypeError, ValueError) as exc:
                failures.append({"time": target, "reason": f"{name}: {exc}"})
    return {
        "status": "PASS" if not failures else "FAIL",
        "cases": len(requirements["cases"]),
        "failures": failures,
    }


def _row_at_time(rows: list[dict[str, str]], target: float, tolerance: float) -> dict[str, str] | None:
    matches = []
    for row in rows:
        try:
            sample_time = float(row["time"])
        except (TypeError, ValueError, KeyError):
            continue
        if abs(sample_time - target) <= tolerance:
            matches.append(row)
    if len(matches) != 1:
        return None
    return matches[0]


def compare_output_traces(
    requirements: dict[str, Any],
    reference_csv: Path,
    actual_csv: Path,
    *,
    tolerance: float = 1e-6,
    engineering_mode: bool = False,
    driver: str = "seq",
    controller_outputs: frozenset[str] | None = None,
    controller_inputs: frozenset[str] | None = None,
) -> dict[str, Any]:
    """Compare OpenModelica reference and station samples at requirement case times.

    Uses the same per-output kind and tolerance as :func:`check_trace`, but compares
    two trace files instead of case expected values.
    """
    with reference_csv.open(encoding="utf-8", newline="") as handle:
        ref_rows = list(csv.DictReader(handle))
    with actual_csv.open(encoding="utf-8", newline="") as handle:
        act_rows = list(csv.DictReader(handle))
    requirements = dict(requirements)
    path = Path("<trace>")
    if "output_specs" not in requirements and requirements.get("outputs"):
        try:
            requirements = validate_requirements(requirements, path)
        except ValueError:
            pass
    output_specs = list(requirements.get("output_specs") or [])
    if not output_specs:
        columns = list(requirements.get("outputs") or [requirements.get("output", "seq.y")])
        default_kind = requirements.get("output_kind", "boolean")
        default_tol = float(requirements.get("output_tolerance", 0.01))
        output_specs = [
            {
                "column": column,
                "expected_key": column.rsplit(".", 1)[-1],
                "kind": default_kind,
                "tolerance": default_tol,
            }
            for column in columns
        ]
    ref_columns = [spec["column"] for spec in output_specs]
    resolved_ref = ref_columns
    resolved_act = ref_columns
    if engineering_mode:
        if controller_outputs is None or controller_inputs is None:
            return {
                "status": "FAIL",
                "diagnostics": "compare traces missing controller connector metadata",
                "failures": [],
            }
        header_ref = frozenset(ref_rows[0]) if ref_rows else frozenset()
        header_act = frozenset(act_rows[0]) if act_rows else frozenset()
        resolved_ref, err = resolve_engineering_trace_outputs(
            ref_columns,
            driver=driver,
            controller_outputs=controller_outputs,
            controller_inputs=controller_inputs,
            csv_columns=header_ref,
        )
        if err:
            return {"status": "FAIL", "diagnostics": err, "failures": []}
        resolved_act, err = resolve_engineering_trace_outputs(
            ref_columns,
            driver=driver,
            controller_outputs=controller_outputs,
            controller_inputs=controller_inputs,
            csv_columns=header_act,
        )
        if err:
            return {"status": "FAIL", "diagnostics": err, "failures": []}
    failures: list[dict[str, Any]] = []
    for case in requirements["cases"]:
        target = float(case["time"])
        ref_row = _row_at_time(ref_rows, target, tolerance)
        act_row = _row_at_time(act_rows, target, tolerance)
        if ref_row is None:
            failures.append({"time": target, "reason": "no reference sample at this time"})
            continue
        if act_row is None:
            failures.append({"time": target, "reason": "no station sample at this time"})
            continue
        for spec, ref_col, act_col in zip(output_specs, resolved_ref, resolved_act, strict=True):
            kind = spec["kind"]
            output_tolerance = float(spec["tolerance"])
            expected_key = spec["expected_key"]
            try:
                if kind == "boolean":
                    ref_val = _as_bool(ref_row[ref_col])
                    act_val = _as_bool(act_row[act_col])
                    matched = ref_val == act_val
                else:
                    ref_val = _as_number(ref_row[ref_col])
                    act_val = _as_number(act_row[act_col])
                    matched = abs(ref_val - act_val) <= output_tolerance
            except (TypeError, ValueError, KeyError) as exc:
                failures.append({"time": target, "output": expected_key, "reason": str(exc)})
                continue
            if not matched:
                failures.append(
                    {
                        "time": target,
                        "output": expected_key,
                        "reference": ref_val,
                        "actual": act_val,
                    }
                )
    return {
        "status": "PASS" if not failures else "FAIL",
        "cases": len(requirements["cases"]),
        "failures": failures,
    }