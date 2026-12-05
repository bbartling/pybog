"""Run all validation cases and write validation/RESULTS.md."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from .report import render_markdown, write_results
from .runners import env_paths, run_case

ROOT = Path(__file__).resolve().parent.parent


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
        if pybog and pybog.status in {"fail", "error"}:
            blocking = True
        if kind == "cdl_import" and pybog and pybog.status != "pass":
            blocking = True
        if kind == "step_trace":
            oce = results.get("open_control_engine")
            if oce and oce.status in {"fail", "error"}:
                blocking = True
    md = render_markdown(case_rows=rows, pins_path=ROOT / "pins.json")
    write_results(ROOT / "RESULTS.md", md)
    print(md)
    return 1 if blocking else 0


if __name__ == "__main__":
    sys.exit(main())