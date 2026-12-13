"""CDL PID to ``kitControl:LoopPoint``: gain units, loop action and output limits.

The conversion follows the kitControl guide's formula
``Output = KP x (ES + KI x ErrorSum)``, KI in repeats per minute, and an owner
station check of ``examples/station_checks`` ``pid_scaling`` (see its README).
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from bog_builder import BogFolderBuilder
from bog_builder.bog_inspect import read_bog_xml
from bog_builder.cdl import CommissioningExportError, Fidelity, import_cdl_json
from bog_builder.cdl.compose import loop_point_properties

CDL = "Buildings.Controls.OBC.CDL.Reals."
PID_CLASSES = ["PID", "PIDWithReset", "LimPID"]


def _doc(parameters: dict, cdl_class: str = "PID") -> dict:
    return {
        "name": "Loop",
        "inputs": [{"name": "TSet", "type": "real"}, {"name": "TMea", "type": "real"}],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [{"id": "con", "class": CDL + cdl_class, "parameters": parameters}],
        "connections": [
            {"from": "TSet", "to": "con.u_s"},
            {"from": "TMea", "to": "con.u_m"},
            {"from": "con", "to": "y"},
        ],
    }


def _loop_xml(parameters: dict, tmp_path: Path, cdl_class: str = "PID") -> dict[str, str | None]:
    """The simple properties of the LoopPoint in the saved archive, name to ``v``."""
    builder = import_cdl_json(_doc(parameters, cdl_class), dev_note=False)
    path = tmp_path / "loop.bog"
    builder.save(path)
    loops = [
        el
        for el in ET.fromstring(read_bog_xml(path)).iter("p")
        if el.attrib.get("t") == "kitControl:LoopPoint"
    ]
    assert len(loops) == 1
    return {child.attrib["n"]: child.attrib.get("v") for child in loops[0] if child.tag == "p"}


def test_cdl_defaults() -> None:
    assert loop_point_properties({}) == {
        "proportionalConstant": 1.0,
        "integralConstant": 120.0,
        "loopAction": "reverse",
        "minimumOutput": 0.0,
        "maximumOutput": 1.0,
    }


@pytest.mark.parametrize(
    ("ti_seconds", "repeats_per_minute"),
    [(60.0, 1.0), (0.5, 120.0), (120.0, 0.5), (300.0, 0.2), (4.0, 15.0)],
)
def test_integral_time_in_seconds_becomes_repeats_per_minute(
    ti_seconds: float, repeats_per_minute: float
) -> None:
    props = loop_point_properties({"Ti": ti_seconds})
    assert props["integralConstant"] == pytest.approx(repeats_per_minute)


def test_station_check_case_is_one_repeat_per_minute_not_one_sixtieth() -> None:
    """k = 1, Ti = 60 s is what ``pid_scaling`` ran; k / Ti was 60 times too slow."""
    props = loop_point_properties({"k": 1.0, "Ti": 60.0})
    assert props["integralConstant"] == 1.0
    assert props["integralConstant"] == pytest.approx(60 * (1.0 / 60.0))


@pytest.mark.parametrize("k", [0.25, 1.0, 2.0, 10.0])
def test_gain_is_not_part_of_the_integral_constant(k: float) -> None:
    """LoopPoint multiplies the integral term by KP, so k must appear only once."""
    props = loop_point_properties({"k": k, "Ti": 60.0})
    assert props["proportionalConstant"] == k
    assert props["integralConstant"] == 1.0


@pytest.mark.parametrize(
    ("k", "r", "ti", "error"),
    [(1.0, 1.0, 60.0, 5.0), (2.0, 1.0, 4.0, 0.5), (0.5, 10.0, 300.0, -3.0), (4.0, 2.0, 0.5, 1.0)],
)
def test_loop_point_formula_equals_the_cdl_formula(
    k: float, r: float, ti: float, error: float
) -> None:
    """Step response over one minute at a constant error, both formulas as published."""
    props = loop_point_properties({"k": k, "r": r, "Ti": ti})
    kp, ki = props["proportionalConstant"], props["integralConstant"]
    minutes = 1.0
    loop_point = kp * (error + ki * error * minutes)
    seconds = 60.0 * minutes
    cdl = k / r * (error + error * seconds / ti)
    assert loop_point == pytest.approx(cdl)


def test_proportional_constant_is_k_over_r_with_no_span_scaling() -> None:
    assert loop_point_properties({"k": 3.0})["proportionalConstant"] == 3.0
    assert loop_point_properties({"k": 3.0, "r": 4.0})["proportionalConstant"] == 0.75
    assert loop_point_properties({"k": 3.0, "yMax": 100.0})["proportionalConstant"] == 3.0
    with pytest.raises(ValueError, match="r .* must be > 0"):
        loop_point_properties({"r": 0.0})


@pytest.mark.parametrize("ti", [0.0, -10.0])
def test_pi_rejects_non_positive_integral_time(ti: float) -> None:
    with pytest.raises(ValueError, match=r"Ti .* must be > 0"):
        loop_point_properties({"Ti": ti, "controllerType": "PI"})
    with pytest.raises(ValueError, match=r"Ti .* must be > 0"):
        import_cdl_json(_doc({"Ti": ti, "controllerType": "PI"}), dev_note=False)


def test_p_controller_may_omit_integral_constant() -> None:
    assert "integralConstant" not in loop_point_properties(
        {"Ti": 0.0, "controllerType": "P"}
    )


@pytest.mark.parametrize(
    ("parameters", "action"),
    [
        ({}, "reverse"),
        ({"reverseActing": True}, "reverse"),
        ({"reverseActing": "true"}, "reverse"),
        ({"reverseActing": False}, "direct"),
        ({"reverseActing": "false"}, "direct"),
    ],
)
def test_reverse_acting_maps_to_loop_action(parameters: dict, action: str) -> None:
    """CDL reverseActing (heating, the default) is LoopPoint Reverse; false is Direct."""
    assert loop_point_properties(parameters)["loopAction"] == action


@pytest.mark.parametrize("cdl_class", PID_CLASSES)
def test_default_cdl_pid_is_written_reverse_acting(cdl_class: str, tmp_path: Path) -> None:
    assert _loop_xml({}, tmp_path, cdl_class)["loopAction"] == "reverse"


@pytest.mark.parametrize("cdl_class", PID_CLASSES)
def test_direct_acting_pid_leaves_the_stock_loop_action(cdl_class: str, tmp_path: Path) -> None:
    """A LoopPoint with no loopAction value ran Direct on the station check."""
    props = _loop_xml({"reverseActing": False}, tmp_path, cdl_class)
    assert "loopAction" in props
    assert props["loopAction"] is None


def test_unresolved_reverse_acting_is_refused() -> None:
    with pytest.raises(
        ValueError, match=r"Block 'con' \(.*Reals\.PID\): not a Boolean value: 'heaCoi'"
    ):
        import_cdl_json(_doc({"reverseActing": "heaCoi"}))


def test_gains_and_limits_reach_the_archive(tmp_path: Path) -> None:
    props = _loop_xml({"k": 2.0, "Ti": 120.0, "yMin": -1.0, "yMax": 3.0}, tmp_path)
    assert props["proportionalConstant"] == "2.0"
    assert props["integralConstant"] == "0.5"
    assert props["minimumOutput"] == "-1.0"
    assert props["maximumOutput"] == "3.0"


@pytest.mark.parametrize("cdl_class", PID_CLASSES)
def test_default_limits_are_the_cdl_zero_to_one(cdl_class: str, tmp_path: Path) -> None:
    """Not LoopPoint's stock 0 to 100: the blocks downstream work in CDL units."""
    props = _loop_xml({}, tmp_path, cdl_class)
    assert (props["minimumOutput"], props["maximumOutput"]) == ("0.0", "1.0")


