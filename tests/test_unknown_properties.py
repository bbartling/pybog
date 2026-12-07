"""Issue #74: one link validator, and no property left out of an archive silently."""

from __future__ import annotations

import logging
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import pytest

from bog_builder import BogFolderBuilder, LinkDefinition
from bog_builder.builder import _WRITTEN_PROPERTIES

LOOP_PROPERTIES = {
    "loopEnable": True,
    "controlledVariable": 70.0,
    "setpoint": 72.0,
    "loopAction": "reverse",
    "proportionalConstant": 2.0,
    "integralConstant": 0.5,
    "derivativeConstant": 0.1,
    "minimumOutput": 0.0,
    "maximumOutput": 1.0,
}


def _component_xml(builder: BogFolderBuilder, tmp_path: Path, name: str) -> ET.Element:
    out = tmp_path / "out.bog"
    builder.save(str(out))
    with zipfile.ZipFile(out) as zf:
        root = ET.fromstring(zf.read("file.xml"))
    found = [el for el in root.iter("p") if el.get("n") == name and el.get("t")]
    assert len(found) == 1, f"{name!r} not found once in the archive"
    return found[0]


def _two_points() -> BogFolderBuilder:
    builder = BogFolderBuilder("Links")
    builder.add_numeric_writable("Src", default_value=1.0)
    builder.add_numeric_writable("Dst", default_value=0.0)
    return builder


# --------------------------------------------------------------------------
# add_link applies LinkDefinition
# --------------------------------------------------------------------------


