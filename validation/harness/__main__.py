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
    any_fail = False
    for case in cases_doc["cases"]:
        results = run_case(case, obc_root=obc_root, oce_bin=oce_bin)
        rows.append((case["id"], case["name"], results))
        for impl in results.values():
            if impl.status in {"fail", "error"}:
                any_fail = True
    md = render_markdown(case_rows=rows, pins_path=ROOT / "pins.json")
    write_results(ROOT / "RESULTS.md", md)
    print(md)
    return 1 if any_fail else 0


if __name__ == "__main__":
    sys.exit(main())