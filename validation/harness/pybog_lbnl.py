"""PyBog LBNL reference replay (mirrors validation/obc/compare.mjs)."""

from __future__ import annotations

import json
import math
from pathlib import Path

from bog_builder.cdl import import_cdl_json
from bog_builder.cdl.timed_simulator import TimedSimulationGraph, timed_graph_from_builder

from .reference import parse_reference, ref_key, summarize_signal_match, value_at


def signal_value(res: dict[str, dict[str, float | bool]], signal: str) -> float:
    compact = signal.replace(" ", "")
    dot = compact.rfind(".")
    if dot < 0:
        return float("nan")
    block = res.get(compact[:dot])
    port = compact[dot + 1 :]
    if not block or port not in block:
        return float("nan")
    return float(block[port])


def run_pybog_lbnl(
    *,
    cdl_path: Path,
    reference: Path,
    signals: list[str],
    dt: float,
    tol: float,
) -> tuple[str, float | None, int, int, str]:
    if not math.isfinite(dt) or dt <= 0:
        return "error", None, 0, 0, f"invalid dt={dt!r}"
    document = json.loads(cdl_path.read_text(encoding="utf-8"))
    builder = import_cdl_json(document)
    graph: TimedSimulationGraph = timed_graph_from_builder(builder)

    ref = parse_reference(reference)
    t0, t1 = ref["time"][0], ref["time"][-1]
    graph.reset(t0)
    n = max(len(ref[ref_key(s)]) for s in signals)
    grid = [t0 + ((t1 - t0) * i) / (n - 1) for i in range(n)]

    matched = 0
    points = 0
    worst = 0.0
    first_fail = ""
    prev: dict[str, float] | None = None
    g = 0
    t = t0
    while t <= t1 + 1e-9 and g < len(grid):
        res = graph.evaluate()
        now = {s: signal_value(res, s) for s in signals}
        while g < len(grid) and grid[g] <= t + 1e-9:
            for s in signals:
                r = value_at(ref[ref_key(s)], grid[g], t0, t1)
                model = now[s]
                ok = abs(model - r) <= tol * max(1.0, abs(r)) or (
                    prev is not None and abs(prev[s] - r) <= tol * max(1.0, abs(r))
                )
                points += 1
                if ok:
                    matched += 1
                else:
                    worst = max(worst, abs(model - r))
                    if not first_fail:
                        first_fail = f"{s} @ t={grid[g]:g} ref={r:g} model={model:g}"
            g += 1
        prev = now
        graph.advance(dt)
        t = graph.time

    expected = len(grid) * len(signals)
    if points != expected:
        return (
            "fail",
            worst,
            matched,
            points,
            f"compared {points} of {expected} grid points",
        )
    ratio = summarize_signal_match(matched, points)
    if ratio >= 1.0:
        return "pass", worst, matched, points, ""
    return "fail", worst, matched, points, first_fail or f"match ratio {ratio:.4f}"