"""Render validation RESULTS.md parity tables."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path

from .runners import ImplResult

IMPL_HEADERS = ("pybog", "open_control_engine", "obc_nf_compiler")


def _cell(result: ImplResult | None) -> str:
    if result is None:
        return "—"
    parts = [result.status]
    if result.max_error is not None:
        parts.append(f"max_err={result.max_error:g}")
    if result.matched is not None and result.points is not None:
        parts.append(f"{result.matched}/{result.points}")
    if result.detail and (
        result.status in {"unsupported", "skip", "error", "fail"}
        or (result.status == "pass" and "no peer" in result.detail)
    ):
        parts.append(result.detail.replace("|", "/"))
    return "; ".join(parts)


def _count_status(rows: list[tuple[str, str, dict[str, ImplResult]]], impl: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for _, _, results in rows:
        status = results.get(impl, ImplResult("skip")).status
        counts[status] = counts.get(status, 0) + 1
    return counts


def render_markdown(
    *,
    case_rows: list[tuple[str, str, dict[str, ImplResult]]],
    pins_path: Path,
) -> str:
    stamp = os.environ.get("VALIDATION_RESULTS_STAMP")
    if not stamp:
        stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# CDL cross-engine parity",
        "",
        f"_Generated {stamp}. Pinned dependencies: `{pins_path.name}`._",
        "",
        "| Case | PyBog | Open Control Engine | obc (NF CDL compiler JS) |",
        "| --- | --- | --- | --- |",
    ]
    for case_id, name, results in case_rows:
        lines.append(
            "| "
            + " | ".join(
                [
                    f"`{case_id}` — {name}",
                    _cell(results.get("pybog")),
                    _cell(results.get("open_control_engine")),
                    _cell(results.get("obc_nf_compiler")),
                ]
            )
            + " |"
        )
    lines.append("")
    lines.append("## Parity summary (case counts)")
    lines.append("")
    for impl_key, label in (
        ("pybog", "PyBog"),
        ("open_control_engine", "Open Control Engine"),
        ("obc_nf_compiler", "obc (NF CDL compiler JS)"),
    ):
        counts = _count_status(case_rows, impl_key)
        parts = ", ".join(f"{k}={v}" for k, v in sorted(counts.items()))
        lines.append(f"- **{label}:** {parts}")
    lines.extend(
        [
            "",
            "## Known drift: `lbnl.reals.integrator_reset`",
            "",
            "PyBog, OCE, and obc all disagree with the Dymola reference on the same instant: "
            "**t = 0.2 s** on `intWitRes1.y` (reference ≈ **−1.0**, model ≈ **−2.15**, "
            "max_abs ≈ **1.15** vs tolerance **0.001**). This is **not** a harness comparison bug: "
            "the same instant and magnitudes appear in the obc JS replay (also ~1.15 max error). "
            "The stored Dymola trace keeps integrating through **t = 0.2 s** and only applies the "
            "`SampleTrigger` reset on the **next** output sample (**t = 0.21 s** with `dt = 0.01`), "
            "while obc/PyBog/OCE apply a rising-edge reset when the trigger pulse is true at the "
            "**0.2 s** grid point—loading `y_reset_in` from the ramp one step early. The reference "
            "file is ground truth for parity bookkeeping but reflects Modelica event scheduling, "
            "not the discrete `SampleTrigger` semantics shared by the JS and PyBog simulators. Row "
            "is CI-exempt until trigger timing is aligned with the exporter or the reference is "
            "regenerated.",
            "",
            "## Known drift: `lbnl.reals.derivative`",
            "",
            "PyBog and obc run the official discrete `Reals.Derivative` update "
            "(explicit Euler on the filter state at the case `dt`) and agree with each "
            "other exactly. Both miss the continuous-time Dymola trace during the "
            "startup transient of `der2.y` (time constant `T = 0.1 s`), first at "
            "**t = 0.1 s**. Shrinking `dt` shrinks the error, which is the expected "
            "signature of time discretization rather than a mapping bug. OCE uses an "
            "implicit Euler filter and lands further from the reference. Row is "
            "CI-exempt for PyBog and obc.",
            "",
            "## Known obc gap: vector connections in official validation models",
            "",
            "In `lbnl.integers.equal`, `lbnl.integers.greater_equal`, `lbnl.integers.less`, and "
            "`lbnl.integers.multiply`, the official models feed `RealToInteger` from a "
            "`TimeTable` vector element (`timTabLin.y[1]`). The pinned obc translation emits the "
            "`TimeTable` and `RealToInteger` blocks but not that connection, so `reaToInt.y` "
            "stays 0 for the whole run while `timTabLin.y` switches as expected. In "
            "`lbnl.reals.multi_min` the whole-vector connection `con.y` to `minVal.u` is missing, "
            "so `MultiMin` sees an empty input and returns no finite value. PyBog replays the same "
            "models against the Dymola traces and passes. These obc rows are CI-exempt; obc "
            "errors still block.",
            "",
            "## Known obc gap: trigger that starts true",
            "",
            "In `lbnl.discrete.triggered_sampler` the trigger pulse is true at t = 0. A Modelica "
            "`when trigger` clause does not fire at initialization, so `triSam1` keeps "
            "`y_start = 1` until the first rising edge at t = 0.2. The pinned obc rising-edge "
            "helper starts from `false` and samples `u = 0` at t = 0, so `triSam1.y` is 0 "
            "instead of 1 for the first 21 instants. PyBog passes. The obc row is CI-exempt.",
            "",
            "## Edge, FallingEdge, and Change rows",
            "",
            "The Dymola traces store the edge outputs as zero at every sample because they are "
            "true only at event instants. These rows compare the `TriggeredSampler` that the "
            "official model drives from the edge, which records when each edge fired. They use "
            "`dt = 1/64` so pulse edges at multiples of 0.5 s land exactly on a step; with "
            "`dt = 0.05` accumulated float time puts some edges one step late in both PyBog and obc.",
            "",
            "## Status legend",
            "",
            "- **pass** — checked instants are within tolerance. LBNL replay scales "
            "by the reference value (`abs(model-ref) <= tol * max(1.0, abs(ref))`); "
            "pairwise `cdl_import` cases (no Dymola reference) use "
            "`abs(a-b) <= tol * max(1.0, abs(a), abs(b))` with booleans exact; "
            "step fixtures use the fixture's absolute tolerance. When only one "
            "engine can run a case, pass means that engine produced traces "
            "(see the cell detail).",
            "- **fail** — at least one instant out of tolerance",
            "- **unsupported** — engine cannot run this case yet (see detail)",
            "- **skip** — dependency not available in this run, or the case kind "
            "does not compare that engine (for example step-trace obc)",
            "- **error** — harness or toolchain failure",
            "",
        ]
    )
    return "\n".join(lines)


def write_results(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")