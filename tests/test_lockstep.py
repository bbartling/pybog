"""Lockstep cassette tests: oracle, pybog, and optional OBC."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from validation.harness.lockstep import main as lockstep_main
from validation.harness.lockstep import run_lockstep

ROOT = Path(__file__).resolve().parents[1]
CASSETTE = ROOT / "validation" / "cxf_parity" / "deadband.lockstep.json"


def test_lockstep_oracle_and_pybog_agree() -> None:
    cassette = json.loads(CASSETTE.read_text(encoding="utf-8"))
    ok, messages, rows = run_lockstep(cassette, skip_obc=True)
    assert ok, messages
    assert rows


def test_lockstep_with_obc_when_available() -> None:
    obc = os.environ.get("OBC_ROOT")
    if not obc:
        pytest.skip("OBC_ROOT not set")
    script = Path(obc) / "test" / "lockstep.mjs"
    if not script.is_file():
        pytest.skip("OBC checkout has no test/lockstep.mjs yet")
    cassette = json.loads(CASSETTE.read_text(encoding="utf-8"))
    ok, messages, _ = run_lockstep(cassette, obc_root=Path(obc))
    assert ok, messages


def test_lockstep_sentinel_meta_detects_one_step_slip() -> None:
    """Shifting the expected crossing must make the harness fail."""
    rc = lockstep_main(
        ["--cassette", str(CASSETTE), "--skip-obc", "--shift-expected"]
    )
    assert rc == 1


def test_must_reject_mutations_compare() -> None:
    from validation.harness.compare_cxf_graph import compare_cxf_graphs

    base = {
        "blocks": [
            {
                "path": "hys",
                "class": "Buildings.Controls.OBC.CDL.Reals.Hysteresis",
                "parameters": {"pre_y_start": True, "uLow": 1, "uHigh": 2},
            }
        ],
        "connections": [{"from": "src.y", "to": "hys.u"}],
    }
    bad_type = json.loads(json.dumps(base))
    bad_type["blocks"][0]["parameters"]["pre_y_start"] = 1
    assert not compare_cxf_graphs(base, bad_type).match

    bad_conn = json.loads(json.dumps(base))
    bad_conn["connections"] = [{"from": "src.y"}]
    assert not compare_cxf_graphs(base, bad_conn).match

    permuted = json.loads(json.dumps(base))
    permuted["blocks"] = list(reversed(permuted["blocks"]))
    permuted["connections"] = list(reversed(permuted["connections"]))
    assert compare_cxf_graphs(base, permuted).match
