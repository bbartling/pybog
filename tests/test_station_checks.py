"""Generated station-check .bog pack."""

from __future__ import annotations

import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from bog_builder.bog_inspect import inspect_bog_archive, read_bog_xml
from examples.station_checks.build_station_checks import (
    BOG_NAMES,
    HANDLE_BASE_BY_NAME,
    HANDLE_STRIDE,
    ROOT_FOLDER_BY_NAME,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
BOG_DIR = REPO_ROOT / "examples" / "station_checks" / "bogs"

EXPECTED = {
    "pid_scaling.bog": {
        "types": {"kitControl:LoopPoint", "control:NumericWritable"},
        "min_loop_points": 5,
        "links": [
            ("cv", "out", "LoopPoint_Pybog_IC", "controlledVariable"),
            ("LoopPoint_Pybog_IC", "out", "out_pybog_integral", "in16"),
            ("cv", "out", "LoopPoint_Unit_IC", "controlledVariable"),
            ("sp", "out", "LoopPoint_Unit_IC", "setpoint"),
            ("cv", "out", "LoopPoint_Pybog_Reverse", "controlledVariable"),
            ("sp", "out", "LoopPoint_Pybog_Reverse", "setpoint"),
            ("LoopPoint_Pybog_Reverse", "out", "out_pybog_reverse", "in16"),
            # The reverse reference is a Direct loop with its inputs exchanged.
            ("cv", "out", "LoopPoint_Swapped_Ref", "setpoint"),
            ("sp", "out", "LoopPoint_Swapped_Ref", "controlledVariable"),
            ("LoopPoint_Swapped_Ref", "out", "out_swapped_ref", "in16"),
            ("LoopPoint_Pybog_Limit", "out", "out_pybog_limit", "in16"),
        ],
        "properties": [
            ("LoopPoint_Pybog_IC", "proportionalConstant", "1.0"),
            ("LoopPoint_Pybog_IC", "integralConstant", "1.0"),
            ("LoopPoint_Pybog_IC", "loopAction", None),
            ("LoopPoint_Pybog_IC", "maximumOutput", "100.0"),
            ("LoopPoint_Unit_IC", "proportionalConstant", "1.0"),
            ("LoopPoint_Unit_IC", "integralConstant", "1.0"),
            ("LoopPoint_Unit_IC", "loopAction", None),
            ("LoopPoint_Pybog_Reverse", "integralConstant", "1.0"),
            ("LoopPoint_Pybog_Reverse", "loopAction", "reverse"),
            ("LoopPoint_Swapped_Ref", "integralConstant", "1.0"),
            ("LoopPoint_Swapped_Ref", "loopAction", None),
            ("LoopPoint_Pybog_Limit", "minimumOutput", "0.0"),
            ("LoopPoint_Pybog_Limit", "maximumOutput", "1.0"),
        ],
    },
    "pid_reset.bog": {
        "types": {"kitControl:LoopPoint", "control:BooleanWritable"},
        "action_slots": [("LoopPoint", "resetIntegral")],
        "links": [("reset_int", "out", "LoopPoint", "resetIntegral")],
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
        "links": [("LeadLag_RelTime_Probe", "outA", "leadlag_out_a", "in16")],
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
    "station_checks_all.bog": {
        "types": {"kitControl:LoopPoint", "kitControl:BooleanSelect"},
        "min_subfolders": len(BOG_NAMES),
    },
}


def _component_index(xml: str) -> dict[str, str]:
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
    for el in root.iter("p"):
        if el.attrib.get("n") == name:
            return el
    return None


def _component_handles(root) -> dict[str, str]:
    out: dict[str, str] = {}
    for el in root.iter("p"):
        h = el.attrib.get("h")
        name = el.attrib.get("n")
        if h and name:
            out[name] = h
    return out


def _all_handles(root) -> list[str]:
    return [
        el.attrib["h"]
        for el in root.iter("p")
        if el.attrib.get("h")
    ]


def _link_exists(root, src: str, src_slot: str, tgt: str, tgt_slot: str) -> bool:
    idx = _component_handles(root)
    tgt_el = _find_component(root, tgt)
    if tgt_el is None:
        return False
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


@pytest.fixture(scope="module")
def generated_bogs(tmp_path_factory) -> Path:
    out = tmp_path_factory.mktemp("station_bogs")
    subprocess.run(
        [sys.executable, str(REPO_ROOT / "examples" / "station_checks" / "build_station_checks.py"), "-o", str(out)],
        check=True,
        cwd=REPO_ROOT,
    )
    return out


@pytest.mark.parametrize("bog_file", sorted(EXPECTED.keys()))
def test_station_check_bog(generated_bogs: Path, bog_file: str) -> None:
    path = generated_bogs / bog_file
    assert path.is_file(), f"missing {path}"

    report = inspect_bog_archive(path)
    assert report.ok, report.errors

    spec = EXPECTED[bog_file]
    root = ET.fromstring(read_bog_xml(path))

    comp_types = _component_index(ET.tostring(root, encoding="unicode"))
    types = set(comp_types.values())
    for required in spec.get("types", set()):
        assert required in types, f"{bog_file}: missing type {required}"

    if "min_loop_points" in spec:
        count = sum(1 for t in comp_types.values() if t == "kitControl:LoopPoint")
        assert count >= spec["min_loop_points"]

    if "min_subfolders" in spec:
        folders = [el.attrib.get("n") for el in root.iter("p") if el.attrib.get("t") == "b:Folder"]
        for root_name in ROOT_FOLDER_BY_NAME.values():
            assert root_name in folders, f"{bog_file}: missing folder {root_name}"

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


def test_pack_handles_disjoint_across_individual_bogs(generated_bogs: Path) -> None:
    seen: set[int] = set()
    for name in BOG_NAMES:
        path = generated_bogs / f"{name}.bog"
        root = ET.fromstring(read_bog_xml(path))
        base = HANDLE_BASE_BY_NAME[name]
        for h in _all_handles(root):
            hid = int(h, 16)
            assert hid > base, f"{name}: handle {h} not above base {base:#x}"
            assert hid < base + HANDLE_STRIDE, f"{name}: handle {h} outside stride"
            assert hid not in seen, f"handle {h} reused across pack files"
            seen.add(hid)


def test_combined_bog_handles_unique(generated_bogs: Path) -> None:
    path = generated_bogs / "station_checks_all.bog"
    root = ET.fromstring(read_bog_xml(path))
    handles = _all_handles(root)
    assert len(handles) == len(set(handles))


def test_committed_bogs_match_generator(generated_bogs: Path) -> None:
    """The committed pack is what the generator writes today (compared by ``file.xml``)."""
    if not BOG_DIR.is_dir():
        pytest.skip("committed bogs/ not present")
    committed = sorted(p.name for p in BOG_DIR.glob("*.bog"))
    assert committed == sorted(p.name for p in generated_bogs.glob("*.bog"))
    for name in committed:
        assert read_bog_xml(BOG_DIR / name) == read_bog_xml(generated_bogs / name), (
            f"{name} is stale; run examples/station_checks/build_station_checks.py"
        )
