"""The offline simulators model every linked input, or refuse the graph."""

from __future__ import annotations

import math

import pytest

from bog_builder import BogFolderBuilder
from bog_builder.cdl import graph_from_builder, import_cdl_json
from bog_builder.cdl.timed_simulator import MODELED_INPUTS, timed_graph_from_builder

LETTERS = "ABCD"


def _gate(kind: str, n: int, *, boolean: bool) -> BogFolderBuilder:
    """A block ``blk`` of ``kind`` with ``n`` writable inputs ``x1..xn``."""
    builder = BogFolderBuilder("gate", debug=False)
    getattr(builder, f"add_{kind}")("blk")
    for i in range(n):
        name = f"x{i + 1}"
        if boolean:
            builder.add_boolean_writable(name, default_value=False)
        else:
            builder.add_numeric_writable(name, default_value=0.0)
        builder.add_link(name, "out", "blk", f"in{LETTERS[i]}")
    return builder


def _timed(builder: BogFolderBuilder, inputs: dict):
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    return graph.evaluate(inputs)["blk"]["out"]


def _inputs(*values) -> dict:
    return {f"x{i + 1}": v for i, v in enumerate(values)}


BOOLEAN_CASES = [
    # kind, inputs, expected (kitControl guide truth tables)
    ("and", (True, True, True, True), True),
    ("and", (True, True, False, True), False),
    ("and", (True, True, True, False), False),
    ("and", (True, True, True), True),
    ("and", (True, True, False), False),
    ("or", (False, False, False, False), False),
    ("or", (False, False, True, False), True),
    ("or", (False, False, False, True), True),
    ("or", (False, False, True), True),
]


@pytest.mark.parametrize(("kind", "values", "expected"), BOOLEAN_CASES)
def test_step_simulator_reads_third_and_fourth_boolean_inputs(kind, values, expected) -> None:
    graph = graph_from_builder(_gate(kind, len(values), boolean=True))
    assert graph.step(_inputs(*values))["blk"] is expected


@pytest.mark.parametrize(
    ("kind", "values", "expected"),
    BOOLEAN_CASES
    + [
        ("xor", (True, False, False, False), True),
        ("xor", (True, True, True, False), True),
        ("xor", (True, True, True, True), False),
        ("xor", (True, False, True), False),
    ],
)
def test_timed_simulator_reads_third_and_fourth_boolean_inputs(kind, values, expected) -> None:
    assert _timed(_gate(kind, len(values), boolean=True), _inputs(*values)) is expected


@pytest.mark.parametrize(
    ("kind", "values", "expected"),
    [
        ("add", (1.0, 2.0, 4.0, 8.0), 15.0),
        ("add", (1.0, 2.0, 4.0), 7.0),
        ("multiply", (2.0, 3.0, 5.0, 7.0), 210.0),
        ("multiply", (2.0, 3.0, 5.0), 30.0),
    ],
)
def test_step_simulator_reads_third_and_fourth_numeric_inputs(kind, values, expected) -> None:
    graph = graph_from_builder(_gate(kind, len(values), boolean=False))
    assert graph.step(_inputs(*values))["blk"] == expected


@pytest.mark.parametrize(
    ("kind", "values", "expected"),
    [
        ("add", (1.0, 2.0, 4.0, 8.0), 15.0),
        ("multiply", (2.0, 3.0, 5.0, 7.0), 210.0),
        ("multiply", (2.0, 3.0, 5.0), 30.0),
        ("maximum", (1.0, 2.0, 9.0, 4.0), 9.0),
        ("maximum", (-1.0, -2.0, -9.0), -1.0),
        ("minimum", (1.0, 2.0, 9.0, -4.0), -4.0),
        ("minimum", (5.0, 6.0, 7.0), 5.0),
        ("average", (1.0, 2.0, 3.0, 6.0), 3.0),
        ("average", (1.0, 2.0, 6.0), 3.0),
        ("average", (1.0, 2.0), 1.5),
    ],
)
def test_timed_simulator_reads_third_and_fourth_numeric_inputs(kind, values, expected) -> None:
    assert _timed(_gate(kind, len(values), boolean=False), _inputs(*values)) == expected


