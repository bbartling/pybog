"""The worked example in docs/making-cdl.md: a new .mo block through to a .bog."""

from __future__ import annotations

import hashlib
import json
import xml.etree.ElementTree as ET
from pathlib import Path

from bog_builder.bog_inspect import assert_valid_bog, read_bog_xml
from bog_builder.cdl import cxf_to_cdl_document, import_cdl_json, import_cxf, normalize_cdl_graph
from bog_builder.cdl.flatten import Flattener, flatten_class

REPO = Path(__file__).resolve().parents[1]
HERE = REPO / "examples" / "cdl_bogs" / "making_cdl"
MO = HERE / "PyBogExamples" / "ExhaustFanEnable.mo"
MJ = HERE / "modelica_json"
CXF = HERE / "cxf" / "PyBogExamples" / "ExhaustFanEnable.jsonld"
FLAT = REPO / "examples" / "cdl_bogs" / "sources" / "making_cdl" / "exhaust_fan_enable.json"
CLASS = "PyBogExamples.ExhaustFanEnable"


def test_modelica_json_output_is_from_the_committed_mo_file() -> None:
    mj = json.loads((MJ / "PyBogExamples" / "ExhaustFanEnable.json").read_text(encoding="utf-8"))
    text = MO.read_bytes().replace(b"\r\n", b"\n")
    assert mj["checksum"] == hashlib.md5(text).hexdigest()  # noqa: S324 - modelica-json's own checksum


def test_flattening_gives_the_committed_document() -> None:
    doc, info = flatten_class(Flattener(MJ), CLASS, name="ExhaustFanEnable")
    committed = json.loads(FLAT.read_text(encoding="utf-8"))
    assert doc == committed
    assert not info["net_problems"]
    params = {b["id"]: b["parameters"] for b in doc["blocks"]}
    assert params["hys"]["uLow"] == 76 and params["hys"]["uHigh"] == 78


def test_document_imports_for_commissioning_and_saves(tmp_path: Path) -> None:
    doc = json.loads(FLAT.read_text(encoding="utf-8"))
    builder = import_cdl_json(doc, policy="commissioning")
    assert "PyBogExamples.ExhaustFanEnable" in builder.get_text_note()
    out = tmp_path / "exhaust_fan_enable.bog"
    builder.save(str(out))
    assert out.stat().st_size > 0


def test_modelica_json_cxf_output_describes_the_same_sequence() -> None:
    """``modelica-json -o cxf --elementary`` output, read as modelica-json wrote it."""
    from_cxf = normalize_cdl_graph(cxf_to_cdl_document(json.loads(CXF.read_text(encoding="utf-8"))))
    flat = normalize_cdl_graph(json.loads(FLAT.read_text(encoding="utf-8")))
    assert from_cxf["connections"] == flat["connections"]
    assert from_cxf["inputs"] == flat["inputs"]
    assert [(b["path"], b["class"]) for b in from_cxf["blocks"]] == [
        (b["path"], b["class"]) for b in flat["blocks"]
    ]
    # CXF carries the assignments in the source; the flattener also fills in class defaults.
    by_path = {b["path"]: b["parameters"] for b in flat["blocks"]}
    for block in from_cxf["blocks"]:
        assert block["parameters"].items() <= by_path[block["path"]].items()
    assert {b["path"]: b["parameters"] for b in from_cxf["blocks"]}["hys"] == {
        "uLow": 76,
        "uHigh": 78,
    }


def _wiring(archive: Path) -> tuple[dict[str, tuple[str, str]], set[tuple[str, str, str, str]]]:
    """Components (name -> type and constant value) and links by name, ignoring order."""
    root = ET.fromstring(read_bog_xml(archive))
    name_of = {el.get("h"): el.get("n") for el in root.iter("p") if el.get("h")}
    components: dict[str, tuple[str, str]] = {}
    links: set[tuple[str, str, str, str]] = set()
    for el in root.iter("p"):
        kind = el.get("t", "")
        if not kind.startswith(("kitControl:", "control:")):
            continue
        value = el.find("./p[@n='out']/p[@n='value']")
        components[el.get("n")] = (kind, "" if value is None else value.get("v"))
        for link in el.findall("./p[@t='b:Link']"):
            slots = {p.get("n"): p.get("v") for p in link}
            source = name_of[slots["sourceOrd"].removeprefix("h:")]
            links.add((source, slots["sourceSlotName"], el.get("n"), slots["targetSlotName"]))
    return components, links


def test_cxf_and_flat_document_build_the_same_wire_sheet(tmp_path: Path) -> None:
    cxf = json.loads(CXF.read_text(encoding="utf-8"))
    flat = json.loads(FLAT.read_text(encoding="utf-8"))
    import_cxf(cxf, policy="commissioning", dev_note=False).save(tmp_path / "cxf.bog")
    import_cdl_json(flat, policy="commissioning", dev_note=False).save(tmp_path / "flat.bog")
    assert_valid_bog(tmp_path / "cxf.bog")
    components, links = _wiring(tmp_path / "cxf.bog")
    assert (components, links) == _wiring(tmp_path / "flat.bog")
    assert components["hys__lo"] == ("kitControl:NumericConst", "76.0")
    assert components["hys__hi"] == ("kitControl:NumericConst", "78.0")
    assert ("hys__set", "out", "and2", "inA") in links
