"""Behavioral metrics for benchmark S4."""

from __future__ import annotations

import csv
import math
from pathlib import Path
from typing import Any


def read_csv_columns(path: Path, columns: list[str]) -> dict[str, list[float]]:
    with path.open(encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None:
            raise ValueError(f"empty csv {path}")
        fields = list(reader.fieldnames)
        time_key = fields[0]
        out: dict[str, list[float]] = {c: [] for c in columns}
        out["time"] = []
        col_keys = {c: _resolve_column(fields, c) for c in columns}
        for row in reader:
            out["time"].append(float(row[time_key]))
            for col in columns:
                out[col].append(float(row[col_keys[col]]))
    return out


def _resolve_column(fields: list[str], logical: str) -> str:
    prefs = [f"dut.{logical}", logical, f"seq.{logical}"]
    for pref in prefs:
        for field in fields:
            if field == pref or field.endswith(f".{logical}"):
                return field
    for field in fields:
        if logical in field:
            return field
    raise KeyError(f"{logical} not in {fields}")


def nrmse(ref: list[float], test: list[float], span: float) -> float:
    if len(ref) != len(test) or not ref:
        return float("inf")
    if span <= 0:
        span = max(max(ref) - min(ref), 1e-9)
    err = sum((a - b) ** 2 for a, b in zip(ref, test, strict=True))
    return math.sqrt(err / len(ref)) / span


def discrete_agreement(ref: list[float], test: list[float]) -> float:
    if len(ref) != len(test) or not ref:
        return 0.0
    hits = sum(1 for a, b in zip(ref, test, strict=True) if int(round(a)) == int(round(b)))
    return hits / len(ref)


def max_edge_timing_error(time: list[float], ref: list[float], test: list[float]) -> float:
    ref_edges = _edge_times(time, ref)
    test_edges = _edge_times(time, test)
    if not ref_edges:
        return 0.0
    worst = 0.0
    for rt in ref_edges:
        if not test_edges:
            return float("inf")
        nearest = min(abs(rt - t) for t in test_edges)
        worst = max(worst, nearest)
    return worst


def _edge_times(time: list[float], values: list[float]) -> list[float]:
    edges: list[float] = []
    prev = int(round(values[0]))
    pairs = list(zip(time, values, strict=True))[1:]
    for t, v in pairs:
        cur = int(round(v))
        if cur != prev:
            edges.append(t)
            prev = cur
    return edges


def evaluate_task(
    task: str,
    ref_csv: Path,
    test_csv: Path,
    tolerances: dict[str, Any],
) -> dict[str, Any]:
    outputs = tolerances["outputs"]
    ref_data = read_csv_columns(ref_csv, outputs)
    test_data = read_csv_columns(test_csv, outputs)
    n = min(len(ref_data["time"]), len(test_data["time"]))
    if n == 0:
        return {"passed": False, "metrics": {"error": "empty trajectory"}}
    ref_data["time"] = ref_data["time"][:n]
    test_data["time"] = test_data["time"][:n]
    for col in outputs:
        ref_data[col] = ref_data[col][:n]
        test_data[col] = test_data[col][:n]
    metrics: dict[str, Any] = {}
    passed = True
    time = ref_data["time"]
    for signal, spec in tolerances.get("signals", {}).items():
        r = ref_data[signal]
        t = test_data[signal]
        if spec["type"] == "real":
            span = float(spec.get("span", 1.0))
            err = nrmse(r, t, span)
            mx = max(abs(a - b) for a, b in zip(r, t, strict=True))
            metrics[signal] = {"nrmse": err, "max_abs": mx}
            if err > spec.get("nrmse_max", 1.0) or mx > spec.get("max_abs", 1e9):
                passed = False
        else:
            agr = discrete_agreement(r, t)
            edge = max_edge_timing_error(time, r, t)
            metrics[signal] = {"agreement": agr, "edge_timing_s": edge}
            if agr < spec.get("agreement_min", 0.0) or edge > spec.get("edge_timing_max", 1e9):
                passed = False
    return {"passed": passed, "metrics": metrics}


TASK_TOLERANCES: dict[str, dict[str, Any]] = {
    "T1": {
        "outputs": ["yEna"],
        "signals": {
            "yEna": {"type": "discrete", "agreement_min": 0.995, "edge_timing_max": 20},
        },
    },
    "T2": {
        "outputs": ["yPum"],
        "signals": {
            "yPum": {"type": "discrete", "agreement_min": 0.99, "edge_timing_max": 30},
        },
    },
    "T3": {
        "outputs": ["ySet"],
        "signals": {
            "ySet": {"type": "real", "span": 350, "nrmse_max": 0.02, "max_abs": 5},
        },
    },
    "T4": {
        "outputs": ["TSupSet"],
        "signals": {
            "TSupSet": {"type": "real", "span": 5.2, "nrmse_max": 0.01, "max_abs": 0.15},
        },
    },
    "T5": {
        "outputs": ["ySta"],
        "signals": {
            "ySta": {"type": "discrete", "agreement_min": 0.98, "edge_timing_max": 60},
        },
    },
    "T6": {
        "outputs": ["yPum1", "yPum2"],
        "signals": {
            "yPum1": {"type": "discrete", "agreement_min": 0.99, "edge_timing_max": 5},
            "yPum2": {"type": "discrete", "agreement_min": 0.99, "edge_timing_max": 5},
        },
    },
}