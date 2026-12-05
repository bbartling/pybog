"""CDL psychrometric import, stock emit, and official-formula replay."""

from __future__ import annotations

import json
from pathlib import Path

from bog_builder.cdl import import_cdl_json
from bog_builder.cdl.psychrometrics import (
    dew_point_tdrybul_phi,
    specific_enthalpy_tdrybul_phi,
    wet_bulb_tdrybul_phi,
)
from bog_builder.cdl.timed_simulator import timed_graph_from_builder
from validation.harness.reference import parse_reference, value_at

REPO = Path(__file__).resolve().parents[2]
DOCS = REPO / "validation" / "cdl_documents"
REFS = REPO / "validation" / "references"
SOURCES = REPO / "examples" / "cdl_bogs" / "sources" / "elementary"


def test_wetbulb_formula_matches_lbnl_endpoints() -> None:
    ref = parse_reference(REFS / "CDL_Psychrometrics_Validation_WetBulb_TDryBulPhi.txt")
    t0, t1 = ref["time"][0], ref["time"][-1]
    series = ref["wetBulPhi.TWetBul"]
    phi0 = value_at(ref["wetBulPhi.phi"], t0, t0, t1)
    phi1 = value_at(ref["wetBulPhi.phi"], t1, t0, t1)
    t_dry = 273.15 + 29.4
    assert abs(wet_bulb_tdrybul_phi(t_dry, phi0) - series[0]) <= 0.001 * max(1.0, abs(series[0]))
    assert abs(wet_bulb_tdrybul_phi(t_dry, phi1) - series[-1]) <= 0.001 * max(1.0, abs(series[-1]))


def test_dewpoint_and_enthalpy_formulae_match_lbnl_start() -> None:
    dew = parse_reference(REFS / "CDL_Psychrometrics_Validation_DewPoint_TDryBulPhi.txt")
    t0, t1 = dew["time"][0], dew["time"][-1]
    t_dry = 273.15 + 29.4
    phi0 = value_at(dew["dewBulPhi.phi"], t0, t0, t1)
    expected = value_at(dew["dewBulPhi.TDewPoi"], t0, t0, t1)
    assert abs(dew_point_tdrybul_phi(t_dry, phi0) - expected) <= 0.001 * max(1.0, abs(expected))

    enth = parse_reference(REFS / "CDL_Psychrometrics_Validation_SpecificEnthalpy_TDryBulPhi.txt")
    t0, t1 = enth["time"][0], enth["time"][-1]
    phi0 = value_at(enth["phi.y"], t0, t0, t1)
    expected_h = value_at(enth["hBulPhi.h"], t0, t0, t1)
    assert abs(specific_enthalpy_tdrybul_phi(t_dry, phi0) - expected_h) <= 0.001 * max(1.0, abs(expected_h))


def test_wetbulb_import_emits_psychrometric_and_simulates() -> None:
    document = json.loads((DOCS / "psychrometrics_validation_wetbulb.json").read_text(encoding="utf-8"))
    builder = import_cdl_json(document)
    assert builder._components["wetBulPhi"]["type"] == "kitControl:Psychrometric"
    assert builder._sim_types["wetBulPhi"] == "cdlSim:WetBulb_TDryBulPhi"
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    out = graph.evaluate()
    assert "TWetBul" in out["wetBulPhi"]
    assert out["wetBulPhi"]["TWetBul"] == out["wetBulPhi"]["out"]


def test_elementary_wetbulb_source_saves_without_cdlsim(tmp_path: Path) -> None:
    document = {
        "name": "psychrometrics_wetbulb",
        "inputs": [
            {"name": "TDryBul", "type": "real", "default": 302.55},
            {"name": "phi", "type": "real", "default": 0.5},
        ],
        "outputs": [{"name": "TWetBul", "type": "real"}],
        "blocks": [
            {"id": "wetBulPhi", "class": "Buildings.Controls.OBC.CDL.Psychrometrics.WetBulb_TDryBulPhi"}
        ],
        "connections": [
            {"from": "TDryBul", "to": "wetBulPhi.TDryBul"},
            {"from": "phi", "to": "wetBulPhi.phi"},
            {"from": "wetBulPhi.TWetBul", "to": "TWetBul"},
        ],
    }
    builder = import_cdl_json(document)
    out = tmp_path / "psychrometrics_wetbulb.bog"
    builder.save(str(out))
    # unzip xml and assert no cdlSim
    import zipfile

    with zipfile.ZipFile(out) as zf:
        xml = zf.read("file.xml").decode("utf-8")
    assert "cdlSim" not in xml
    assert "kitControl:Psychrometric" in xml
