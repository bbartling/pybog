"""Regression tests for bug fixes in this refactor."""

from __future__ import annotations

import pytest

from bog_builder import BogFolderBuilder
from bog_builder.type_maps import resolve_link_conversion


def test_type_error_message_is_a_string_not_tuple() -> None:
    with pytest.raises(TypeError) as exc:
        resolve_link_conversion("StatusNumeric", "StatusBoolean")
    assert isinstance(exc.value.args[0], str)
    assert "No automatic converter" in str(exc.value)


def test_counter_clear_action_accepts_boolean_link() -> None:
    builder = BogFolderBuilder("CounterReset", debug=False)
    builder.add_boolean_writable("Reset")
    builder.add_counter("Ctr")
    builder.add_link("Reset", "out", "Ctr", "clear")
    assert builder._links[-1]["target_slot"] == "clear"


def test_counter_reset_slot_rejected() -> None:
    builder = BogFolderBuilder("CounterReset", debug=False)
    builder.add_boolean_writable("Reset")
    builder.add_counter("Ctr")
    with pytest.raises(ValueError, match="reset"):
        builder.add_link("Reset", "out", "Ctr", "reset")


def test_multivibrator_period_wrong_case_rejected() -> None:
    builder = BogFolderBuilder("MV", debug=False)
    builder.add_numeric_writable("Ms", 1000.0)
    builder.add_multi_vibrator("Osc")
    with pytest.raises(ValueError, match="period"):
        builder.add_link("Ms", "out", "Osc", "Period")


def test_multivibrator_period_slot_name_is_lowercase() -> None:
    builder = BogFolderBuilder("MV", debug=False)
    builder.add_numeric_writable("Ms", 1000.0)
    builder.add_multi_vibrator("Osc")
    builder.add_link("Ms", "out", "Osc", "period")
    assert builder._links[-1]["converter_type"] == "conv:StatusNumericToRelTime"