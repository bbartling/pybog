"""Issue #80 PoC: Python emitter vs the independent lockstep oracle."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from bog_builder.cdl.python_blocks import (
    UnmappedCdlBlockError,
    UnsupportedParameterError,
    make_block,
)
from bog_builder.cdl.python_emitter import emit_sequence_source, sequence_from_document
from validation.harness.lockstep import oracle_add, oracle_hysteresis_step

ROOT = Path(__file__).resolve().parents[1]
CASSETTE = ROOT / "validation" / "cxf_parity" / "deadband.lockstep.json"
R = "Buildings.Controls.OBC.CDL.Reals"


def test_unmapped_block_names_the_cdl_class() -> None:
    with pytest.raises(UnmappedCdlBlockError, match="Reals.PID"):
        make_block(f"{R}.PID", {"k": 1})


def test_add_matches_oracle_unit_gains() -> None:
    block = make_block(f"{R}.Add", {"k1": 1.0, "k2": 1.0})
    assert block.step(1.0, {"u1": 2.0, "u2": 5.0})["y"] == oracle_add(2.0, 5.0)


def test_add_refuses_non_unit_gains() -> None:
    with pytest.raises(UnsupportedParameterError, match="k1"):
        make_block(f"{R}.Add", {"k1": 2.0, "k2": 3.0})


def test_hysteresis_matches_deadband_cassette_oracle() -> None:
    cassette = json.loads(CASSETTE.read_text(encoding="utf-8"))
    u_low = float(cassette["uLow"])
    u_high = float(cassette["uHigh"])
    for name, inst in cassette["instances"].items():
        block = make_block(
            f"{R}.Hysteresis",
            {"uLow": u_low, "uHigh": u_high, "pre_y_start": bool(inst["pre_y_start"])},
        )
        pre = bool(inst["pre_y_start"])
        for step in cassette["steps"]:
            u = float(step["inputs"]["u"])
            out = block.step(1.0, {"u": u})
            y_oracle, pre_oracle = oracle_hysteresis_step(pre, u, u_low, u_high)
            assert out["pre_y"] is pre_oracle, f"{name} t={step['t']}"
            assert out["y"] is y_oracle, f"{name} t={step['t']}"
            assert out["y"] is step["expected"][f"{name}.y"]
            pre = y_oracle


def test_sequence_exposes_public_output_y() -> None:
    doc = {
        "name": "add_seq",
        "inputs": [{"name": "u1", "type": "real"}, {"name": "u2", "type": "real"}],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [{"id": "add", "class": f"{R}.Add", "parameters": {"k1": 1, "k2": 1}}],
        "connections": [
            {"from": "u1", "to": "add.u1"},
            {"from": "u2", "to": "add.u2"},
            {"from": "add", "to": "y"},
        ],
    }
    seq = sequence_from_document(doc)
    seq.reset(0.0)
    ports = seq.step(1.0, {"u1": 1.5, "u2": 2.5})
    assert ports["add.y"] == 4.0
    assert ports["y"] == 4.0


def test_emit_sequence_source_is_importable() -> None:
    doc = {
        "name": "hys_seq",
        "outputs": [{"name": "y", "type": "boolean"}],
        "blocks": [
            {
                "id": "h",
                "class": f"{R}.Hysteresis",
                "parameters": {"uLow": 1.0, "uHigh": 2.0, "pre_y_start": False},
            }
        ],
        "connections": [{"from": "u", "to": "h.u"}, {"from": "h", "to": "y"}],
    }
    source = emit_sequence_source(doc)
    assert "RealsHysteresis" in source
    ns: dict = {}
    exec(source, ns)  # noqa: S102 — PoC checks generated source runs
    seq = ns["build_hysseq"]()
    seq.reset(0.0)
    out = seq.step(1.0, {"u": 2.5})
    assert out["h.y"] is True
    assert out["y"] is True
