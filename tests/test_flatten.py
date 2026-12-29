"""Flattening official CDL (modelica-json output) into PyBog CDL-JSON."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from bog_builder.cdl import import_cdl_json
from bog_builder.cdl.flatten import Flat, Flattener, Unresolved, flatten_class, main, to_document

REPO = Path(__file__).resolve().parents[1]
FIXTURE = REPO / "tests" / "fixtures" / "modelica_json"
OFFICIAL = REPO / "examples" / "cdl_bogs" / "sources" / "official"
G36 = "Buildings.Controls.OBC.ASHRAE.G36."


@pytest.fixture(scope="module")
def flattener() -> Flattener:
    return Flattener(FIXTURE)


def _shape(doc: dict) -> tuple:
    return (
        sorted((b["id"], b["class"], json.dumps(b["parameters"], sort_keys=True)) for b in doc["blocks"]),
        sorted((c["from"], c["to"]) for c in doc["connections"]),
        doc["inputs"],
        doc["outputs"],
    )


@pytest.mark.parametrize(
    "short",
    [
        "Generic.TimeSuppression",
        "Generic.TrimAndRespond",
        "AHUs.MultiZone.VAV.SetPoints.OutdoorAirFlow.ASHRAE62_1.AHU",
    ],
)
def test_fixture_flatten_matches_committed_source(flattener: Flattener, short: str) -> None:
    name = short.replace(".", "_")
    doc, info = flatten_class(flattener, G36 + short, name=name)
    committed = json.loads((OFFICIAL / f"{name}.json").read_text(encoding="utf-8"))
    assert _shape(doc) == _shape(committed)
    assert committed["provenance"]["parameters"] == info["parameter_source"]
    assert not info["net_problems"]


def test_time_suppression_uses_validation_parameters(flattener: Flattener) -> None:
    doc, info = flatten_class(flattener, G36 + "Generic.TimeSuppression")
    assert ".Validation." in info["parameter_source"]
    assert doc["cdl_class"] == G36 + "Generic.TimeSuppression"
    assert {i["name"] for i in doc["inputs"]} == {"TSet", "TZon"}
    assert all(b["class"].startswith("Buildings.Controls.OBC.CDL.") for b in doc["blocks"])


def test_trim_and_respond_expands_arrays_and_drops_nothing_driven(flattener: Flattener) -> None:
    doc, info = flatten_class(flattener, G36 + "Generic.TrimAndRespond")
    ids = {b["id"] for b in doc["blocks"]}
    targets = {c["to"].split(".")[0] for c in doc["connections"]}
    assert targets <= ids | {o["name"] for o in doc["outputs"]}
    sources = {c["from"].split(".")[0] for c in doc["connections"]}
    assert sources <= ids | {i["name"] for i in doc["inputs"]}


def test_flattened_document_imports(flattener: Flattener, tmp_path: Path) -> None:
    doc, _ = flatten_class(flattener, G36 + "AHUs.MultiZone.VAV.SetPoints.OutdoorAirFlow.ASHRAE62_1.AHU")
    builder = import_cdl_json(doc, policy="commissioning")
    builder.save(str(tmp_path / "ahu.bog"))
    assert "Flattened" not in builder.get_text_note()  # provenance is added by the sweep tool


@pytest.mark.parametrize(
    ("rng", "expected"),
    [
        ("10:-2:2", [10, 8, 6, 4, 2]),
        ("1:3:7", [1, 4, 7]),
        ("5:2:8", [5, 7]),
        ("1:2:3", [1, 3]),
    ],
)
def test_step_for_loop_range(flattener: Flattener, rng: str, expected: list[int]) -> None:
    expr = {
        "for_loop": {
            "expression": "i",
            "for_loop": [{"name": "i", "range": rng}],
        }
    }
    assert list(flattener.evaluate(expr, {})) == expected


def test_zero_step_for_loop_rejected(flattener: Flattener) -> None:
    from bog_builder.cdl.flatten import Unresolved

    expr = {
        "for_loop": {
            "expression": "i",
            "for_loop": [{"name": "i", "range": "1:0:3"}],
        }
    }
    with pytest.raises((Unresolved, ValueError)):
        flattener.evaluate(expr, {})


def test_multi_iterator_array_constructor(flattener: Flattener) -> None:
    # {i + 10*j for i in 1:2, j in 1:3}: the last iterator is the outer dimension.
    expr = {
        "for_loop": {
            "expression": "i + 10*j",
            "for_loop": [{"name": "i", "range": "1:2"}, {"name": "j", "range": "1:3"}],
        }
    }
    value = flattener.evaluate(expr, {})
    assert [list(row) for row in value] == [[11, 12], [21, 22], [31, 32]]
    assert value[3][2] == 32  # 1-based


def test_evaluate_refuses_dunder_names(flattener: Flattener) -> None:
    with pytest.raises(Unresolved):
        flattener.evaluate("().__class__", {})


def test_unknown_class_is_unresolved(flattener: Flattener) -> None:
    with pytest.raises(Unresolved):
        flattener.flatten(G36 + "No.Such.Block")


def test_cli_writes_document(tmp_path: Path) -> None:
    out = tmp_path / "ts.json"
    assert main([str(FIXTURE), G36 + "Generic.TimeSuppression", "-o", str(out)]) == 0
    assert json.loads(out.read_text(encoding="utf-8"))["blocks"]


def test_empty_directory_is_an_error(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        Flattener(tmp_path)


def _flat_with_array_instance(wire_u1: bool) -> Flat:
    flat = Flat()
    flat.ports = {
        "lat": {"in": {}, "out": {"y": 0}},
        "booRep": {"in": {"u": 0}, "out": {"y": 2}},
        "and4[1]": {"in": {"u1": 0, "u2": 0}, "out": {"y": 0}},
        "and4[2]": {"in": {"u1": 0, "u2": 0}, "out": {"y": 0}},
    }
    flat.edges = [("lat.y", "booRep.u"), ("booRep.y", "and4.u2")]
    if wire_u1:
        flat.edges.append(("booRep.y", "and4.u1"))
    return flat


def test_connect_to_whole_array_instance_is_expanded() -> None:
    # connect(booRep.y, and4.u2) with And and4[2]: element i drives and4[i].u2
    doc, problems = to_document("arr", _flat_with_array_instance(wire_u1=True))
    conns = {(c["from"], c["to"]) for c in doc["connections"]}
    assert ("booRep.y1", "and4_1.u2") in conns
    assert ("booRep.y2", "and4_2.u2") in conns
    assert ("booRep.y2", "and4_2.u1") in conns
    assert not problems


def test_unconnected_input_is_a_net_problem() -> None:
    _, problems = to_document("arr", _flat_with_array_instance(wire_u1=False))
    assert sorted(problems) == ["unconnected input and4[1].u1", "unconnected input and4[2].u1"]


def test_committed_official_sources_have_no_net_problems() -> None:
    bad = {
        path.name: doc["provenance"]["net_problems"]
        for path in sorted(OFFICIAL.glob("*.json"))
        if (doc := json.loads(path.read_text(encoding="utf-8")))["provenance"]["net_problems"]
    }
    assert not bad


CASES = REPO / "tests" / "fixtures" / "flatten_cases" / "json"  # modelica-json output of ../mo


@pytest.fixture(scope="module")
def cases() -> Flattener:
    return Flattener(CASES)


def _params(doc: dict) -> dict:
    return {b["id"]: b["parameters"] for b in doc["blocks"]}


def test_extends_clause_modification_reaches_the_base_parameter(cases: Flattener) -> None:
    doc, _ = flatten_class(cases, "FlattenCases.Derived", use_validation_parameters=False)
    assert _params(doc)["gai"]["k"] == 2  # extends Base(k=2); Base declares k=1


def test_array_instance_modifications(cases: Flattener) -> None:
    doc, info = flatten_class(cases, "FlattenCases.ArrayMods", use_validation_parameters=False)
    p = _params(doc)
    assert [p["eacGai_1"]["k"], p["eacGai_2"]["k"]] == [5, 5]  # each k=5
    assert [p["eleGai_1"]["k"], p["eleGai_2"]["k"]] == [1, 2]  # k={1,2}
    assert [p["sumGai_1"]["k"], p["sumGai_2"]["k"]] == [4, 6]  # k={1,2}+{3,4}
    assert p["mulSum_1"]["k"] == p["mulSum_2"]["k"] == [10, 20]  # each k={10,20}
    assert not info["net_problems"]


def test_extends_override_rebinding_an_each_value(cases: Flattener) -> None:
    doc, _ = flatten_class(cases, "FlattenCases.Rebound", use_validation_parameters=False)
    p = _params(doc)  # extends ArrayMods(eacGai(k={7,8})): no longer "each"
    assert [p["eacGai_1"]["k"], p["eacGai_2"]["k"]] == [7, 8]


def test_extends_attribute_only_override_keeps_the_binding(cases: Flattener) -> None:
    doc, _ = flatten_class(cases, "FlattenCases.AttrOnly", use_validation_parameters=False)
    p = _params(doc)  # extends ArrayMods(eacGai(each k(min=0)))
    assert [p["eacGai_1"]["k"], p["eacGai_2"]["k"]] == [5, 5]
    # eleGai(each k(min=0)): "each" on an attribute-only override keeps k={1,2} split
    assert [p["eleGai_1"]["k"], p["eleGai_2"]["k"]] == [1, 2]


def test_array_arithmetic_is_element_wise(cases: Flattener) -> None:
    assert list(cases.evaluate("{1,2}+{3,4}", {})) == [4, 6]
    assert list(cases.evaluate("2*{1,2}", {})) == [2, 4]
    with pytest.raises(Unresolved):
        cases.evaluate("{1,2}+{3,4,5}", {})


def test_enum_literal_text_is_idempotent_after_array_mod_rerender(cases: Flattener) -> None:
    """Bindings re-rendered as array-instance modifiers must not re-wrap ENUM (#89)."""
    once = cases._text("fill(freSta <> FreezeStat.No_freeze_stat, n)")
    assert once == "fill(freSta != 'ENUM:FreezeStat.No_freeze_stat', n)"
    assert cases._text(once) == once
    # Already-wrapped form from a prior render must stay intact.
    wrapped = "fill(freSta <> 'ENUM:FreezeStat.No_freeze_stat', n)"
    assert cases._text(wrapped) == once


def test_exported_id_collision_is_refused(cases: Flattener) -> None:
    with pytest.raises(Unresolved, match="both be exported as gai_1"):
        flatten_class(cases, "FlattenCases.Collision", use_validation_parameters=False)


def test_connections_to_a_disabled_connector_are_removed(cases: Flattener) -> None:
    doc, info = flatten_class(cases, "FlattenCases.DisabledConnector", use_validation_parameters=False)
    assert sorted((c["from"], c["to"]) for c in doc["connections"]) == [
        ("b", "chi__gai.u"),
        ("chi__gai.y", "y"),
    ]
    assert not info["net_problems"]
