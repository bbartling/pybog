"""Strict link data-type validation on BogFolderBuilder.add_link."""

from __future__ import annotations

import pytest

from bog_builder import BogFolderBuilder


def test_boolean_source_into_loop_point_numeric_slot_rejected() -> None:
    builder = BogFolderBuilder("PIDTypeCheck", debug=False, strict_link_validation=True)
    builder.add_boolean_writable("bad_cv", default_value=True)
    builder.add_loop_point("LoopPoint", properties={"loopEnable": {"value": True}})
    with pytest.raises(TypeError, match="StatusBoolean.*StatusNumeric"):
        builder.add_link("bad_cv", "out", "LoopPoint", "controlledVariable")


def test_numeric_source_into_boolean_writable_priority_rejected() -> None:
    builder = BogFolderBuilder("BoolInTypeCheck", debug=False, strict_link_validation=True)
    builder.add_numeric_writable("num", default_value=1.0)
    builder.add_boolean_writable("bool_out")
    with pytest.raises(TypeError, match="StatusNumeric.*StatusBoolean"):
        builder.add_link("num", "out", "bool_out", "in16")


def test_handle_base_assigns_disjoint_namespace() -> None:
    low = BogFolderBuilder("Low", debug=False, handle_base=0)
    high = BogFolderBuilder("High", debug=False, handle_base=0x1000)
    low.add_boolean_writable("a", default_value=False)
    high.add_boolean_writable("b", default_value=False)
    assert low._handle_map["a"] == "1"
    assert high._handle_map["b"] == "1001"