"""Feedback that does not settle is reported instead of returned as a pass-count artifact."""

from __future__ import annotations

import copy
import math

import pytest

from bog_builder import BogFolderBuilder
from bog_builder.cdl import graph_from_builder
from bog_builder.cdl.simulator import UnsettledFeedbackError
from bog_builder.cdl.time_suppression import TimeSuppressionState
from bog_builder.cdl.timed_simulator import TimedSimulationGraph, timed_graph_from_builder

CASES = [
    pytest.param((), False, id="alone"),
    pytest.param(("o1",), False, id="unrelated-not"),
    pytest.param(("o1",), True, id="reversed-order"),
    pytest.param(("o1", "o2", "o3"), False, id="more-blocks"),
]
LOOP = r"loop through blk;.*blk\.out -> blk\.in"
RINGS = [
    pytest.param(size, reverse, side, id=f"{size}-{reverse}-{side}")
    for size in (3, 5)
    for reverse in (False, True)
    for side in (False, True)
]


def _self_loop(extra: tuple[str, ...], reverse: bool) -> BogFolderBuilder:
    """``blk`` is a Not whose out feeds its own in: no consistent value exists."""
    builder = BogFolderBuilder("selfloop", debug=False)
    builder.add_boolean_writable("ext", default_value=False)
    names = ["blk", *extra]
    for name in names[::-1] if reverse else names:
        builder.add_not(name)
    builder.add_link("blk", "out", "blk", "in")
    for name in extra:
        builder.add_link("ext", "out", name, "in")
    return builder


def _gated_loop() -> BogFolderBuilder:
    """``g = And(a, n)`` and ``n = Not(g)`` are consistent only while ``a`` is false."""
    builder = BogFolderBuilder("gated", debug=False)
    builder.add_boolean_writable("a", default_value=False)
    builder.add_and("g")
    builder.add_not("n")
    builder.add_link("a", "out", "g", "inA")
    builder.add_link("n", "out", "g", "inB")
    builder.add_link("g", "out", "n", "in")
    return builder


def _ring(size: int, *, reverse: bool, side: bool) -> BogFolderBuilder:
    """``gate = And(enable, inv{size-1})`` closed through ``size`` Nots: no fixed point if odd."""
    nots = [f"inv{i}" for i in range(size)]
    kinds = {"gate": "and", **dict.fromkeys(nots, "not")}
    wires = [("enable", "gate", "inA"), (nots[-1], "gate", "inB"), ("gate", nots[0], "in")]
    wires += [(nots[i], nots[i + 1], "in") for i in range(size - 1)]
    if side:
        kinds.update(side0="not", tail="not")
        wires += [("enable", "side0", "in"), (nots[0], "tail", "in")]
    builder = BogFolderBuilder("ring", debug=False)
    builder.add_boolean_writable("enable", default_value=False)
    for name in list(kinds)[::-1] if reverse else kinds:
        getattr(builder, f"add_{kinds[name]}")(name)
    for src, tgt, slot in wires[::-1] if reverse else wires:
        builder.add_link(src, "out", tgt, slot)
    return builder


def _ring_names(size: int) -> tuple[str, ...]:
    return tuple(sorted(["gate", *(f"inv{i}" for i in range(size))]))


@pytest.mark.parametrize(("extra", "reverse"), CASES)
def test_step_simulator_refuses_unsettled_feedback(extra, reverse) -> None:
    graph = graph_from_builder(_self_loop(extra, reverse))
    with pytest.raises(UnsettledFeedbackError, match=LOOP) as info:
        graph.step({"ext": False})
    assert info.value.components == ("blk",)


@pytest.mark.parametrize(("extra", "reverse"), CASES)
def test_timed_simulator_refuses_unsettled_feedback(extra, reverse) -> None:
    graph = timed_graph_from_builder(_self_loop(extra, reverse))
    graph.reset(0.0)
    with pytest.raises(UnsettledFeedbackError, match=LOOP) as info:
        graph.evaluate({"ext": False})
    assert info.value.components == ("blk",)


@pytest.mark.parametrize(("size", "reverse", "side"), RINGS)
def test_step_simulator_names_the_whole_ring(size, reverse, side) -> None:
    graph = graph_from_builder(_ring(size, reverse=reverse, side=side))
    assert graph.step({"enable": False})["gate"] is False
    with pytest.raises(UnsettledFeedbackError) as info:
        graph.step({"enable": True})
    assert info.value.components == _ring_names(size)


@pytest.mark.parametrize(("size", "reverse", "side"), RINGS)
def test_timed_simulator_names_the_whole_ring_and_rolls_back(size, reverse, side) -> None:
    def warm():
        graph = timed_graph_from_builder(_ring(size, reverse=reverse, side=side))
        graph.reset(0.0)
        graph.evaluate({"enable": False})
        graph.advance(0.1)
        return graph

    graph, twin = warm(), warm()
    carried, state = dict(graph.carried), dict(graph.state)
    with pytest.raises(UnsettledFeedbackError) as info:
        graph.evaluate({"enable": True})
    assert info.value.components == _ring_names(size)
    assert (graph.carried, graph.state, graph.time) == (carried, state, twin.time)
    assert graph.evaluate({"enable": False}) == twin.evaluate({"enable": False})


