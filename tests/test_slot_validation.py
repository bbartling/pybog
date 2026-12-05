"""Build-time validation of kitControl slot names."""

from __future__ import annotations

import pytest

from bog_builder import BogFolderBuilder
from bog_builder.type_maps import COMPONENT_SLOT_MAP, link_target_slots


@pytest.mark.parametrize("component_type", sorted(COMPONENT_SLOT_MAP))
def test_catalog_has_inputs_or_outputs(component_type: str) -> None:
    info = COMPONENT_SLOT_MAP[component_type]
    assert info.get("inputs") or info.get("outputs") or info.get("actions")


def test_counter_reset_rejected_at_build_time() -> None:
    b = BogFolderBuilder("T")
    b.add_boolean_writable("R")
    b.add_counter("C")
    with pytest.raises(ValueError, match="clear"):
        b.add_link("R", "out", "C", "reset")


def test_multivibrator_period_case_sensitive() -> None:
    b = BogFolderBuilder("T")
    b.add_numeric_writable("N", 1.0)
    b.add_multi_vibrator("M")
    with pytest.raises(ValueError, match="period"):
        b.add_link("N", "out", "M", "Period")


def test_counter_clear_in_target_slots() -> None:
    allowed = link_target_slots("kitControl:Counter")
    assert "clear" in allowed
    assert "reset" not in allowed