"""TimedSimulationGraph coverage for Reset, NumericSwitch, and NumericLatch."""

from __future__ import annotations

from bog_builder import BogFolderBuilder
from bog_builder.cdl.timed_simulator import timed_graph_from_builder


def _eval_at(builder: BogFolderBuilder, inputs: dict, t: float = 0.0):
    graph = timed_graph_from_builder(builder)
    graph.reset(t)
    return graph.evaluate(inputs)


def test_reset_interpolates_and_clamps() -> None:
    builder = BogFolderBuilder("reset_sim", debug=False)
    builder.add_numeric_writable("u", default_value=40.0)
    builder.add_reset(
        "ln",
        properties={
            "inputLowLimit": 20.0,
            "inputHighLimit": 70.0,
            "outputLowLimit": 0.15,
            "outputHighLimit": 0.05,
        },
    )
    builder.add_link("u", "out", "ln", "inA")
    # mid: (0.15 + (0.05-0.15)*(40-20)/(70-20)) = 0.11
    mid = _eval_at(builder, {"u": 40.0})
    assert abs(float(mid["ln"]["out"]) - 0.11) < 1e-12
    lo = _eval_at(builder, {"u": 10.0})
    assert abs(float(lo["ln"]["out"]) - 0.15) < 1e-12
    hi = _eval_at(builder, {"u": 80.0})
    assert abs(float(hi["ln"]["out"]) - 0.05) < 1e-12


def test_numeric_switch_selects_true_and_false() -> None:
    builder = BogFolderBuilder("switch_sim", debug=False)
    builder.add_boolean_writable("sw", default_value=True)
    builder.add_numeric_writable("a", default_value=1.0)
    builder.add_numeric_writable("b", default_value=2.0)
    builder.add_numeric_switch("sel")
    builder.add_link("sw", "out", "sel", "inSwitch")
    builder.add_link("a", "out", "sel", "inTrue")
    builder.add_link("b", "out", "sel", "inFalse")
    assert float(_eval_at(builder, {"sw": True, "a": 1.0, "b": 2.0})["sel"]["out"]) == 1.0
    assert float(_eval_at(builder, {"sw": False, "a": 1.0, "b": 2.0})["sel"]["out"]) == 2.0


def test_numeric_latch_captures_on_rising_edge() -> None:
    builder = BogFolderBuilder("latch_sim", debug=False)
    builder.add_numeric_writable("x", default_value=3.0)
    builder.add_boolean_writable("clk", default_value=False)
    builder.add_numeric_latch("mem")
    builder.add_link("x", "out", "mem", "in")
    builder.add_link("clk", "out", "mem", "clock")
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    first = graph.evaluate({"x": 3.0, "clk": False})
    assert float(first["mem"]["out"]) == 0.0
    graph.advance(1.0)
    second = graph.evaluate({"x": 5.0, "clk": True})
    assert float(second["mem"]["out"]) == 5.0
    graph.advance(1.0)
    third = graph.evaluate({"x": 9.0, "clk": True})
    assert float(third["mem"]["out"]) == 5.0
    graph.advance(1.0)
    fourth = graph.evaluate({"x": 9.0, "clk": False})
    assert float(fourth["mem"]["out"]) == 5.0
    graph.advance(1.0)
    fifth = graph.evaluate({"x": 1.0, "clk": True})
    assert float(fifth["mem"]["out"]) == 1.0


def test_numeric_latch_feedback_increments_once_per_edge() -> None:
    builder = BogFolderBuilder("latch_fb", debug=False)
    builder.add_boolean_writable("clk", default_value=False)
    builder.add_numeric_const("one", value=1.0)
    builder.add_numeric_latch("mem")
    builder.add_add("inc")
    builder.add_link("mem", "out", "inc", "inA")
    builder.add_link("one", "out", "inc", "inB")
    builder.add_link("inc", "out", "mem", "in")
    builder.add_link("clk", "out", "mem", "clock")
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    assert float(graph.evaluate({"clk": False})["mem"]["out"]) == 0.0
    graph.advance(1.0)
    assert float(graph.evaluate({"clk": True})["mem"]["out"]) == 1.0
    graph.advance(1.0)
    assert float(graph.evaluate({"clk": True})["mem"]["out"]) == 1.0
    graph.advance(1.0)
    assert float(graph.evaluate({"clk": False})["mem"]["out"]) == 1.0
    graph.advance(1.0)
    assert float(graph.evaluate({"clk": True})["mem"]["out"]) == 2.0



def test_edge_history_does_not_collide_with_component_named_like_state_key() -> None:
    """A block named ``e__in`` must not share state with OneShot ``e`` history."""
    builder = BogFolderBuilder("edge_names", debug=False)
    builder.add_boolean_writable("trig", default_value=False)
    builder.add_numeric_writable("x", default_value=7.0)
    builder.add_cdl_edge("e")
    builder.add_cdl_triggered_sampler("e__in", y_start=1.0)
    builder.add_link("trig", "out", "e", "in")
    builder.add_link("trig", "out", "e__in", "clock")
    builder.add_link("x", "out", "e__in", "in")
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    first = graph.evaluate({"trig": False, "x": 7.0})
    assert float(first["e__in"]["out"]) == 1.0
    second = graph.evaluate({"trig": True, "x": 7.0})
    assert bool(second["e"]["out"]) is True
    assert float(second["e__in"]["out"]) == 7.0
    third = graph.evaluate({"trig": True, "x": 9.0})
    assert float(third["e__in"]["out"]) == 7.0
