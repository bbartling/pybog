"""Tests for the minimal CDL-JSON importer."""

from __future__ import annotations

import xml.etree.ElementTree as ET

import pytest

from bog_builder.bog_inspect import assert_valid_bog, read_bog_xml
from bog_builder.cdl import MappingKind, import_cdl_json, lookup_cdl_mapping

CDL = "Buildings.Controls.OBC.CDL."


def _doc(*blocks: dict) -> dict:
    return {"name": "T", "inputs": [], "outputs": [], "blocks": list(blocks), "connections": []}


def _props(builder, name: str) -> dict:
    return builder._components[name]["properties"]


def test_exact_mapping_lookup() -> None:
    mapping = lookup_cdl_mapping("Buildings.Controls.OBC.CDL.Reals.Greater")
    assert mapping is not None
    assert mapping.kind == MappingKind.EXACT
    assert mapping.kitcontrol_type == "kitControl:GreaterThan"


def test_import_builds_bog(tmp_path) -> None:
    doc = {
        "name": "T",
        "inputs": [{"name": "u", "type": "real"}],
        "outputs": [{"name": "y", "type": "boolean"}],
        "blocks": [
            {"id": "k", "class": "Buildings.Controls.OBC.CDL.Reals.Sources.Constant", "parameters": {"k": 1.0}},
            {"id": "gt", "class": "Buildings.Controls.OBC.CDL.Reals.Greater"},
        ],
        "connections": [
            {"from": "u", "to": "gt.u1"},
            {"from": "k", "to": "gt.u2"},
            {"from": "gt", "to": "y"},
        ],
    }
    builder = import_cdl_json(doc)
    out = tmp_path / "t.bog"
    builder.save(str(out))
    assert_valid_bog(out)


def test_boolean_to_real_uses_the_cdl_parameter_names() -> None:
    builder = import_cdl_json(
        _doc(
            {
                "id": "b",
                "class": CDL + "Conversions.BooleanToReal",
                "parameters": {"realTrue": 0.5, "realFalse": 0.1},
            }
        ),
        dev_note=False,
    )
    assert _props(builder, "b__true")["value"] == 0.5
    assert _props(builder, "b__false")["value"] == 0.1


def test_boolean_to_integer_keeps_its_values() -> None:
    builder = import_cdl_json(
        _doc(
            {
                "id": "b",
                "class": CDL + "Conversions.BooleanToInteger",
                "parameters": {"integerTrue": 3, "integerFalse": 2},
            }
        ),
        dev_note=False,
    )
    assert _props(builder, "b__true")["value"] == 3.0
    assert _props(builder, "b__false")["value"] == 2.0


def test_pre_is_a_boolean_delay_without_delays(tmp_path) -> None:
    builder = import_cdl_json(_doc({"id": "pre", "class": CDL + "Logical.Pre"}), dev_note=False)
    out = tmp_path / "pre.bog"
    builder.save(str(out))
    block = ET.fromstring(read_bog_xml(out)).find(".//p[@n='pre']")
    assert block.attrib["t"] == "kitControl:BooleanDelay"
    delays = {c.attrib["n"]: c.attrib["v"] for c in block if c.attrib.get("n", "").endswith("Delay")}
    assert delays == {"onDelay": "0", "offDelay": "0"}


@pytest.mark.parametrize(
    ("parameters", "proportional", "integral"),
    [({}, 1.0, 120.0), ({"k": 2.0, "Ti": 4.0}, 2.0, 15.0), ({"Ti": 4.0}, 1.0, 15.0)],
)
def test_pid_without_k_or_ti_uses_the_cdl_defaults(parameters, proportional, integral) -> None:
    """``integralConstant`` is 60 / Ti repeats per minute; see ``test_pid_lowering.py``."""
    builder = import_cdl_json(
        _doc({"id": "pid", "class": CDL + "Reals.PID", "parameters": parameters}), dev_note=False
    )
    assert _props(builder, "pid") == {
        "proportionalConstant": proportional,
        "integralConstant": integral,
        "loopAction": "reverse",
        "minimumOutput": 0.0,
        "maximumOutput": 1.0,
    }