def test_add_link_builds_a_link_definition(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[LinkDefinition] = []

    class Recording(LinkDefinition):
        def model_post_init(self, _context) -> None:
            seen.append(self)

    monkeypatch.setattr("bog_builder.builder.LinkDefinition", Recording)
    builder = _two_points()
    builder.add_link("Src", "out", "Dst", "in16")

    assert [(d.source_name, d.source_slot, d.target_name, d.target_slot) for d in seen] == [
        ("Src", "out", "Dst", "in16")
    ]


@pytest.mark.parametrize(
    ("args", "field"),
    [
        (("", "out", "Dst", "in16"), "source_name"),
        (("Src", "   ", "Dst", "in16"), "source_slot"),
        (("Src", "out", "", "in16"), "target_name"),
        (("Src", "out", "Dst", ""), "target_slot"),
        (("Src", "out", "Dst", None), "target_slot"),
    ],
)
def test_add_link_refuses_what_link_definition_refuses(args, field) -> None:
    builder = _two_points()
    with pytest.raises(ValueError, match=field):
        builder.add_link(*args)
    assert builder._links == []


def test_add_link_refuses_a_slot_linked_to_itself() -> None:
    builder = _two_points()
    with pytest.raises(ValueError, match="identical"):
        builder.add_link("Src", "out", "Src", "out")
    assert builder._links == []


def test_add_link_stores_the_names_link_definition_returns() -> None:
    builder = _two_points()
    builder.add_link(" Src", "out ", "Dst ", " in16")
    link = builder._links[-1]
    assert (link["source_name"], link["source_slot"]) == ("Src", "out")
    assert (link["target_name"], link["target_slot"]) == ("Dst", "in16")


def test_link_definition_and_add_link_agree() -> None:
    """Anything the standalone model accepts gets past the same step of add_link."""
    definition = LinkDefinition(
        source_name="Src", source_slot="out", target_name="Dst", target_slot="in16"
    )
    builder = _two_points()
    builder.add_link(
        definition.source_name,
        definition.source_slot,
        definition.target_name,
        definition.target_slot,
    )
    assert len(builder._links) == 1


# --------------------------------------------------------------------------
# LoopPoint: an unknown property is refused
# --------------------------------------------------------------------------


def test_loop_point_accepts_every_property_it_writes(tmp_path: Path) -> None:
    builder = BogFolderBuilder("Loop")
    builder.add_loop_point("Pid", properties=dict(LOOP_PROPERTIES))
    element = _component_xml(builder, tmp_path, "Pid")
    written = {child.get("n") for child in element.findall("p")}
    assert set(LOOP_PROPERTIES) <= written


def test_loop_point_property_names_are_unchanged() -> None:
    """The names follow the kitControl guide; a rename needs a station check first."""
    assert _WRITTEN_PROPERTIES["kitControl:LoopPoint"] == frozenset(LOOP_PROPERTIES)


@pytest.mark.parametrize(
    "unknown",
    ["bias", "rampTime", "disableAction", "tuningFacets", "outputFacets", "executeTime"],
)
def test_loop_point_refuses_a_property_it_does_not_write(unknown: str) -> None:
    builder = BogFolderBuilder("Loop")
    with pytest.raises(ValueError) as excinfo:
        builder.add_loop_point("Pid", properties={"setpoint": 72.0, unknown: 1})
    message = str(excinfo.value)
    assert repr(unknown) in message
    assert "'Pid'" in message
    assert "maximumOutput" in message, "the message lists what is supported"
    assert "Pid" not in builder._components


def test_loop_point_refusal_names_every_unknown_key() -> None:
    builder = BogFolderBuilder("Loop")
    with pytest.raises(ValueError) as excinfo:
        builder.add_loop_point("Pid", properties={"bias": 50.0, "rampTime": 10})
    assert "'bias'" in str(excinfo.value)
    assert "'rampTime'" in str(excinfo.value)


@pytest.mark.parametrize(
    ("typo", "meant"),
    [
        ("LoopAction", "loopAction"),
        ("minimumoutput", "minimumOutput"),
        ("MaximumOutput", "maximumOutput"),
        ("setPoint", "setpoint"),
    ],
)
def test_loop_point_refusal_suggests_the_name_meant(typo: str, meant: str) -> None:
    builder = BogFolderBuilder("Loop")
    with pytest.raises(ValueError, match=f"Did you mean '{meant}' for '{typo}'"):
        builder.add_loop_point("Pid", properties={typo: 1})


def test_loop_point_refused_however_the_component_is_registered() -> None:
    builder = BogFolderBuilder("Loop")
    with pytest.raises(ValueError, match="'bias'"):
        builder._add_component("kitControl:LoopPoint", "Pid", properties={"bias": 50.0})


def test_writer_refuses_a_loop_point_property_set_after_add(tmp_path: Path) -> None:
    builder = BogFolderBuilder("Loop")
    builder.add_loop_point("Pid", properties={"setpoint": 72.0})
    builder._components["Pid"]["properties"]["bias"] = 50.0
    out = tmp_path / "out.bog"
    with pytest.raises(ValueError, match="'bias'"):
        builder.save(str(out))


# --------------------------------------------------------------------------
# Other fixed-format types: an unwritten property is reported
# --------------------------------------------------------------------------


#: Properties the component model requires before a component of the type is accepted.
_REQUIRED = {
    "control:EnumWritable": {"facets": "range=E:{off=0,on=1}", "fallback": {"value": "1"}},
    "kitControl:EnumConst": {"facets": "range=E:{off=0,on=1}", "value": "1@{off=0,on=1}"},
}


def _add(builder: BogFolderBuilder, comp_type: str, name: str, properties: dict) -> None:
    builder._add_component(
        comp_type, name, properties={**_REQUIRED.get(comp_type, {}), **properties}
    )


@pytest.mark.parametrize("comp_type", sorted(set(_WRITTEN_PROPERTIES) - {"kitControl:LoopPoint"}))
def test_unwritten_property_is_reported_and_is_not_in_the_archive(
    comp_type: str, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    builder = BogFolderBuilder("Report")
    with caplog.at_level(logging.WARNING, logger="bog_builder.builder"):
        _add(builder, comp_type, "Block", {"notASlot": 5})
    warnings = [r for r in caplog.records if r.levelno == logging.WARNING]
    assert len(warnings) == 1, [r.getMessage() for r in warnings]
    message = warnings[0].getMessage()
    assert "'notASlot'" in message and "'Block'" in message and comp_type in message
    assert warnings[0].name == "bog_builder.builder"

    element = _component_xml(builder, tmp_path, "Block")
    assert "notASlot" not in {el.get("n") for el in element.iter()}, (
        "the table says this branch does not write the property"
    )


@pytest.mark.parametrize(
    ("comp_type", "properties"),
    [
        ("control:NumericWritable", {"defaultValue": 1.0, "facets": "units=u:percent;%;;;"}),
        ("control:BooleanWritable", {"fallback": {"value": "true"}}),
        ("control:StringWritable", {"defaultValue": "x"}),
        ("kitControl:NumericConst", {"value": 3.0}),
        ("kitControl:BooleanConst", {"value": True}),
        ("kitControl:BooleanDelay", {"onDelay": "5000", "offDelay": "0"}),
        ("kitControl:MultiVibrator", {"period": "10000"}),
        ("kitControl:NumericDelay", {"maxStepSize": 1.0, "updateTime": "1000"}),
        ("kitControl:OneShot", {"time": "5000"}),
        ("kitControl:Counter", {"countIncrement": 1.0, "initialValue": 0.0, "outValue": 0.0}),
        ("kitControl:Reset", {"inputLowLimit": 0.0, "outputHighLimit": 10.0}),
        ("kitControl:Add", {"anything": 1}),
        ("kitControl:Tstat", {"diff": 2.0}),
    ],
)
def test_written_properties_are_not_reported(
    comp_type: str, properties: dict, caplog: pytest.LogCaptureFixture
) -> None:
    builder = BogFolderBuilder("Report")
    with caplog.at_level(logging.WARNING, logger="bog_builder.builder"):
        _add(builder, comp_type, "Block", properties)
    assert [r.getMessage() for r in caplog.records if "would not be written" in r.getMessage()] == []


@pytest.mark.parametrize(
    ("comp_type", "properties"),
    [
        ("control:NumericWritable", {"defaultValue": 1.5, "facets": "units=u:percent;%;;;"}),
        ("control:EnumWritable", {"facets": "range=E:{off=0,on=1}", "fallback": {"value": "1"}}),
        ("kitControl:EnumConst", {"index": 1}),
        ("kitControl:BooleanDelay", {"onDelay": "5000", "offDelay": "7000"}),
        ("kitControl:MultiVibrator", {"period": "12345"}),
        ("kitControl:NumericDelay", {"maxStepSize": 1.25, "updateTime": "1500"}),
        ("kitControl:OneShot", {"time": "5500"}),
        ("kitControl:Counter", {"countIncrement": 2.5, "initialValue": 3.5}),
        (
            "kitControl:Reset",
            {
                "inA": 1.5,
                "inputLowLimit": 2.5,
                "inputHighLimit": 3.5,
                "outputLowLimit": 4.5,
                "outputHighLimit": 5.5,
            },
        ),
    ],
)
def test_table_entries_reach_the_archive(comp_type: str, properties: dict, tmp_path: Path) -> None:
    """Each name the table calls written does appear in the saved component."""
    builder = BogFolderBuilder("Report")
    _add(builder, comp_type, "Block", properties)
    element = _component_xml(builder, tmp_path, "Block")
    names = {el.get("n") for el in element.iter()}
    aliases = {"defaultValue": "fallback", "index": "out"}
    for key in properties:
        assert aliases.get(key, key) in names, f"{key} is not in the archive for {comp_type}"