def test_two_input_results_are_unchanged_when_inc_and_ind_are_open() -> None:
    assert _timed(_gate("and", 2, boolean=True), _inputs(True, True)) is True
    assert _timed(_gate("minimum", 2, boolean=False), _inputs(3.0, 5.0)) == 3.0
    assert graph_from_builder(_gate("and", 2, boolean=True)).step(_inputs(True, True))["blk"]


def test_step_simulator_refuses_a_block_type_it_does_not_model() -> None:
    graph = graph_from_builder(_gate("xor", 2, boolean=True))
    with pytest.raises(NotImplementedError, match=r"'kitControl:Xor' \(blk\)"):
        graph.step(_inputs(True, False))


def test_step_simulator_refuses_a_link_into_a_slot_it_does_not_model() -> None:
    builder = _gate("subtract", 2, boolean=False)
    builder.add_numeric_writable("x3", default_value=0.0)
    builder._links.append(
        {
            "source_name": "x3",
            "source_slot": "out",
            "target_name": "blk",
            "target_slot": "inC",
            "link_type": "b:Link",
            "converter_type": None,
        }
    )
    with pytest.raises(NotImplementedError, match=r"'kitControl:Subtract' \(blk\).*inC"):
        graph_from_builder(builder).step(_inputs(5.0, 1.0, 1.0))


def test_step_simulator_drives_writable_points() -> None:
    builder = _gate("add", 3, boolean=False)
    builder.add_numeric_writable("y")
    builder.add_link("blk", "out", "y", "in16")
    assert graph_from_builder(builder).step(_inputs(1.0, 2.0, 3.0))["y"] == 6.0


def test_timed_simulator_refuses_a_link_into_a_slot_it_does_not_model() -> None:
    builder = BogFolderBuilder("loop", debug=False)
    builder.add_boolean_writable("rst", default_value=False)
    builder.add_loop_point("blk", properties={"proportionalConstant": 1.0})
    builder.add_link("rst", "out", "blk", "resetIntegral")
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    with pytest.raises(NotImplementedError, match=r"'kitControl:LoopPoint' \(blk\).*resetIntegral"):
        graph.evaluate({"rst": False})


def test_timed_simulator_refuses_a_block_type_it_does_not_model() -> None:
    builder = BogFolderBuilder("count", debug=False)
    builder.add_boolean_writable("x1", default_value=False)
    builder.add_counter("blk")
    builder.add_link("x1", "out", "blk", "countUp")
    assert "kitControl:Counter" not in MODELED_INPUTS
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    with pytest.raises(NotImplementedError, match=r"'kitControl:Counter' \(blk\)"):
        graph.evaluate({"x1": True})
    # A value the caller supplies for the block stands in for the missing model,
    # for that evaluate only.
    assert graph.evaluate({"x1": True, "blk": 4.0})["blk"]["out"] == 4.0
    with pytest.raises(NotImplementedError, match=r"'kitControl:Counter' \(blk\)"):
        graph.evaluate({"x1": True})


def test_modulus_by_zero_is_nan_as_in_the_kitcontrol_guide() -> None:
    builder = _gate("modulus", 2, boolean=False)
    assert math.isnan(_timed(builder, _inputs(7.0, 0.0)))
    assert _timed(builder, _inputs(7.0, 4.0)) == 3.0


def test_boolean_switch_selects_by_in_switch() -> None:
    builder = BogFolderBuilder("bsw", debug=False)
    for name in ("sw", "t", "f"):
        builder.add_boolean_writable(name, default_value=False)
    builder.add_boolean_switch("blk")
    builder.add_link("sw", "out", "blk", "inSwitch")
    builder.add_link("t", "out", "blk", "inTrue")
    builder.add_link("f", "out", "blk", "inFalse")
    assert _timed(builder, {"sw": True, "t": True, "f": False}) is True
    assert _timed(builder, {"sw": True, "t": False, "f": True}) is False
    assert _timed(builder, {"sw": False, "t": False, "f": True}) is True


