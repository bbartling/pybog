"""CXF import, normalized graph export, and connection parity tests."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from bog_builder.bog_inspect import assert_valid_bog
from bog_builder.cdl import (
    CxfImportError,
    cxf_to_cdl_document,
    dump_normalized_cdl_graph,
    graphs_equal,
    import_cdl_json,
    import_cxf,
    normalize_cdl_graph,
)
from validation.harness.cdl_to_cxf import cdl_document_to_cxf

REPO = Path(__file__).resolve().parents[2]
G36 = REPO / "examples" / "cdl_bogs" / "sources" / "g36"
G36_CXF = REPO / "examples" / "cdl_bogs" / "sources" / "cxf" / "g36"
FIXTURE_CXF = Path(__file__).parent / "fixtures" / "cxf"
VALIDATION_CXF = REPO / "validation" / "cxf"


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_cxf_logical_and_matches_cdl_json() -> None:
    cdl = {
        "name": "logical_and",
        "inputs": [
            {"name": "u1", "type": "boolean"},
            {"name": "u2", "type": "boolean"},
        ],
        "outputs": [{"name": "y", "type": "boolean"}],
        "blocks": [{"id": "and1", "class": "Buildings.Controls.OBC.CDL.Logical.And"}],
        "connections": [
            {"from": "u1", "to": "and1.u1"},
            {"from": "u2", "to": "and1.u2"},
            {"from": "and1", "to": "y"},
        ],
    }
    cxf = cdl_document_to_cxf(cdl, case_id="logical_and")
    assert graphs_equal(cdl, cxf_to_cdl_document(cxf))


def _without_conditions(cxf: dict) -> dict:
    """The fixture with its ``if`` declarations removed, to test how the rest is read."""
    dropped = ("isConditionalComponent", "conditionalExpression")
    graph = [
        {key: value for key, value in node.items() if not key.endswith(dropped)}
        for node in cxf["@graph"]
    ]
    return {**cxf, "@graph": graph}


def test_enable_reference_connection_count() -> None:
    """modelica-json CXF reference must not drop internal connections."""
    cxf = _without_conditions(_load_json(FIXTURE_CXF / "enable.jsonld"))
    doc = cxf_to_cdl_document(cxf)
    assert len(doc["blocks"]) == 21
    assert len(doc["connections"]) >= 35
    assert {"from": "TOut", "to": "sub1.u1"} in doc["connections"]


def test_enable_has_instance_parameters_and_integer_input() -> None:
    cxf = _without_conditions(_load_json(FIXTURE_CXF / "enable.jsonld"))
    doc = cxf_to_cdl_document(cxf)
    ent = next(b for b in doc["blocks"] if b["id"] == "entSubst1")
    assert ent["parameters"]["k"] is False
    ufps = next(i for i in doc["inputs"] if i["name"] == "uFreProSta")
    assert ufps["type"] == "integer"


def test_conditional_components_follow_the_parameter() -> None:
    """Both branches of an ``if`` are in the file; only the one that holds is imported."""
    cxf = _load_json(FIXTURE_CXF / "enable.jsonld")
    with_enthalpy = cxf_to_cdl_document(cxf)
    ids = {block["id"] for block in with_enthalpy["blocks"]}
    assert len(ids) == 20 and "hysOutEnt" in ids and "entSubst1" not in ids
    assert {"hOut", "hOutCut"} <= {i["name"] for i in with_enthalpy["inputs"]}

    without = cxf_to_cdl_document(cxf, parameters={"use_enthalpy": False})
    ids = {block["id"] for block in without["blocks"]}
    assert len(ids) == 19 and "entSubst1" in ids and not {"hysOutEnt", "sub2"} & ids
    assert not {"hOut", "hOutCut"} & {i["name"] for i in without["inputs"]}
    assert not any("hOut" in c["from"] for c in without["connections"])


def test_conditional_components_without_a_value_are_refused_by_name() -> None:
    cxf = _load_json(FIXTURE_CXF / "enable.jsonld")
    use_enthalpy = next(n for n in cxf["@graph"] if n["@id"].endswith(".use_enthalpy"))
    del use_enthalpy["S231:value"]
    with pytest.raises(CxfImportError) as info:
        cxf_to_cdl_document(cxf)
    message = str(info.value)
    assert message.startswith("5 conditional component(s) cannot be evaluated from CXF")
    for named in ("entSubst1 (if not use_enthalpy)", "hysOutEnt (if use_enthalpy)", "hOut (if"):
        assert named in message
    assert "No value for: use_enthalpy." in message
    assert "--param NAME=VALUE" in message


def test_multisum_k_vector_regroups() -> None:
    cdl = {
        "name": "ms",
        "inputs": [{"name": f"u{i}", "type": "real"} for i in (1, 2)],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [
            {
                "id": "s",
                "class": "Buildings.Controls.OBC.CDL.Reals.MultiSum",
                "parameters": {"nin": 2, "k": [2.0, 3.0]},
            }
        ],
        "connections": [
            {"from": "u1", "to": "s.u1"},
            {"from": "u2", "to": "s.u2"},
            {"from": "s", "to": "y"},
        ],
    }
    doc = cxf_to_cdl_document(cdl_document_to_cxf(cdl, case_id="ms"))
    params = doc["blocks"][0]["parameters"]
    assert params.get("k") == [2.0, 3.0]


def test_assert_instance_edges_skipped() -> None:
    cxf = {
        "@context": {"S231": "http://data.ashrae.org/S231#", "ex": "http://example.org#"},
        "@graph": [
            {
                "@id": "ex:T.root",
                "@type": "S231:Block",
                "S231:containsBlock": [{"@id": "ex:T.root.asr"}],
                "S231:hasInput": [{"@id": "ex:T.root.u"}],
                "S231:label": "T",
            },
            {
                "@id": "ex:T.root.asr",
                "@type": "ex:Buildings.Controls.OBC.CDL.Utilities.Assert",
                "S231:hasInstance": [{"@id": "ex:T.root.asr.u"}],
                "S231:label": "asr",
            },
            {"@id": "ex:T.root.asr.u", "S231:isConnectedTo": {"@id": "ex:T.root.u"}},
            {
                "@id": "ex:T.root.u",
                "@type": "S231:RealInput",
                "S231:label": "u",
            },
        ],
    }
    doc = cxf_to_cdl_document(cxf)
    assert doc["blocks"] == []
    assert doc["connections"] == []


def test_input_defaults_normalized() -> None:
    cdl = _load_json(G36 / "g36_sat_trim_respond.json")
    cxf = cdl_document_to_cxf(cdl, case_id="g36_sat_trim_respond")
    norm = normalize_cdl_graph(cxf_to_cdl_document(cxf))
    oat = next(i for i in norm["inputs"] if i["name"] == "OAT_F")
    assert oat["default"] == 40.0


def test_multi_and_array_connections_preserved() -> None:
    """Vector inputs expanded to u1..uN must all appear in the normalized graph."""
    cdl = {
        "name": "multi_and_vector",
        "inputs": [{"name": f"u{i}", "type": "boolean"} for i in range(1, 5)],
        "outputs": [{"name": "y", "type": "boolean"}],
        "blocks": [
            {
                "id": "m1",
                "class": "Buildings.Controls.OBC.CDL.Logical.MultiAnd",
                "parameters": {"nin": 4},
            }
        ],
        "connections": (
            [{"from": f"u{i}", "to": f"m1.u{i}"} for i in range(1, 5)]
            + [{"from": "m1", "to": "y"}]
        ),
    }
    cxf = cdl_document_to_cxf(cdl, case_id="multi_and_vector")
    norm = normalize_cdl_graph(cxf_to_cdl_document(cxf))
    inputs_to_block = [c for c in norm["connections"] if c["to"].startswith("m1.u")]
    assert len(inputs_to_block) == 4
    assert {c["to"] for c in inputs_to_block} == {f"m1.u{i}" for i in range(1, 5)}


@pytest.mark.parametrize("cdl_path", sorted(G36.glob("*.json")), ids=lambda p: p.stem)
def test_g36_cxf_fixture_matches_cdl_json(cdl_path: Path) -> None:
    cdl = _load_json(cdl_path)
    cxf_path = G36_CXF / f"{cdl_path.stem}.jsonld"
    assert cxf_path.is_file(), f"missing CXF fixture {cxf_path}"
    from_cxf = cxf_to_cdl_document(_load_json(cxf_path))
    assert graphs_equal(cdl, from_cxf)


@pytest.mark.parametrize("cdl_path", sorted(G36.glob("*.json")), ids=lambda p: p.stem)
def test_g36_cxf_and_cdl_json_same_bog_shape(cdl_path: Path, tmp_path: Path) -> None:
    cdl = _load_json(cdl_path)
    cxf = _load_json(G36_CXF / f"{cdl_path.stem}.jsonld")
    stem = cdl_path.stem
    b_cdl = tmp_path / f"{stem}_cdl.bog"
    b_cxf = tmp_path / f"{stem}_cxf.bog"
    import_cdl_json(cdl, dev_note=False).save(str(b_cdl))
    import_cxf(cxf, dev_note=False).save(str(b_cxf))
    assert_valid_bog(b_cdl)
    assert_valid_bog(b_cxf)
    from bog_builder.bog_inspect import inspect_bog_archive

    sum_cdl = inspect_bog_archive(b_cdl)
    sum_cxf = inspect_bog_archive(b_cxf)
    assert len(sum_cdl.links) == len(sum_cxf.links)


def test_validation_cxf_round_trip() -> None:
    for path in sorted(VALIDATION_CXF.glob("*.json")):
        cxf = _load_json(path)
        doc = cxf_to_cdl_document(cxf)
        assert doc["blocks"], path.name
        assert doc["connections"], path.name


def test_graph_cli_on_cxf(tmp_path: Path) -> None:
    cxf = VALIDATION_CXF / "logical_and.cxf.json"
    out = tmp_path / "norm.json"
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "bog_builder.cdl.graph_cli",
            str(cxf),
        ],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=True,
    )
    out.write_text(proc.stdout)
    payload = json.loads(out.read_text())
    assert payload["blocks"][0]["class"].endswith("Logical.And")
    cli_json = json.loads(proc.stdout)
    direct = json.loads(dump_normalized_cdl_graph(cxf_to_cdl_document(_load_json(cxf))))
    assert cli_json == direct

# The documents below follow the layout of modelica-json 9f6ec3d output for
# Buildings v14.0.0: the 231 vocabulary under the ``S231P`` https namespace,
# instance values as written in the Modelica source, array subscripts
# percent-encoded in IRIs.
_EX = "http://example.org#"
_S231P = "https://data.ashrae.org/S231P#"
_SEQ = "Buildings.Controls.OBC.ASHRAE.G36.Demo.Alarm"


def _modelica_json_cxf(type_namespace: str = _EX) -> dict:
    root = f"{_EX}{_SEQ}"
    cdl = f"{type_namespace}Buildings.Controls.OBC.CDL."
    return {
        "@context": {"S231P": _S231P},
        "@graph": [
            {
                "@id": root,
                "@type": "S231P:Block",
                "S231P:containsBlock": [{"@id": f"{root}.hys"}, {"@id": f"{root}.setPoi"}],
                "S231P:hasInput": {"@id": f"{root}.u"},
                "S231P:hasOutput": {"@id": f"{root}.y"},
                "S231P:hasParameter": [
                    {"@id": f"{root}.damPosHys"},
                    {"@id": f"{root}.floHys"},
                    {"@id": f"{root}.band"},
                ],
                "S231P:label": "Alarm",
            },
            {
                "@id": f"{root}.damPosHys",
                "@type": "S231P:Parameter",
                "S231P:isOfDataType": {"@id": "S231P:Real"},
                "S231P:label": "damPosHys",
                "S231P:value": {
                    "@value": "0.25",
                    "@type": "http://www.w3.org/2001/XMLSchema#decimal",
                },
            },
            {
                "@id": f"{root}.floHys",
                "@type": "S231P:Parameter",
                "S231P:isOfDataType": {"@id": "S231P:Real"},
                "S231P:label": "floHys",
            },
            {
                "@id": f"{root}.band",
                "@type": "S231P:Parameter",
                "S231P:isOfDataType": {"@id": "S231P:Real"},
                "S231P:label": "band",
                "S231P:value": "2*damPosHys",
            },
            {
                "@id": f"{root}.hys",
                "@type": f"{cdl}Reals.Hysteresis",
                "S231P:hasInstance": [
                    {"@id": f"{root}.hys.u"},
                    {"@id": f"{root}.hys.uHigh"},
                    {"@id": f"{root}.hys.uLow"},
                    {"@id": f"{root}.hys.y"},
                ],
                "S231P:label": "hys",
            },
            {"@id": f"{root}.hys.uLow", "S231P:isFinal": True, "S231P:value": "0.5*damPosHys"},
            {"@id": f"{root}.hys.uHigh", "S231P:isFinal": True, "S231P:value": "band"},
            {"@id": f"{root}.hys.y", "S231P:isConnectedTo": {"@id": f"{root}.y"}},
            {
                "@id": f"{root}.setPoi",
                "@type": f"{cdl}Reals.Sources.Constant",
                "S231P:hasInstance": [{"@id": f"{root}.setPoi.k"}, {"@id": f"{root}.setPoi.y"}],
                "S231P:label": "setPoi",
            },
            {"@id": f"{root}.setPoi.k", "S231P:isFinal": True, "S231P:value": "273.15 +20"},
            {"@id": f"{root}.u", "@type": "S231P:RealInput", "S231P:label": "u",
             "S231P:isConnectedTo": {"@id": f"{root}.hys.u"}},
            {"@id": f"{root}.y", "@type": "S231P:BooleanOutput", "S231P:label": "y"},
        ],
    }


def _parameters_of(doc: dict, block_id: str) -> dict:
    return next(b for b in doc["blocks"] if b["id"] == block_id)["parameters"]


@pytest.mark.parametrize("type_namespace", [_EX, _S231P])
def test_modelica_json_class_iris_are_read(type_namespace: str) -> None:
    doc = cxf_to_cdl_document(_modelica_json_cxf(type_namespace))
    assert {b["id"]: b["class"] for b in doc["blocks"]} == {
        "hys": "Buildings.Controls.OBC.CDL.Reals.Hysteresis",
        "setPoi": "Buildings.Controls.OBC.CDL.Reals.Sources.Constant",
    }
    assert {"from": "u", "to": "hys.u"} in doc["connections"]
    assert {"from": "hys.y", "to": "y"} in doc["connections"]


def test_parameter_references_and_arithmetic_are_evaluated() -> None:
    doc = cxf_to_cdl_document(_modelica_json_cxf())
    assert _parameters_of(doc, "hys") == {"uLow": 0.125, "uHigh": 0.5}
    assert _parameters_of(doc, "setPoi") == {"k": pytest.approx(293.15)}


def test_parameters_argument_overrides_a_default() -> None:
    doc = cxf_to_cdl_document(_modelica_json_cxf(), parameters={"damPosHys": 0.1})
    assert _parameters_of(doc, "hys") == {"uLow": 0.05, "uHigh": 0.2}


def test_parameters_argument_rejects_an_unknown_name() -> None:
    with pytest.raises(CxfImportError, match="'damPosHis' is not a parameter.*damPosHys"):
        cxf_to_cdl_document(_modelica_json_cxf(), parameters={"damPosHis": 0.1})


def test_parameter_without_a_value_stays_text_until_supplied() -> None:
    cxf = _modelica_json_cxf()
    node = next(n for n in cxf["@graph"] if n["@id"].endswith(".hys.uLow"))
    node["S231P:value"] = "floHys"
    assert _parameters_of(cxf_to_cdl_document(cxf), "hys")["uLow"] == "floHys"
    doc = cxf_to_cdl_document(cxf, parameters={"floHys": 0.05})
    assert _parameters_of(doc, "hys")["uLow"] == 0.05


def test_enumeration_literal_needs_a_value_from_the_caller() -> None:
    stage0 = "Buildings.Controls.OBC.ASHRAE.G36.Types.FreezeProtectionStages.stage0"
    cxf = _modelica_json_cxf()
    node = next(n for n in cxf["@graph"] if n["@id"].endswith(".setPoi.k"))
    node["S231P:value"] = stage0
    assert _parameters_of(cxf_to_cdl_document(cxf), "setPoi")["k"] == stage0
    doc = cxf_to_cdl_document(cxf, parameters={stage0: 0})
    assert _parameters_of(doc, "setPoi")["k"] == 0


def test_text_that_is_not_arithmetic_is_left_alone() -> None:
    cxf = _modelica_json_cxf()
    node = next(n for n in cxf["@graph"] if n["@id"].endswith(".setPoi.k"))
    for text in ("max(damPosHys, 1)", "damPosHys/0", "Warning: 50% of the setpoint."):
        node["S231P:value"] = text
        assert _parameters_of(cxf_to_cdl_document(cxf), "setPoi")["k"] == text


def test_percent_encoded_vector_port_is_an_indexed_port() -> None:
    root = f"{_EX}Buildings.Controls.OBC.CDL.Integers.Validation.Equal"
    cdl = f"{_EX}Buildings.Controls.OBC.CDL."
    cxf = {
        "@context": {"S231P": _S231P},
        "@graph": [
            {
                "@id": root,
                "@type": "S231P:Block",
                "S231P:containsBlock": [{"@id": f"{root}.tab"}, {"@id": f"{root}.reaToInt"}],
                "S231P:label": "Equal",
            },
            {
                "@id": f"{root}.tab",
                "@type": f"{cdl}Reals.Sources.TimeTable",
                "S231P:hasInstance": [{"@id": f"{root}.tab.table"}, {"@id": f"{root}.tab.y%5B1%5D"}],
            },
            {"@id": f"{root}.tab.table", "S231P:value": "[0,0;0.3,1;1,0]"},
            {"@id": f"{root}.tab.y%5B1%5D", "S231P:isConnectedTo": {"@id": f"{root}.reaToInt.u"}},
            {
                "@id": f"{root}.reaToInt",
                "@type": f"{cdl}Conversions.RealToInteger",
                "S231P:hasInstance": [{"@id": f"{root}.reaToInt.u"}],
            },
        ],
    }
    doc = cxf_to_cdl_document(cxf)
    assert doc["connections"] == [{"from": "tab.y1", "to": "reaToInt.u"}]
    links = import_cxf(cxf, dev_note=False)._links
    assert sorted(
        (lk["target_name"], lk["target_slot"]) for lk in links if lk["source_name"] == "tab"
    ) == [("reaToInt__abs", "inA"), ("reaToInt__pos", "inA")]


def test_class_relative_to_the_enclosing_package_is_qualified() -> None:
    root = f"{_EX}Buildings.Controls.OBC.CDL.Reals.Validation.Abs"
    cxf = {
        "@context": {"S231P": _S231P},
        "@graph": [
            {
                "@id": root,
                "@type": "S231P:Block",
                "S231P:containsBlock": [{"@id": f"{root}.con"}],
                "S231P:label": "Abs",
            },
            {
                "@id": f"{root}.con",
                "@type": f"{_EX}Reals.Sources.Constant",
                "S231P:hasInstance": [{"@id": f"{root}.con.k"}],
            },
            {"@id": f"{root}.con.k", "S231P:value": 2},
        ],
    }
    doc = cxf_to_cdl_document(cxf)
    assert doc["blocks"][0]["class"] == "Buildings.Controls.OBC.CDL.Reals.Sources.Constant"


def test_block_of_a_class_outside_cdl_is_kept_for_the_importer_to_refuse() -> None:
    cxf = _modelica_json_cxf()
    node = next(n for n in cxf["@graph"] if n["@id"].endswith(".setPoi"))
    node["@type"] = f"{_EX}Modelica.Blocks.Sources.Constant"
    doc = cxf_to_cdl_document(cxf)
    assert _parameters_of(doc, "setPoi") is not None
    with pytest.raises(ValueError, match="Modelica.Blocks.Sources.Constant"):
        import_cxf(cxf, dev_note=False)


def test_package_file_without_graph_is_refused() -> None:
    with pytest.raises(CxfImportError, match="no @graph"):
        cxf_to_cdl_document({"@context": {"S231P": _S231P}})


def test_import_cxf_builds_a_savable_archive(tmp_path: Path) -> None:
    out = tmp_path / "alarm.bog"
    import_cxf(_modelica_json_cxf(_S231P), dev_note=False).save(str(out))
    assert_valid_bog(out)


@pytest.mark.parametrize("flag", [True, "true", {"@value": "true"}])
def test_conditional_connector_on_an_undeclared_name_is_refused(flag: object) -> None:
    cxf = _modelica_json_cxf()
    root = f"{_EX}{_SEQ}"
    node = next(n for n in cxf["@graph"] if n["@id"] == f"{root}.u")
    node["S231P:isConditionalComponent"] = flag
    node["S231P:conditionalExpression"] = "have_sen"
    with pytest.raises(CxfImportError, match=r"1 conditional component.*: u \(if have_sen\)\."):
        cxf_to_cdl_document(cxf)


def test_false_conditional_flag_and_conditional_assert_are_not_refused() -> None:
    cxf = _modelica_json_cxf()
    root = f"{_EX}{_SEQ}"
    graph = cxf["@graph"]
    next(n for n in graph if n["@id"] == f"{root}.hys")["S231P:isConditionalComponent"] = False
    graph[0]["S231P:containsBlock"].append({"@id": f"{root}.assMes"})
    graph.append(
        {
            "@id": f"{root}.assMes",
            "@type": f"{_EX}Buildings.Controls.OBC.CDL.Utilities.Assert",
            "S231P:isConditionalComponent": True,
            "S231P:conditionalExpression": "have_sen",
            "S231P:label": "assMes",
        }
    )
    doc = cxf_to_cdl_document(cxf, parameters={"floHys": 0.01})
    assert [b["id"] for b in doc["blocks"]] == ["hys", "setPoi"]


def _boolean_cxf(base_flag: str | None = "true") -> dict:
    """Boolean references on each path a value is read from.

    ``enabled = baseFlag`` is a root parameter, ``byInstance.k = enabled`` is a
    hasInstance assignment and ``byParameter.k = enabled`` a hasParameter one.
    """
    root = f"{_EX}Demo.Flags"
    constant = f"{_S231P}Buildings.Controls.OBC.CDL.Logical.Sources.Constant"
    boolean = {"@id": "S231P:Boolean"}
    base = {
        "@id": f"{root}.baseFlag",
        "@type": "S231P:Parameter",
        "S231P:isOfDataType": boolean,
        "S231P:label": "baseFlag",
    }
    if base_flag is not None:
        base["S231P:value"] = base_flag
    return {
        "@context": {"S231P": _S231P},
        "@graph": [
            {
                "@id": root,
                "@type": "S231P:Block",
                "S231P:containsBlock": [{"@id": f"{root}.byInstance"}, {"@id": f"{root}.byParameter"}],
                "S231P:hasOutput": [{"@id": f"{root}.y1"}, {"@id": f"{root}.y2"}],
                "S231P:hasParameter": [{"@id": f"{root}.enabled"}, {"@id": f"{root}.baseFlag"}],
                "S231P:label": "Flags",
            },
            {
                "@id": f"{root}.enabled",
                "@type": "S231P:Parameter",
                "S231P:isOfDataType": boolean,
                "S231P:label": "enabled",
                "S231P:value": "baseFlag",
            },
            base,
            {
                "@id": f"{root}.byInstance",
                "@type": constant,
                "S231P:hasInstance": [{"@id": f"{root}.byInstance.k"}, {"@id": f"{root}.byInstance.y"}],
                "S231P:label": "byInstance",
            },
            {"@id": f"{root}.byInstance.k", "S231P:isOfDataType": boolean, "S231P:value": "enabled"},
            {"@id": f"{root}.byInstance.y", "S231P:isConnectedTo": {"@id": f"{root}.y1"}},
            {
                "@id": f"{root}.byParameter",
                "@type": constant,
                "S231P:hasInstance": {"@id": f"{root}.byParameter.y"},
                "S231P:hasParameter": {"@id": f"{root}.byParameter.k"},
                "S231P:label": "byParameter",
            },
            {
                "@id": f"{root}.byParameter.k",
                "@type": "S231P:Parameter",
                "S231P:isOfDataType": boolean,
                "S231P:label": "k",
                "S231P:value": "enabled",
            },
            {"@id": f"{root}.byParameter.y", "S231P:isConnectedTo": {"@id": f"{root}.y2"}},
            {"@id": f"{root}.y1", "@type": "S231P:BooleanOutput", "S231P:label": "y1"},
            {"@id": f"{root}.y2", "@type": "S231P:BooleanOutput", "S231P:label": "y2"},
        ],
    }


def _flags(doc: dict) -> dict:
    return {block["id"]: block["parameters"]["k"] for block in doc["blocks"]}


@pytest.mark.parametrize(
    ("text", "expected"), [("true", True), ("false", False), ("1", True), ("0", False)]
)
def test_boolean_reference_resolves_to_the_referenced_literal(text: str, expected: bool) -> None:
    doc = cxf_to_cdl_document(_boolean_cxf(text))
    assert _flags(doc) == {"byInstance": expected, "byParameter": expected}


@pytest.mark.parametrize("value", [True, False])
def test_boolean_reference_follows_an_override(value: bool) -> None:
    doc = cxf_to_cdl_document(_boolean_cxf("false" if value else "true"), parameters={"baseFlag": value})
    assert _flags(doc) == {"byInstance": value, "byParameter": value}


def test_boolean_reference_without_a_value_is_refused_not_read_as_false() -> None:
    cxf = _boolean_cxf(None)
    assert _flags(cxf_to_cdl_document(cxf)) == {"byInstance": "baseFlag", "byParameter": "baseFlag"}
    with pytest.raises(ValueError, match=r"Block 'byInstance' \(.*Logical\.Sources\.Constant\)") as info:
        import_cxf(cxf)
    assert "not a Boolean value: 'baseFlag'" in str(info.value)
    assert "parameters={...}" in str(info.value)
    builder = import_cxf(cxf, parameters={"baseFlag": True}, dev_note=False)
    assert builder._components["byInstance"]["properties"]["value"] is True
    assert builder._components["byParameter"]["properties"]["value"] is True
