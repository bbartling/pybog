"""Run all validation cases and write validation/RESULTS.md."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from .report import render_markdown, write_results, write_results_sources
from .runners import env_paths, run_case

ROOT = Path(__file__).resolve().parent.parent

# Documented obc vs LBNL drift (see validation/RESULTS.md); do not gate CI on this row alone.
_KNOWN_INTEGRATOR_RESET_ID = "lbnl.reals.integrator_reset"
# Explicit-Euler startup transient vs continuous Dymola (PyBog and obc agree exactly).
_KNOWN_DERIVATIVE_ID = "lbnl.reals.derivative"
# obc translation drops vector-element / whole-vector connections in these
# official validation models (input stays unset); PyBog matches Dymola.
_OBC_VECTOR_CONNECTION_IDS = frozenset(
    {
        "lbnl.integers.equal",
        "lbnl.integers.greater_equal",
        "lbnl.integers.less",
        "lbnl.integers.multiply",
        "lbnl.reals.multi_min",
    }
)
# obc's Trigger helper starts with prevTrigger=false, so a trigger that is true at
# t0 fires at initialization (Modelica `when` does not); triSam1 loses y_start.
_OBC_INIT_TRIGGER_IDS = frozenset({"lbnl.discrete.triggered_sampler"})
_OBC_KNOWN_FAIL_IDS = frozenset(
    {_KNOWN_INTEGRATOR_RESET_ID, _KNOWN_DERIVATIVE_ID}
    | _OBC_VECTOR_CONNECTION_IDS
    | _OBC_INIT_TRIGGER_IDS
)
_PYBOG_KNOWN_FAIL_IDS = frozenset({_KNOWN_INTEGRATOR_RESET_ID, _KNOWN_DERIVATIVE_ID})


def main() -> int:
    cases_doc = json.loads((ROOT / "cases.json").read_text(encoding="utf-8"))
    obc_root, oce_bin = env_paths()
    rows: list[tuple[str, str, dict]] = []
    blocking = False
    for case in cases_doc["cases"]:
        results = run_case(case, obc_root=obc_root, oce_bin=oce_bin)
        rows.append((case["id"], case["name"], results))
        kind = case["kind"]
        pybog = results.get("pybog")
        # Known-drift rows exempt only a numerical "fail"; an "error" (replay did
        # not run or produced invalid output) still blocks.
        if pybog and (
            pybog.status == "error"
            or (pybog.status == "fail" and case["id"] not in _PYBOG_KNOWN_FAIL_IDS)
        ):
            blocking = True
        if kind == "cdl_import":
            if pybog and pybog.status not in {"pass", "unverified"}:
                blocking = True
            for key in ("open_control_engine", "obc_nf_compiler"):
                impl = results.get(key)
                if impl and impl.status in {"fail", "error"}:
                    blocking = True
        if kind == "step_trace":
            oce = results.get("open_control_engine")
            if oce and oce.status in {"fail", "error"}:
                blocking = True
        if kind == "lbnl_reference":
            obc = results.get("obc_nf_compiler")
            if obc and (
                obc.status == "error"
                or (obc.status == "fail" and case["id"] not in _OBC_KNOWN_FAIL_IDS)
            ):
                blocking = True
    md = render_markdown(case_rows=rows, pins_path=ROOT / "pins.json")
    write_results(ROOT / "RESULTS.md", md)
    write_results_sources(ROOT / "results_sources.json", cases_doc["cases"], ROOT)
    print(md)
    return 1 if blocking else 0


if __name__ == "__main__":
    sys.exit(main())