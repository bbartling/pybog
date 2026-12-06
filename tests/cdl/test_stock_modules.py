"""Guards for stock Niagara modules and cross-engine validation notes."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from bog_builder.bog_inspect import read_bog_xml
from bog_builder.builder import BogFolderBuilder
from bog_builder.cdl import import_cdl_json
from bog_builder.cdl.timed_simulator import timed_graph_from_builder
from bog_builder.cdl.validation_note import (
    add_cross_engine_validation_note,
    case_id_for_source,
    parse_results_table,
    pin_labels,
    verdict_note_for_source,
)

REPO = Path(__file__).resolve().parents[2]
RESULTS = REPO / "validation" / "RESULTS.md"
CDL_SOURCES = REPO / "examples" / "cdl_bogs" / "sources"

STOCK_MODULE_PREFIXES = frozenset({"b", "baja", "control", "conv", "converters", "kitControl", "sch", "schedule"})


def _module_prefixes(xml_bytes: bytes) -> set[str]:
    root = ET.fromstring(xml_bytes)
    found: set[str] = set()
    for el in root.iter("p"):
        type_name = el.attrib.get("t")
        if type_name and ":" in type_name:
            found.add(type_name.split(":", 1)[0])
        module = el.attrib.get("m")
        if module and "=" in module:
            found.add(module.split("=", 1)[0])
            found.add(module.split("=", 1)[1])
    return found


def test_parse_results_and_pins() -> None:
    rows = parse_results_table(RESULTS.read_text(encoding="utf-8"))
    assert "lbnl.reals.limit_slew" in rows
    assert rows["lbnl.reals.limit_slew"]["pybog"] == "pass"
    assert rows["g36.import.boiler_staging"]["oce"] == "pass"
    assert rows["g36.import.boiler_staging"]["obc"] == "pass"
    assert rows["g36.import.g36_duct_static_trim_respond"]["oce"] == "unsupported"
    assert rows["g36.import.g36_duct_static_trim_respond"]["obc"] == "unsupported"
    # No peer engine ran this case, so PyBog traces are produced but unverified.
    assert rows["g36.import.g36_duct_static_trim_respond"]["pybog"] == "unverified"
    oce_label, obc_label = pin_labels()
    assert "v0.7.0" in oce_label
    assert "75386ae" in oce_label
    assert obc_label == "e9f382d"
    assert case_id_for_source("elementary/reals_limit_slew_rate.json") == "lbnl.reals.limit_slew"
    assert case_id_for_source("g36/boiler_staging.json") == "g36.import.boiler_staging"
    assert case_id_for_source("elementary/reals_subtract.json") is None


def test_verdict_note_uses_results_and_skip_when_missing() -> None:
    slew = verdict_note_for_source("elementary/reals_limit_slew_rate.json")
    assert "PyBog: pass" in slew
    assert "obc (e9f382d): pass" in slew
    assert "OCE (v0.7.0 75386ae): pass" in slew
    missing = verdict_note_for_source("elementary/reals_subtract.json")
    assert "PyBog: skip" in missing
    assert "obc (e9f382d): skip" in missing
    assert "OCE (v0.7.0 75386ae): skip" in missing


def test_limit_slew_rate_emits_numeric_delay_and_simulates() -> None:
    source = CDL_SOURCES / "elementary" / "reals_limit_slew_rate.json"
    document = json.loads(source.read_text(encoding="utf-8"))
    builder = import_cdl_json(document)
    assert builder._components["sr"]["type"] == "kitControl:NumericDelay"
    assert builder._sim_types["sr"] == "cdlSim:LimitSlewRate"
    graph = timed_graph_from_builder(builder)
    assert graph.block_types["sr"] == "cdlSim:LimitSlewRate"
    graph.reset(0.0)
    graph.evaluate({"u": 0.0})


def test_save_rejects_cdl_sim_types(tmp_path: Path) -> None:
    builder = BogFolderBuilder("SimOnly", debug=False)
    builder.add_cdl_ramp_source("ramp")
    with pytest.raises(ValueError, match="cdlSim:RampSource"):
        builder.save(str(tmp_path / "nope.bog"))


def test_string_writable_and_stock_modules_in_slew_bog(tmp_path: Path) -> None:
    source = CDL_SOURCES / "elementary" / "reals_limit_slew_rate.json"
    document = json.loads(source.read_text(encoding="utf-8"))
    builder = import_cdl_json(document)
    add_cross_engine_validation_note(builder, Path("elementary") / "reals_limit_slew_rate.json")
    out = tmp_path / "reals_limit_slew_rate.bog"
    builder.save(str(out))
    xml = read_bog_xml(out)
    text = xml.decode("utf-8")
    assert "cdlSim" not in text
    assert 't="kitControl:NumericDelay"' in text
    assert 't="control:StringWritable"' in text
    assert "Validation (cross-engine)" in text
    assert "PyBog: pass" in text
    prefixes = _module_prefixes(xml)
    unexpected = prefixes - STOCK_MODULE_PREFIXES
    assert not unexpected, unexpected

def test_status_empty_prefix_is_skip() -> None:
    from bog_builder.cdl.validation_note import _status

    assert _status("") == "skip"
    assert _status("; pending") == "skip"
    assert _status("fail; details") == "fail"
    assert _status("pass; max_err=0") == "pass"


def test_timed_sim_accepts_validation_string_writable() -> None:
    source = CDL_SOURCES / "elementary" / "reals_limit_slew_rate.json"
    document = json.loads(source.read_text(encoding="utf-8"))
    builder = import_cdl_json(document)
    add_cross_engine_validation_note(builder, Path("elementary") / "reals_limit_slew_rate.json")
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    outs = graph.evaluate({"u": 0.0})
    assert "Validation" in graph.block_types
    assert "Validation (cross-engine)" in str(outs.get("Validation", {}).get("out", graph.block_properties["Validation"].get("defaultValue", "")))