def test_limits_are_not_rescaled() -> None:
    props = loop_point_properties({"yMin": 0.1, "yMax": 0.9})
    assert (props["minimumOutput"], props["maximumOutput"]) == (0.1, 0.9)


@pytest.mark.parametrize("limits", [{"yMin": 1.0, "yMax": 1.0}, {"yMin": 2.0}, {"yMax": -1.0}])
def test_maximum_must_be_above_minimum(limits: dict) -> None:
    with pytest.raises(
        ValueError, match=r"Block 'con' \(.*Reals\.PID\): PID yMax .* must be > yMin"
    ):
        import_cdl_json(_doc(limits))


def test_action_and_limits_are_no_longer_reported_as_dropped() -> None:
    parameters = {"reverseActing": False, "yMin": 0.0, "yMax": 2.0, "r": 5.0, "k": 1.0, "Ti": 30.0}
    builder = import_cdl_json(_doc(parameters), dev_note=False)
    assert [d for d in builder.export_diagnostics if d.fidelity is Fidelity.DROPPED_PARAMETER] == []


def test_a_parameter_the_loop_point_does_not_get_is_still_reported() -> None:
    builder = import_cdl_json(_doc({"Nd": 20.0, "xi_start": 0.5}), dev_note=False)
    dropped = [d for d in builder.export_diagnostics if d.fidelity is Fidelity.DROPPED_PARAMETER]
    assert [d.message for d in dropped] == ["parameters not exported: Nd, xi_start"]


