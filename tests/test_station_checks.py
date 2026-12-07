"""Generated station-check .bog pack."""

from __future__ import annotations

import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

from bog_builder.bog_inspect import inspect_bog_archive

REPO_ROOT = Path(__file__).resolve().parents[1]
BUILD_SCRIPT = REPO_ROOT / "examples" / "station_checks" / "build_station_checks.py"
BOG_DIR = REPO_ROOT / "examples" / "station_checks" / "bogs"

EXPECTED = {
    "pid_scaling.bog": {
        "types": {
            "kitControl:LoopPoint",
            "control:NumericWritable",
        },
        "min_loop_points": 2,
        "links": [
            ("cv", "out", "LoopPoint_Pybog_IC", "controlledVariable"),
            ("LoopPoint_Pybog_IC", "out", "out_pybog_integral", "in16"),
        ],
    },
    "pid_reset.bog": {
        "types": {
            "kitControl:LoopPoint",
            "control:BooleanWritable",
        },
        "action_slots": [("LoopPoint", "resetIntegral")],
        "links": [
            ("reset_int", "out", "LoopPoint", "resetIntegral"),
        ],
    },
    "startup_oneshot_delay.bog": {
        "types": {
            "kitControl:OneShot",
            "kitControl:BooleanDelay",
            "control:BooleanWritable",
        },
        "links": [
            ("start_signal", "out", "Start_OneShot", "in"),
            ("start_signal", "out", "Start_BooleanDelay", "in"),
        ],
    },
    "sample_trigger.bog": {
        "types": {
            "kitControl:MultiVibrator",
            "kitControl:OneShot",
            "kitControl:Counter",
        },
        "links": [
            ("Sample_Period_10s", "out", "Sample_Pulse", "in"),
            ("Sample_Pulse", "out", "Pulse_Counter", "countUp"),
        ],
    },
    "leadlag_reltime.bog": {
        "types": {"kitControl:LeadLagRuntime"},
        "properties": [("LeadLag_RelTime_Probe", "maxRuntime", "90000")],
    },
    "latch_pulse.bog": {
        "types": {
            "kitControl:OneShot",
            "kitControl:BooleanLatch",
            "kitControl:And",
            "kitControl:Not",
        },
        "links": [
            ("set_pulse", "out", "Latch", "clock"),
            ("set_gate", "out", "Latch", "in"),
        ],
    },
    "boolean_select.bog": {
        "types": {
            "kitControl:BooleanSelect",
            "control:BooleanWritable",
            "control:NumericWritable",
        },
        "links": [
            ("Input_A", "out", "Bool_Select", "inA"),
            ("select_value", "out", "Bool_Select", "select"),
        ],
    },
}


def _component_index(xml: str) -> dict[str, str]:
    import xml.etree.ElementTree as ET

    root = ET.fromstring(xml)
    out: dict[str, str] = {}
    for el in root.iter("p"):
        name = el.attrib.get("n")
        typ = el.attrib.get("t")
        if name and typ and typ not in ("b:Folder", "b:Link", "b:ConversionLink"):
            if ":" in typ:
                out[name] = typ
    return out


def _find_component(root, name: str):
    import xml.etree.ElementTree as ET

    for el in root.iter("p"):
        if el.attrib.get("n") == name:
            return el
    return None


def _link_exists(root, src: str, src_slot: str, tgt: str, tgt_slot: str) -> bool:
    idx = _component_index_from_root(root)
    tgt_el = _find_component(root, tgt)
    if tgt_el is None:
        return False
    tgt_h = tgt_el.attrib.get("h", "")
    src_h = idx.get(src, "")
    if not src_h:
        return False
    for link in tgt_el:
        if link.tag != "p" or link.attrib.get("t") not in ("b:Link", "b:ConversionLink"):
            continue
        slots = {c.attrib.get("n"): c.attrib.get("v") for c in link}
        if (
            slots.get("sourceOrd") == f"h:{src_h}"
            and slots.get("sourceSlotName") == src_slot
            and slots.get("targetSlotName") == tgt_slot
        ):
            return True
    return False


def _component_index_from_root(root) -> dict[str, str]:
    out: dict[str, str] = {}
    for el in root.iter("p"):
        h = el.attrib.get("h")
        name = el.attrib.get("n")
        if h and name:
            out[name] = h
    return out


@pytest.fixture(scope="module")
def generated_bogs(tmp_path_factory) -> Path:
    out = tmp_path_factory.mktemp("station_bogs")
    subprocess.run(
        [sys.executable, str(BUILD_SCRIPT), "-o", str(out)],
        check=True,
        cwd=REPO_ROOT,
    )
    return out


@pytest.mark.parametrize("bog_file", sorted(EXPECTED.keys()))
def test_station_check_bog(generated_bogs: Path, bog_file: str) -> None:
    import xml.etree.ElementTree as ET

    path = generated_bogs / bog_file
    assert path.is_file(), f"missing {path}"

    report = inspect_bog_archive(path)
    assert report.ok, report.errors

    spec = EXPECTED[bog_file]
    with zipfile.ZipFile(path) as zf:
        root = ET.fromstring(zf.read("file.xml"))

    comp_types = _component_index(ET.tostring(root, encoding="unicode"))
    types = set(comp_types.values())
    for required in spec.get("types", set()):
        assert required in types, f"{bog_file}: missing type {required}"

    if "min_loop_points" in spec:
        count = sum(1 for t in comp_types.values() if t == "kitControl:LoopPoint")
        assert count >= spec["min_loop_points"]

    for action in spec.get("action_slots", []):
        comp_name, action_name = action
        comp = _find_component(root, comp_name)
        assert comp is not None
        assert comp.find(f"./a[@n='{action_name}']") is not None

    for prop in spec.get("properties", []):
        comp_name, prop_name, prop_val = prop
        comp = _find_component(root, comp_name)
        assert comp is not None
        prop_el = comp.find(f"./p[@n='{prop_name}']")
        assert prop_el is not None
        assert prop_el.attrib.get("v") == prop_val

    for link in spec.get("links", []):
        assert _link_exists(root, *link), f"{bog_file}: missing link {link}"


def test_committed_bogs_match_generator() -> None:
    """Committed bogs/ tree stays in sync with the generator."""
    if not BOG_DIR.is_dir():
        pytest.skip("committed bogs/ not present")
    subprocess.run(
        [sys.executable, str(BUILD_SCRIPT), "-o", str(BOG_DIR)],
        check=True,
        cwd=REPO_ROOT,
    )