"""Tests for AbsValue, Modulus, and Power kitControl wrappers."""

from __future__ import annotations

from pathlib import Path

from bog_builder import BogFolderBuilder
from bog_builder.bog_inspect import assert_valid_bog
from bog_builder.type_maps import (
    COMPONENT_OUTPUT_TYPE,
    COMPONENT_SLOT_MAP,
    expected_slot_type,
)

_MATH = (
    ("kitControl:AbsValue", ["inA"]),
    ("kitControl:Modulus", ["inA", "inB"]),
    ("kitControl:Power", ["inA", "inB"]),
)


def test_abs_value_modulus_power_slot_types() -> None:
    for typ, inputs in _MATH:
        assert COMPONENT_OUTPUT_TYPE[typ] == "StatusNumeric"
        assert COMPONENT_SLOT_MAP[typ]["inputs"] == inputs
        assert COMPONENT_SLOT_MAP[typ]["outputs"] == ["out"]
        for slot in inputs:
            assert expected_slot_type(typ, slot) == "StatusNumeric"
        assert expected_slot_type(typ, "out") == "StatusNumeric"
    assert expected_slot_type("kitControl:AbsValue", "inB") is None


def test_abs_value_modulus_power_wrappers_and_links(tmp_path: Path) -> None:
    builder = BogFolderBuilder("AbsModulusPower", debug=False)
    builder.add_numeric_writable("A", default_value=-8.0)
    builder.add_numeric_writable("B", default_value=3.0)
    builder.add_numeric_writable("AbsOut")
    builder.add_numeric_writable("ModOut")
    builder.add_numeric_writable("PowOut")
    builder.add_abs_value("Abs")
    builder.add_modulus("Mod")
    builder.add_power("Pow")

    assert builder._components["Abs"]["type"] == "kitControl:AbsValue"
    assert builder._components["Mod"]["type"] == "kitControl:Modulus"
    assert builder._components["Pow"]["type"] == "kitControl:Power"

    builder.add_link("A", "out", "Abs", "inA")
    builder.add_link("A", "out", "Mod", "inA")
    builder.add_link("B", "out", "Mod", "inB")
    builder.add_link("A", "out", "Pow", "inA")
    builder.add_link("B", "out", "Pow", "inB")
    builder.add_link("Abs", "out", "AbsOut", "in16")
    builder.add_link("Mod", "out", "ModOut", "in16")
    builder.add_link("Pow", "out", "PowOut", "in16")

    out_path = tmp_path / "abs_modulus_power.bog"
    builder.save(str(out_path))
    assert_valid_bog(out_path)
