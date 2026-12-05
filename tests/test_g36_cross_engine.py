"""G36 cross-engine pairwise helpers (offline, no OCE/obc required)."""

from __future__ import annotations

import json
from pathlib import Path

from bog_builder.cdl import import_cdl_json
from validation.harness.cdl_normalize import (
    TRIM_AND_RESPOND_REASON,
    normalize_cdl_document,
    unsupported_engine_reason,
)
from validation.harness.g36_pairwise import values_agree

ROOT = Path(__file__).resolve().parents[1]
G36 = ROOT / "examples" / "cdl_bogs" / "sources" / "g36"


def test_values_agree_documented_tolerance() -> None:
    ok, err = values_agree(1.0, 1.0 + 5e-4, 0.001)
    assert ok
    ok, err = values_agree(1.0, 1.002, 0.001)
    assert not ok
    assert abs(err - 0.002) < 1e-15
    assert values_agree(True, True, 0.001)[0]
    assert not values_agree(True, False, 0.001)[0]
    assert not values_agree(True, 2, 0.001)[0]
    assert not values_agree(1.0, False, 0.001)[0]


def test_normalize_aliases_and_greater_equal() -> None:
    doc = json.loads((G36 / "vav_cooling_only.json").read_text(encoding="utf-8"))
    norm = normalize_cdl_document(doc)
    classes = {b["id"]: b["class"] for b in norm["blocks"]}
    assert "ge" not in classes
    assert classes["ge__lt"].endswith("Reals.Less")
    assert classes["ge__not"].endswith("Logical.Not")
    targets = {c["to"] for c in norm["connections"]}
    sources = {c["from"] for c in norm["connections"]}
    assert "ge.u1" not in targets
    assert "ge__lt.u1" in targets
    assert "ge__not" in sources or "ge__not.y" in sources


def test_normalize_line_promotes_parameters() -> None:
    doc = json.loads((G36 / "duct_static_oat_reset.json").read_text(encoding="utf-8"))
    norm = normalize_cdl_document(doc)
    ids = {b["id"]: b for b in norm["blocks"]}
    assert "ln__x1" in ids
    assert ids["ln__x1"]["parameters"]["k"] == 20.0
    assert ids["ln"].get("parameters", {}).get("x1") is None
    conns = {(c["from"], c["to"]) for c in norm["connections"]}
    assert ("ln__x1", "ln.x1") in conns


def test_normalize_division_and_gain_aliases() -> None:
    boiler = json.loads((G36 / "boiler_staging.json").read_text(encoding="utf-8"))
    vav = json.loads((G36 / "single_zone_vav.json").read_text(encoding="utf-8"))
    assert normalize_cdl_document(boiler)["blocks"][0]["class"].endswith("Reals.Divide")
    classes = {b["id"]: b["class"] for b in normalize_cdl_document(vav)["blocks"]}
    assert classes["gain"].endswith("Reals.MultiplyByParameter")


def test_trim_and_respond_is_unsupported_for_official_engines() -> None:
    doc = json.loads((G36 / "g36_duct_static_trim_respond.json").read_text(encoding="utf-8"))
    assert unsupported_engine_reason(doc) == TRIM_AND_RESPOND_REASON
    mixed = json.loads((G36 / "g36_sat_trim_respond.json").read_text(encoding="utf-8"))
    assert unsupported_engine_reason(mixed) == TRIM_AND_RESPOND_REASON
    plain = json.loads((G36 / "economizer_high_limit.json").read_text(encoding="utf-8"))
    assert unsupported_engine_reason(plain) is None


def test_trim_and_respond_wires_request_into_excess() -> None:
    doc = json.loads((G36 / "g36_duct_static_trim_respond.json").read_text(encoding="utf-8"))
    builder = import_cdl_json(doc)
    links = {
        (link["source_name"], link["source_slot"], link["target_name"], link["target_slot"])
        for link in builder._links
    }
    assert ("TotalRequests", "out", "tr__is_resp", "inA") in links
    assert ("TotalRequests", "out", "tr__excess", "inA") in links
    assert ("tr__ign", "out", "tr__excess", "inB") in links
    assert ("UpdatePulse", "out", "tr__state", "clock") in links


def test_pybog_runs_combinational_g36_fixture() -> None:
    from validation.harness.g36_pairwise import load_fixture, run_pybog_traces

    doc = json.loads((G36 / "economizer_high_limit.json").read_text(encoding="utf-8"))
    fixture = load_fixture(
        {"id": "g36.import.economizer_high_limit", "cdl_document": "unused"},
        doc,
    )
    traces = run_pybog_traces(doc, fixture)
    outs = [t["outputs"]["Economizer_OK"] for t in traces]
    assert outs == [True, False, False, True]


def test_pybog_line_matches_official_interpolation() -> None:
    from validation.harness.g36_pairwise import load_fixture, run_pybog_traces

    doc = json.loads((G36 / "duct_static_oat_reset.json").read_text(encoding="utf-8"))
    fixture = load_fixture(
        {"id": "g36.import.duct_static_oat_reset", "cdl_document": "unused"},
        doc,
    )
    traces = run_pybog_traces(doc, fixture)
    values = [float(t["outputs"]["Duct_Static_SP"]) for t in traces]
    expected = [0.11, 0.15, 0.05, 0.15, 0.05]
    assert len(values) == len(expected)
    for actual, want in zip(values, expected, strict=True):
        assert abs(actual - want) <= 1e-12


def test_normalize_avoids_source_id_collisions() -> None:
    doc = {
        "blocks": [
            {
                "id": "ln",
                "class": "Buildings.Controls.OBC.CDL.Reals.Line",
                "parameters": {"x1": 0.0, "x2": 1.0, "f1": 0.0, "f2": 1.0},
            },
            {
                "id": "ln__x1",
                "class": "Buildings.Controls.OBC.CDL.Reals.Sources.Constant",
                "parameters": {"k": 99.0},
            },
        ],
        "connections": [{"from": "ln__x1", "to": "ln.u"}],
        "inputs": [],
        "outputs": [],
    }
    norm = normalize_cdl_document(doc)
    ids = [b["id"] for b in norm["blocks"]]
    assert len(ids) == len(set(ids))
    by_id = {b["id"]: b for b in norm["blocks"]}
    assert by_id["ln__x1"]["parameters"]["k"] == 99.0
    promoted = [b for b in norm["blocks"] if b["id"] != "ln" and b["id"] != "ln__x1"]
    assert any(b["parameters"]["k"] == 0.0 for b in promoted)

