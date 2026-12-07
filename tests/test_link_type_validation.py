"""Strict link data-type validation on BogFolderBuilder.add_link."""

from __future__ import annotations

import pytest

from bog_builder import BogFolderBuilder


def _strict() -> BogFolderBuilder:
    return BogFolderBuilder("T", debug=False, strict_link_validation=True)


def test_boolean_source_into_loop_point_numeric_slot_rejected() -> None:
    builder = _strict()
    builder.add_boolean_writable("bad_cv", default_value=True)
    builder.add_loop_point("LoopPoint", properties={"loopEnable": {"value": True}})
    with pytest.raises(TypeError, match="StatusBoolean.*StatusNumeric"):
        builder.add_link("bad_cv", "out", "LoopPoint", "controlledVariable")


def test_boolean_source_into_loop_point_setpoint_rejected() -> None:
    builder = _strict()
    builder.add_boolean_writable("bad_sp", default_value=False)
    builder.add_loop_point("LoopPoint", properties={"loopEnable": {"value": True}})
    with pytest.raises(TypeError, match="StatusBoolean.*StatusNumeric"):
        builder.add_link("bad_sp", "out", "LoopPoint", "setpoint")


def test_numeric_source_into_boolean_writable_priority_rejected() -> None:
    builder = _strict()
    builder.add_numeric_writable("num", default_value=1.0)
    builder.add_boolean_writable("bool_out")
    with pytest.raises(TypeError, match="StatusNumeric.*StatusBoolean"):
        builder.add_link("num", "out", "bool_out", "in16")


def test_numeric_cv_sp_to_loop_point_accepts() -> None:
    builder = _strict()
    builder.add_numeric_writable("cv", default_value=10.0)
    builder.add_numeric_writable("sp", default_value=15.0)
    builder.add_loop_point("LoopPoint", properties={"loopEnable": {"value": True}})
    builder.add_link("cv", "out", "LoopPoint", "controlledVariable")
    builder.add_link("sp", "out", "LoopPoint", "setpoint")
    assert len(builder._links) == 2


def test_loop_point_reset_data_slot_rejected() -> None:
    builder = _strict()
    builder.add_boolean_writable("reset_int")
    builder.add_loop_point("LoopPoint", actions={"resetIntegral": {}})
    with pytest.raises(ValueError, match="resetIntegral"):
        builder.add_link("reset_int", "out", "LoopPoint", "reset")


def test_loop_point_reset_integral_action_accepts() -> None:
    builder = _strict()
    builder.add_boolean_writable("reset_int", default_value=False)
    builder.add_loop_point("LoopPoint", actions={"resetIntegral": {}})
    builder.add_link("reset_int", "out", "LoopPoint", "resetIntegral")
    assert builder._links[-1]["target_slot"] == "resetIntegral"


def test_leadlag_nonexistent_output_slot_rejected() -> None:
    builder = _strict()
    builder.add_lead_lag_runtime("LeadLag", properties={"numberOutputs": 4})
    builder.add_boolean_writable("out")
    with pytest.raises(ValueError, match="outZ"):
        builder.add_link("LeadLag", "outZ", "out", "in16")


def test_leadlag_outa_accepts() -> None:
    builder = _strict()
    builder.add_lead_lag_runtime("LeadLag", properties={"numberOutputs": 4})
    builder.add_boolean_writable("out")
    builder.add_link("LeadLag", "outA", "out", "in16")


def test_numeric_select_select_accepts() -> None:
    builder = _strict()
    builder.add_numeric_writable("sel", default_value=1.0)
    builder.add_numeric_writable("in_a", default_value=1.0)
    builder.add_numeric_select("MySelect")
    builder.add_link("in_a", "out", "MySelect", "inA")
    builder.add_link("sel", "out", "MySelect", "select")


def test_boolean_select_inb_accepts_with_select_converter() -> None:
    builder = _strict()
    builder.add_boolean_writable("in_b", default_value=True)
    builder.add_numeric_writable("select_value", default_value=2.0)
    builder.add_boolean_select("Bool_Select", number_values=3)
    builder.add_link("in_b", "out", "Bool_Select", "inB")
    builder.add_link(
        "select_value",
        "out",
        "Bool_Select",
        "select",
        converter_type="conv:StatusNumericToStatusEnum",
    )


def test_counter_clear_action_accepts() -> None:
    builder = _strict()
    builder.add_boolean_writable("Reset")
    builder.add_counter("Ctr")
    builder.add_link("Reset", "out", "Ctr", "clear")
    assert builder._links[-1]["target_slot"] == "clear"


def test_handle_base_assigns_disjoint_namespace() -> None:
    low = BogFolderBuilder("Low", debug=False, handle_base=0)
    high = BogFolderBuilder("High", debug=False, handle_base=0x1000)
    low.add_boolean_writable("a", default_value=False)
    high.add_boolean_writable("b", default_value=False)
    assert low._handle_map["a"] == "1"
    assert high._handle_map["b"] == "1001"