def test_boolean_select_picks_the_selected_input() -> None:
    builder = BogFolderBuilder("bsel", debug=False)
    builder.add_numeric_writable("sel", default_value=1.0)
    builder.add_boolean_select("blk", number_values=3)
    for i, letter in enumerate("ABC", 1):
        builder.add_boolean_writable(f"x{i}", default_value=False)
        builder.add_link(f"x{i}", "out", "blk", f"in{letter}")
    builder.add_link("sel", "out", "blk", "select")
    values = _inputs(False, True, False)
    assert [_timed(builder, {**values, "sel": float(i)}) for i in (1, 2, 3)] == [False, True, False]


def _delay(**kwargs) -> BogFolderBuilder:
    builder = BogFolderBuilder("delay", debug=False)
    builder.add_numeric_writable("u", default_value=0.0)
    builder.add_numeric_delay("blk", **kwargs)
    builder.add_link("u", "out", "blk", "in")
    return builder


def _run(builder: BogFolderBuilder, inputs: dict, steps: int, dt: float) -> list[float]:
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    out = [graph.evaluate(inputs)["blk"]["out"]]
    for _ in range(steps):
        graph.advance(dt)
        out.append(graph.evaluate(inputs)["blk"]["out"])
    return out


def test_numeric_delay_moves_toward_in_by_max_step_size_every_update_time() -> None:
    builder = _delay(update_time="2000", max_step_size=1.5)
    # One update every 2 s: at most 1.5 toward in, and it stops on in.
    assert _run(builder, {"u": 4.0}, 8, 1.0) == [0.0, 0.0, 1.5, 1.5, 3.0, 3.0, 4.0, 4.0, 4.0]
    assert _run(builder, {"u": -2.0}, 2, 2.0) == [0.0, -1.5, -2.0]


def test_numeric_delay_catches_up_when_the_step_spans_several_updates() -> None:
    assert _run(_delay(update_time="1000", max_step_size=1.0), {"u": 10.0}, 2, 3.0) == [0.0, 3.0, 6.0]


def test_numeric_delay_with_zero_update_time_passes_nothing() -> None:
    assert _run(_delay(update_time="0", max_step_size=1.0), {"u": 4.0}, 3, 1.0) == [0.0] * 4


def test_numeric_delay_without_update_time_is_refused() -> None:
    with pytest.raises(NotImplementedError, match="needs updateTime"):
        _run(_delay(max_step_size=1.0), {"u": 4.0}, 1, 1.0)


def _loop(**properties) -> BogFolderBuilder:
    builder = BogFolderBuilder("loop", debug=False)
    builder.add_numeric_writable("cv", default_value=0.0)
    builder.add_numeric_writable("sp", default_value=0.0)
    builder.add_loop_point("blk", properties=properties)
    builder.add_link("cv", "out", "blk", "controlledVariable")
    builder.add_link("sp", "out", "blk", "setpoint")
    return builder


def test_loop_point_matches_the_recorded_owner_station_check() -> None:
    """examples/station_checks/README.md, section A, "Recorded result (earlier archive)".

    Direct loop, KP 1, KI 1 repeat per minute, SP 15, limits 0 and 100, read
    by hand at about 30 s and 60 s after cv went from 10 to 20.
    """
    graph = timed_graph_from_builder(
        _loop(proportionalConstant=1.0, integralConstant=1.0)
    )
    graph.reset(0.0)
    out = None
    for _ in range(600):  # five minutes below set point
        out = graph.evaluate({"cv": 10.0, "sp": 15.0})["blk"]["out"]
        graph.advance(0.5)
    assert out == 0.0
    readings = {}
    for step in range(121):
        readings[step * 0.5] = graph.evaluate({"cv": 20.0, "sp": 15.0})["blk"]["out"]
        graph.advance(0.5)
    # The guide's formula from an integral that did not wind below the minimum:
    # KP * (ES + KI * ErrorSum), ErrorSum in minutes, one 0.5 s step already taken.
    for t in (0.0, 30.0, 60.0):
        assert readings[t] == pytest.approx(5.0 + 5.0 * (t + 0.5) / 60.0)
    # The station read 7.0 and 9.6 at times counted by hand.
    assert abs(readings[30.0] - 7.0) < 0.6
    assert abs(readings[60.0] - 9.6) < 0.6