def test_pi_passes_commissioning_after_station_checks() -> None:
    """Direct/reverse/limits/resetIntegral station-checked 2026-12-12; PI may commission."""
    builder = import_cdl_json(_doc({}), policy="commissioning", dev_note=False)
    assert not [
        d for d in builder.export_diagnostics if d.blocking
    ]


def test_pid_with_reset_still_blocks_commissioning_on_trigger() -> None:
    with pytest.raises(CommissioningExportError, match="trigger/y_reset"):
        import_cdl_json(_doc({}, "PIDWithReset"), policy="commissioning")


def _saved_loop(builder: BogFolderBuilder, path: Path) -> dict[str, str | None]:
    builder.save(path)
    loop = ET.fromstring(read_bog_xml(path)).find(".//p[@t='kitControl:LoopPoint']")
    return {child.attrib["n"]: child.attrib.get("v") for child in loop if child.tag == "p"}


def test_builder_loop_point_without_action_or_limits_is_unchanged(tmp_path: Path) -> None:
    builder = BogFolderBuilder("Stock", debug=False)
    builder.add_loop_point("loop", properties={"proportionalConstant": 1.0})
    props = _saved_loop(builder, tmp_path / "stock.bog")
    assert props["loopAction"] is None
    assert "minimumOutput" not in props and "maximumOutput" not in props


@pytest.mark.parametrize("action", ["Reverse", "reverse", {"value": "REVERSE"}])
def test_builder_writes_reverse_loop_action(action: object, tmp_path: Path) -> None:
    builder = BogFolderBuilder("Rev", debug=False)
    builder.add_loop_point("loop", properties={"loopAction": action})
    assert _saved_loop(builder, tmp_path / "rev.bog")["loopAction"] == "reverse"


def test_builder_writes_direct_loop_action_as_the_stock_default(tmp_path: Path) -> None:
    builder = BogFolderBuilder("Dir", debug=False)
    builder.add_loop_point("loop", properties={"loopAction": "direct"})
    assert _saved_loop(builder, tmp_path / "dir.bog")["loopAction"] is None


@pytest.mark.parametrize("action", ["heating", "", 1, True])
def test_builder_refuses_an_unknown_loop_action(action: object) -> None:
    builder = BogFolderBuilder("Bad", debug=False)
    with pytest.raises(ValueError, match="loopAction must be 'direct' or 'reverse'"):
        builder.add_loop_point("loop", properties={"loopAction": action})