@pytest.mark.parametrize("cdl_class", ["Reals.Sources.Constant", "Integers.Sources.Constant"])
def test_constant_with_unresolved_k_is_refused(cdl_class: str) -> None:
    doc = _doc({"id": "con", "class": CDL + cdl_class, "parameters": {"k": "staPreMul"}})
    with pytest.raises(ValueError, match=r"Block 'con' \(.*Constant\): .*'staPreMul'.*parameters="):
        import_cdl_json(doc)


def test_logical_constant_given_as_text() -> None:
    builder = import_cdl_json(
        _doc({"id": "con", "class": CDL + "Logical.Sources.Constant", "parameters": {"k": "false"}}),
        dev_note=False,
    )
    assert _props(builder, "con")["value"] is False


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("true", True), ("True", True), ("1", True), ("yes", True), (True, True), (1, True),
        ("false", False), (" FALSE ", False), ("0", False), ("no", False), (False, False), (0, False),
    ],
)  # fmt: skip
def test_logical_constant_accepts_boolean_literals(raw: object, expected: bool) -> None:
    doc = _doc({"id": "con", "class": CDL + "Logical.Sources.Constant", "parameters": {"k": raw}})
    assert _props(import_cdl_json(doc, dev_note=False), "con")["value"] is expected


@pytest.mark.parametrize("raw", ["enabled", "not have_winSen", "", 2, None])
def test_unresolved_logical_constant_is_refused(raw: object) -> None:
    doc = _doc({"id": "con", "class": CDL + "Logical.Sources.Constant", "parameters": {"k": raw}})
    with pytest.raises(ValueError, match=r"Block 'con' \(.*Logical\.Sources\.Constant\): ") as info:
        import_cdl_json(doc)
    assert f"not a Boolean value: {raw!r}" in str(info.value)
    assert "must be true or false here" in str(info.value)


def test_unresolved_boolean_parameter_of_a_composite_block_is_refused() -> None:
    doc = _doc(
        {
            "id": "hys",
            "class": CDL + "Reals.Hysteresis",
            "parameters": {"uLow": 0.0, "uHigh": 1.0, "pre_y_start": "startOn"},
        }
    )
    with pytest.raises(ValueError, match=r"Block 'hys' \(.*Reals\.Hysteresis\): not a Boolean value: 'startOn'"):
        import_cdl_json(doc)


def test_limit_slew_rate_enable_given_as_text() -> None:
    def enable(raw: object) -> bool:
        doc = _doc({"id": "ram", "class": CDL + "Reals.LimitSlewRate", "parameters": {"enable": raw}})
        return import_cdl_json(doc, dev_note=False)._sim_properties["ram"]["enable"]

    assert enable("false") is False
    assert enable("true") is True
    with pytest.raises(ValueError, match=r"Block 'ram' \(.*LimitSlewRate\): not a Boolean value: 'use_ram'"):
        enable("use_ram")


def test_boolean_input_default_given_as_text() -> None:
    def default(raw: object) -> bool:
        doc = _doc()
        doc["inputs"] = [{"name": "uOcc", "type": "boolean", "default": raw}]
        return _props(import_cdl_json(doc, dev_note=False), "uOcc")["fallback"]["value"] == "true"

    assert default("false") is False
    assert default(True) is True
    with pytest.raises(ValueError, match=r"Input 'uOcc' default: not a Boolean value: 'occDefault'"):
        default("occDefault")


def test_lowering_error_names_the_block() -> None:
    doc = _doc(
        {
            "id": "cloDam",
            "class": CDL + "Reals.Hysteresis",
            "parameters": {"uLow": "0.5*damPosHys", "uHigh": 1.0},
        }
    )
    with pytest.raises(ValueError, match=r"Block 'cloDam' \(.*Reals\.Hysteresis\): .*damPosHys"):
        import_cdl_json(doc)


def test_composite_class_is_reported_as_not_flattened() -> None:
    doc = _doc({"id": "ecoCon", "class": "Buildings.Controls.OBC.ASHRAE.G36.AHUs.SingleZone.VAV.Economizers.Controller"})
    with pytest.raises(ValueError, match="composite sequence.*bog_builder.cdl.flatten"):
        import_cdl_json(doc)
