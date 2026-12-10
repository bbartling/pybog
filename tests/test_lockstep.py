"""Lockstep cassette tests: oracle, pybog, and optional OBC.

``test_lockstep_oracle_and_pybog_agree`` drives hand-built CDL-JSON documents
(``_hyst_doc`` / ``_add_doc``) and optional OBC elementary JS. It does **not**
translate the cassette's CXF. CXF end-to-end coverage lives in
``test_lockstep_cxf_add_sequence``.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import pytest

from bog_builder.cdl import cxf_to_cdl_document, import_cdl_json
from bog_builder.cdl.timed_simulator import timed_graph_from_builder
from validation.harness.lockstep import main as lockstep_main
from validation.harness.lockstep import oracle_add, run_lockstep

ROOT = Path(__file__).resolve().parents[1]
CASSETTE = ROOT / "validation" / "cxf_parity" / "deadband.lockstep.json"
CXF_ADD = ROOT / "validation" / "cxf_parity" / "lockstep_add.cxf.jsonld"


def test_lockstep_oracle_and_pybog_agree() -> None:
    """Elementary hand-built CDL path (not CXF translation)."""
    cassette = json.loads(CASSETTE.read_text(encoding="utf-8"))
    ok, messages, rows = run_lockstep(cassette, skip_obc=True)
    assert ok, messages
    assert rows
    assert any("OBC peer skipped" in m for m in messages)


def test_lockstep_empty_obc_peer_trace_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    """An empty peer must not be reported as OBC agreement."""
    cassette = json.loads(CASSETTE.read_text(encoding="utf-8"))

    def _empty(_cassette, _obc_root):
        return {}

    monkeypatch.setattr("validation.harness.lockstep._obc_trace", _empty)
    ok, messages, rows = run_lockstep(cassette, obc_root=Path("."))
    assert not ok
    assert any("empty" in m.lower() for m in messages)
    assert rows
    assert all(r.obc == "missing" for r in rows)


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


def test_lockstep_cxf_add_sequence(tmp_path: Path) -> None:
    """Same CXF bytes → CDL document → offline Add → oracle (1,2)->3, (1,4)->5."""
    assert CXF_ADD.is_file(), "commit lockstep_add.cxf.jsonld with the fixture"
    # Normalize newlines so Windows CRLF checkouts match the LF pin.
    text = CXF_ADD.read_text(encoding="utf-8").replace("\r\n", "\n")
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    meta = json.loads(
        (ROOT / "validation" / "cxf_parity" / "lockstep_add.fixture.json").read_text(
            encoding="utf-8"
        )
    )
    assert digest == meta["sha256"], f"fixture drift: {digest}"
    cxf = json.loads(text)
    doc = cxf_to_cdl_document(cxf)
    assert {b["id"] for b in doc["blocks"]} == {"add"}
    assert {o["name"] for o in doc["outputs"]} == {"y"}
    builder = import_cdl_json(doc, policy="commissioning")
    bog = tmp_path / "lockstep_add_cxf.bog"
    builder.save(str(bog))
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    for u1, u2, want in ((1.0, 2.0, 3.0), (1.0, 4.0, 5.0), (-1.0, 4.0, 3.0)):
        out = graph.evaluate({"u1": u1, "u2": u2})
        assert float(out["add"]["out"]) == pytest.approx(want)
        assert float(out["y"]["out"]) == pytest.approx(want)
        assert oracle_add(u1, u2) == want
        graph.advance(1.0)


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
