"""LoopPoint resetIntegral action slot support."""

from __future__ import annotations

import xml.etree.ElementTree as ET
import zipfile

import pytest

from bog_builder import BogFolderBuilder
from bog_builder.bog_inspect import inspect_bog_archive


def test_loop_point_reset_integral_action_link(tmp_path) -> None:
    builder = BogFolderBuilder("ResetIntegralLink", debug=False)
    builder.add_numeric_writable("cv", default_value=31.42)
    builder.add_numeric_writable("sp", default_value=15.0)
    builder.add_boolean_writable("reset_int", default_value=False)
    builder.add_loop_point(
        "LoopPoint",
        properties={
            "controlledVariable": {"value": 31.42},
            "setpoint": {"value": 15.0},
            "proportionalConstant": {"value": 1.0},
            "integralConstant": {"value": 0.1},
            "loopEnable": {"value": True},
        },
        actions={"resetIntegral": {}},
    )
    builder.add_link("cv", "out", "LoopPoint", "controlledVariable")
    builder.add_link("sp", "out", "LoopPoint", "setpoint")
    builder.add_link("reset_int", "out", "LoopPoint", "resetIntegral")

    out_path = tmp_path / "pid_reset_shape.bog"
    builder.save(str(out_path))

    with zipfile.ZipFile(out_path) as zf:
        root = ET.fromstring(zf.read("file.xml"))

    loop = root.find(".//p[@n='LoopPoint']")
    assert loop is not None
    action = loop.find("./a[@n='resetIntegral']")
    assert action is not None
    assert action.attrib.get("f") == "L"

    links = [
        c for c in loop if c.tag == "p" and c.attrib.get("t") in ("b:Link", "b:ConversionLink")
    ]
    reset_links = [
        lk
        for lk in links
        if any(
            ch.attrib.get("n") == "targetSlotName" and ch.attrib.get("v") == "resetIntegral"
            for ch in lk
        )
    ]
    assert reset_links

    report = inspect_bog_archive(out_path)
    assert report.ok, report.errors


def test_loop_point_reset_slot_rejected() -> None:
    builder = BogFolderBuilder("BadReset", debug=False)
    builder.add_boolean_writable("reset_int")
    builder.add_loop_point("LoopPoint")
    with pytest.raises(ValueError, match="resetIntegral"):
        builder.add_link("reset_int", "out", "LoopPoint", "reset")