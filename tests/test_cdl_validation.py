"""Pytest entry points for the CDL cross-engine validation harness."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from validation.harness.runners import env_paths, run_case

ROOT = Path(__file__).resolve().parents[1]
CASES = json.loads((ROOT / "validation" / "cases.json").read_text(encoding="utf-8"))["cases"]


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["id"])
def test_validation_case(case: dict) -> None:
    obc_root, oce_bin = env_paths()
    results = run_case(case, obc_root=obc_root, oce_bin=oce_bin)
    assert "pybog" in results
    # PyBog step traces must pass offline.
    if case["kind"] == "step_trace":
        assert results["pybog"].status == "pass", results["pybog"]


def test_results_markdown_generation() -> None:
    proc = subprocess.run(
        [sys.executable, "-m", "validation.harness"],
        cwd=ROOT,
        env={**os.environ, "PYTHONPATH": f"{ROOT / 'src'}:{ROOT}"},
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode in {0, 1}
    assert (ROOT / "validation" / "RESULTS.md").is_file()