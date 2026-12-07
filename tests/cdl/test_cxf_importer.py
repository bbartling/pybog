"""CXF import, normalized graph export, and connection parity tests."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from bog_builder.bog_inspect import assert_valid_bog
from bog_builder.cdl import (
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


def test_enable_reference_connection_count() -> None:
    """modelica-json CXF reference must not drop internal connections."""
    cxf = _load_json(FIXTURE_CXF / "enable.jsonld")
    doc = cxf_to_cdl_document(cxf)
    assert len(doc["blocks"]) == 21
    assert len(doc["connections"]) >= 35
    assert {"from": "TOut", "to": "sub1.u1"} in doc["connections"]


def test_enable_has_instance_parameters_and_integer_input() -> None:
    cxf = _load_json(FIXTURE_CXF / "enable.jsonld")
    doc = cxf_to_cdl_document(cxf)
    ent = next(b for b in doc["blocks"] if b["id"] == "entSubst1")
    assert ent["parameters"]["k"] is False
    ufps = next(i for i in doc["inputs"] if i["name"] == "uFreProSta")
    assert ufps["type"] == "integer"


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