def test_timed_simulator_commits_nothing_when_feedback_does_not_settle() -> None:
    graph = timed_graph_from_builder(_gated_loop())
    graph.reset(0.0)
    with pytest.raises(UnsettledFeedbackError, match=r"loop through g, n;"):
        graph.evaluate({"a": True})
    assert graph.state == {}
    assert graph.carried == {}
    fresh = timed_graph_from_builder(_gated_loop())
    fresh.reset(0.0)
    expected = fresh.evaluate({"a": False})
    assert (expected["g"]["out"], expected["n"]["out"]) == (False, True)
    assert graph.evaluate({"a": False}) == expected
    graph.reset(0.0)
    assert graph.evaluate({"a": False}) == expected


def test_nan_output_is_not_reported_as_unsettled() -> None:
    """``inf - inf`` is a new NaN on every pass; a NaN is a value, not a loop."""
    builder = BogFolderBuilder("nan", debug=False)
    builder.add_numeric_writable("x", default_value=0.0)
    builder.add_subtract("blk")
    builder.add_link("x", "out", "blk", "inA")
    builder.add_link("x", "out", "blk", "inB")
    assert math.isnan(graph_from_builder(builder).step({"x": math.inf})["blk"])
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    assert math.isnan(graph.evaluate({"x": math.inf})["blk"]["out"])


@pytest.mark.parametrize("ext", [False, True])
def test_a_feedback_loop_that_settles_still_returns_its_value(ext) -> None:
    builder = BogFolderBuilder("hold", debug=False)
    builder.add_boolean_writable("ext", default_value=False)
    builder.add_or("blk")
    builder.add_link("ext", "out", "blk", "inA")
    builder.add_link("blk", "out", "blk", "inB")
    assert graph_from_builder(builder).step({"ext": ext})["blk"] is ext
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    assert graph.evaluate({"ext": ext})["blk"]["out"] is ext


@pytest.mark.parametrize("reverse", [False, True])
def test_a_long_acyclic_chain_still_settles(reverse) -> None:
    builder = BogFolderBuilder("chain", debug=False)
    builder.add_boolean_writable("ext", default_value=False)
    names = [f"c{i}" for i in range(8)]
    for name in names[::-1] if reverse else names:
        builder.add_not(name)
    builder.add_link("ext", "out", "c0", "in")
    for i in range(7):
        builder.add_link(f"c{i}", "out", f"c{i + 1}", "in")
    assert graph_from_builder(builder).step({"ext": True})["c7"] is True
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    assert graph.evaluate({"ext": True})["c7"]["out"] is True


def _gate(kind: str, props: dict) -> TimedSimulationGraph:
    """``s`` (fed by ``x``) opens ``en`` into ``b`` and ``inv``, an odd ring with no fixed point."""
    return TimedSimulationGraph(
        block_types={
            "x": "control:NumericWritable",
            "armed": "control:BooleanWritable",
            "s": kind,
            "en": "kitControl:And",
            "b": "kitControl:And",
            "inv": "kitControl:Not",
        },
        block_properties={"s": props},
        links=[
            ("x", "out", "s", "inA"),
            ("s", "out", "en", "inA"),
            ("armed", "out", "en", "inB"),
            ("en", "out", "b", "inA"),
            ("inv", "out", "b", "inB"),
            ("b", "out", "inv", "in"),
        ],
    )


def _derivative_gate() -> TimedSimulationGraph:
    graph = _gate("cdlSim:Derivative", {"k": 1.0, "T": 1.0})
    graph.reset(0.0)
    graph.evaluate({"x": 0.0, "armed": False})  # the Derivative now has state
    graph.advance(1.0)
    return graph


def _suppression_gate() -> TimedSimulationGraph:
    graph = _gate("cdlSim:TimeSuppression", {})
    graph.reset(0.0)
    graph.advance(1.0)
    graph.state["s"] = TimeSuppressionState(initialized=True, y=False)  # True after a step
    return graph


@pytest.mark.parametrize("make", [_derivative_gate, _suppression_gate])
def test_failed_evaluate_leaves_stepped_block_state_alone(make) -> None:
    """The state helpers are stepped before the last settle; a failure there must not keep it."""
    graph, fresh = make(), make()
    state, carried = copy.deepcopy(graph.state), dict(graph.carried)
    with pytest.raises(UnsettledFeedbackError, match=r"loop through b, inv;"):
        graph.evaluate({"x": 2.0, "armed": True})
    assert (graph.state, graph.carried) == (state, carried)
    assert graph.evaluate({"x": 1.0, "armed": False}) == fresh.evaluate({"x": 1.0, "armed": False})
    assert graph.state == fresh.state
