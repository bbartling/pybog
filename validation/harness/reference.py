"""Parse LBNL Modelica Buildings Dymola reference result files."""

from __future__ import annotations

import re
from pathlib import Path

_VAR_LINE = re.compile(r"^([A-Za-z0-9_.[\], ]+)=\[(.*)\]\s*$")


def ref_key(signal: str) -> str:
    return signal.replace(" ", "")


def parse_reference(path: Path) -> dict[str, list[float]]:
    variables: dict[str, list[float]] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        match = _VAR_LINE.match(line)
        if not match:
            continue
        name = ref_key(match.group(1))
        values = [float(part) for part in match.group(2).split(",") if part.strip()]
        variables[name] = values
    if "time" not in variables:
        raise ValueError(f"reference file {path} has no time series")
    return variables


def value_at(series: list[float], t: float, t0: float, t1: float) -> float:
    if len(series) == 2 and series[0] == series[1]:
        return series[0]
    index = round(((t - t0) / (t1 - t0)) * (len(series) - 1))
    index = max(0, min(len(series) - 1, index))
    return series[index]


def summarize_signal_match(matched: int, points: int) -> float:
    return matched / points if points else 0.0