def test_loop_point_with_the_wrongly_scaled_integral_matches_the_station_too() -> None:
    # The same check read 5.0 and 5.1 on the loop that carried KI = 0.017.
    graph = timed_graph_from_builder(_loop(proportionalConstant=1.0, integralConstant=0.017))
    graph.reset(0.0)
    readings = {}
    for step in range(121):
        readings[step * 0.5] = graph.evaluate({"cv": 20.0, "sp": 15.0})["blk"]["out"]
        graph.advance(0.5)
    assert readings[30.0] == pytest.approx(5.0425)
    assert readings[60.0] == pytest.approx(5.085)


def test_loop_point_reverse_action_and_limits_follow_the_guide_formula() -> None:
    props = {"proportionalConstant": 2.0, "integralConstant": 6.0, "loopAction": "reverse",
             "minimumOutput": 0.0, "maximumOutput": 1.0}
    graph = timed_graph_from_builder(_loop(**props))
    graph.reset(0.0)
    # ES = PV - setpt = -0.1; reverse output = -KP * (ES + KI * ErrorSum).
    assert graph.evaluate({"cv": 0.9, "sp": 1.0})["blk"]["out"] == pytest.approx(0.2)
    graph.advance(10.0)  # ErrorSum = -0.1 * 10 s / 60 s per minute
    assert graph.evaluate({"cv": 0.9, "sp": 1.0})["blk"]["out"] == pytest.approx(0.4)
    graph.advance(600.0)
    assert graph.evaluate({"cv": 0.9, "sp": 1.0})["blk"]["out"] == 1.0
    # Held at the limit, not wound past it: the output leaves the limit at once.
    graph.advance(1.0)
    assert graph.evaluate({"cv": 1.2, "sp": 1.0})["blk"]["out"] < 1.0


def test_loop_point_without_limits_runs_zero_to_one_hundred() -> None:
    graph = timed_graph_from_builder(_loop(proportionalConstant=50.0))
    graph.reset(0.0)
    assert graph.evaluate({"cv": 9.0, "sp": 1.0})["blk"]["out"] == 100.0
    assert graph.evaluate({"cv": 0.0, "sp": 1.0})["blk"]["out"] == 0.0


@pytest.mark.parametrize(
    ("properties", "match"),
    [
        ({"derivativeConstant": 1.0}, "derivative constant"),
        ({"loopEnable": False}, "loopEnable false"),
    ],
)
def test_loop_point_refuses_what_the_guide_does_not_define(properties, match) -> None:
    graph = timed_graph_from_builder(_loop(proportionalConstant=1.0, **properties))
    graph.reset(0.0)
    with pytest.raises(NotImplementedError, match=match):
        graph.evaluate({"cv": 1.0, "sp": 0.0})


def test_loop_point_bias_is_refused_by_the_builder_and_by_the_simulator() -> None:
    # add_loop_point does not write a bias, so it refuses the key.
    with pytest.raises(ValueError, match="'bias'"):
        _loop(proportionalConstant=1.0, bias=5.0)
    # The simulator still refuses a bias that reaches it another way.
    builder = _loop(proportionalConstant=1.0)
    builder._components["blk"]["properties"]["bias"] = 5.0
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    with pytest.raises(NotImplementedError, match="bias"):
        graph.evaluate({"cv": 1.0, "sp": 0.0})


def test_imported_pid_now_runs_offline() -> None:
    doc = {
        "name": "pid",
        "inputs": [{"name": "set", "type": "real"}, {"name": "mea", "type": "real"}],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [
            {
                "id": "con",
                "class": "Buildings.Controls.OBC.CDL.Reals.PID",
                "parameters": {"k": 0.5, "Ti": 120.0},
            }
        ],
        "connections": [
            {"from": "set", "to": "con.u_s"},
            {"from": "mea", "to": "con.u_m"},
            {"from": "con.y", "to": "y"},
        ],
    }
    graph = timed_graph_from_builder(import_cdl_json(doc, dev_note=False))
    graph.reset(0.0)
    # CDL: y = k * (e + integral(e) / Ti) with e = u_s - u_m, limited to 0..1.
    assert graph.evaluate({"set": 1.0, "mea": 0.4})["y"]["out"] == pytest.approx(0.3)
    graph.advance(60.0)
    assert graph.evaluate({"set": 1.0, "mea": 0.4})["y"]["out"] == pytest.approx(0.45)
