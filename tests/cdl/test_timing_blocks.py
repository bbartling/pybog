"""Timing and memory blocks: TrueDelay, TrueFalseHold, Timer.passed, Latch, SampleTrigger."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from bog_builder.cdl import import_cdl_json
from bog_builder.cdl.export_policy import ExportPolicy
from bog_builder.cdl.timed_simulator import timed_graph_from_builder

L = "Buildings.Controls.OBC.CDL.Logical"


def _doc(cls: str, params: dict, out_port: str = "y") -> dict:
    return {
        "name": "timing",
        "inputs": [{"name": "u", "type": "boolean"}],
        "outputs": [{"name": "y", "type": "boolean"}],
        "blocks": [{"id": "b", "class": f"{L}.{cls}", "parameters": params}],
        "connections": [{"from": "u", "to": "b.u"}, {"from": f"b.{out_port}", "to": "y"}],
    }


def _trace(builder, inputs: list[bool], dt: float = 1.0) -> list[bool]:
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    out = []
    for i, u in enumerate(inputs):
        if i:
            graph.advance(dt)
        out.append(bool(graph.evaluate({"u": u})["b"]["out"]))
    return out


def test_true_delay_on_init_true_is_stock_boolean_delay() -> None:
    b = import_cdl_json(
        _doc("TrueDelay", {"delayTime": 3, "delayOnInit": True}), dev_note=False
    )
    assert b._components["b"]["type"] == "kitControl:BooleanDelay"
    assert str(b._components["b"]["properties"]["onDelay"]) == "3000"
    assert str(b._components["b"]["properties"]["offDelay"]) == "0"


def test_true_delay_default_uses_coldstart_bypass() -> None:
    b = import_cdl_json(_doc("TrueDelay", {"delayTime": 2}), dev_note=False)
    types = {name: c["type"] for name, c in b._components.items()}
    assert types["b__td"] == "kitControl:BooleanDelay"
    assert str(b._components["b__td"]["properties"]["onDelay"]) == "2000"
    assert str(b._components["b__td"]["properties"]["offDelay"]) == "0"
    assert types["b__start"] == "kitControl:BooleanConst"
    assert types["b__shot"] == "kitControl:OneShot"
    assert types["b__y"] == "kitControl:Or"
    targets = {(link["target_name"], link["target_slot"]) for link in b._links}
    assert ("b__td", "in") in targets
    assert ("b__setInit", "inB") in targets
    assert ("b__holdAnd", "inB") in targets


def test_true_delay_delays_rise_not_fall() -> None:
    b = import_cdl_json(_doc("TrueDelay", {"delayTime": 2}), dev_note=False)
    u = [False, True, True, True, True, False, True, False, True, True, True]
    assert _trace(b, u) == [
        False, False, False, True, True, False, False, False, False, False, True
    ]


def test_true_delay_on_init_follows_cdl_offline() -> None:
    passes = import_cdl_json(_doc("TrueDelay", {"delayTime": 2}), dev_note=False)
    assert _trace(passes, [True, True, True]) == [True, True, True]
    delays = import_cdl_json(
        _doc("TrueDelay", {"delayTime": 2, "delayOnInit": True}), dev_note=False
    )
    assert _trace(delays, [True, True, True]) == [False, False, True]


def test_true_delay_late_rise_after_false_start_still_waits() -> None:
    """A rise after enable must not ride the start-up OneShot past On Delay."""
    b = import_cdl_json(_doc("TrueDelay", {"delayTime": 2}), dev_note=False)
    assert str(b._components["b__shot"]["properties"]["time"]) == "1"
    # Start false (OneShot arms with u false), then rise — full 2 s delay.
    assert _trace(b, [False, True, True, True]) == [False, False, False, True]


def test_true_delay_commissioning_accepts_both_delay_on_init_flags() -> None:
    import_cdl_json(_doc("TrueDelay", {"delayTime": 2}), policy=ExportPolicy.COMMISSIONING)
    import_cdl_json(
        _doc("TrueDelay", {"delayTime": 2, "delayOnInit": True}),
        policy=ExportPolicy.COMMISSIONING,
    )


@pytest.mark.parametrize("delay_on_init", [False, True])
def test_true_delay_zero_and_millisecond_edge_cases(delay_on_init: bool) -> None:
    # RelTime stores whole ms. round(0.0005*1000) is 0 (half-even), so 0.4–0.5 ms
    # cannot be represented; 0.6 ms rounds to 1.
    zero = import_cdl_json(
        _doc("TrueDelay", {"delayTime": 0, "delayOnInit": delay_on_init}),
        dev_note=False,
    )
    assert zero._components["b"]["type"] == "kitControl:BooleanDelay"
    assert str(zero._components["b"]["properties"]["onDelay"]) == "0"
    built = import_cdl_json(
        _doc("TrueDelay", {"delayTime": 0.0006, "delayOnInit": delay_on_init}),
        dev_note=False,
    )
    if delay_on_init:
        assert str(built._components["b"]["properties"]["onDelay"]) == "1"
    else:
        assert "b__td" in built._components
        assert str(built._components["b__td"]["properties"]["onDelay"]) == "1"
    for delay_s in (0.0004, 0.0005):
        with pytest.raises(ValueError, match="below Niagara RelTime resolution"):
            import_cdl_json(
                _doc("TrueDelay", {"delayTime": delay_s, "delayOnInit": delay_on_init}),
                dev_note=False,
            )
    import_cdl_json(
        _doc("TrueDelay", {"delayTime": 2, "delayOnInit": delay_on_init}),
        policy=ExportPolicy.COMMISSIONING,
    )


def test_true_false_hold_holds_both_edges() -> None:
    b = import_cdl_json(
        _doc("TrueFalseHold", {"trueHoldDuration": 3, "falseHoldDuration": 2}),
        dev_note=False,
    )
    types = {c["type"] for c in b._components.values()}
    assert types <= {
        "kitControl:OneShot", "kitControl:Not", "kitControl:And", "kitControl:Or",
        "control:BooleanWritable",
    }, types
    # t=0 starts a false hold (u false); u rises at 2 -> true at 2, held to 5.
    u = [False, False, True, False, False, False, True, True, False, False, False]
    assert _trace(b, u) == [
        False, False, True, True, True, False, False, True, True, True, False
    ]


def test_elementary_logical_timer_fixture_uses_t_seconds() -> None:
    path = (
        Path(__file__).resolve().parents[2]
        / "examples/cdl_bogs/sources/elementary/logical_timer.json"
    )
    doc = json.loads(path.read_text())
    params = doc["blocks"][0]["parameters"]
    assert params == {"t": 30}
    b = import_cdl_json(doc, dev_note=False)
    assert str(b._components["t"]["properties"]["onDelay"]) == "30000"
    graph = timed_graph_from_builder(b)
    graph.reset(0.0)
    passed = []
    for i in range(35):
        if i:
            graph.advance(1.0)
        passed.append(bool(graph.evaluate({"u": True})["t"]["out"]))
    assert passed == [False] * 30 + [True] * 5


def test_timer_passed_stays_stock_boolean_delay() -> None:
    b = import_cdl_json(_doc("Timer", {"t": 2}, out_port="passed"), dev_note=False)
    assert b._components["b"]["type"] == "kitControl:BooleanDelay"
    assert _trace(b, [True, True, True, False, True]) == [False, False, True, False, False]


def test_timer_y_uses_offline_elapsed(tmp_path) -> None:
    doc = {
        "name": "timer_y",
        "inputs": [{"name": "u", "type": "boolean"}],
        "outputs": [
            {"name": "y", "type": "real"},
            {"name": "passed", "type": "boolean"},
        ],
        "blocks": [{"id": "b", "class": f"{L}.Timer", "parameters": {"t": 2}}],
        "connections": [
            {"from": "u", "to": "b.u"},
            {"from": "b.y", "to": "y"},
            {"from": "b.passed", "to": "passed"},
        ],
    }
    b = import_cdl_json(doc, dev_note=False)
    assert b._components["b"]["type"] == "cdlSim:Timer"
    graph = timed_graph_from_builder(b)
    graph.reset(0.0)

    out = graph.evaluate({"u": True})
    assert out["b"]["y"] == pytest.approx(0.0)
    assert out["b"]["passed"] is False
    graph.advance(1.0)

    out = graph.evaluate({"u": True})
    assert out["b"]["y"] == pytest.approx(1.0)
    assert out["b"]["passed"] is False
    graph.advance(1.0)

    out = graph.evaluate({"u": True})
    assert out["b"]["y"] == pytest.approx(2.0)
    assert out["b"]["passed"] is True
    graph.advance(1.0)

    out = graph.evaluate({"u": False})
    assert out["b"]["y"] == pytest.approx(0.0)
    assert out["b"]["passed"] is False

    with pytest.raises(ValueError, match="cdlSim"):
        b.save(str(tmp_path / "timer_y.bog"))


def _latch_doc() -> dict:
    return {
        "name": "latch",
        "inputs": [{"name": "u", "type": "boolean"}, {"name": "clr", "type": "boolean"}],
        "outputs": [{"name": "y", "type": "boolean"}],
        "blocks": [{"id": "lat", "class": f"{L}.Latch", "parameters": {}}],
        "connections": [
            {"from": "u", "to": "lat.u"},
            {"from": "clr", "to": "lat.clr"},
            {"from": "lat", "to": "y"},
        ],
    }


def _cdl_latch(us: list[bool], cs: list[bool]) -> list[bool]:
    """CDL v14 Latch: y = not clr and u at start and whenever u or clr rises."""
    out, y, pu, pc = [], False, False, False
    for i, (u, c) in enumerate(zip(us, cs, strict=True)):
        if i == 0 or (u and not pu) or (c and not pc):
            y = (not c) and u
        out.append(y)
        pu, pc = u, c
    return out


def test_latch_is_stock_set_clear_loop() -> None:
    b = import_cdl_json(_latch_doc(), dev_note=False)
    types = {n: c["type"] for n, c in b._components.items()}
    assert types["lat"] == "kitControl:And"
    assert "kitControl:BooleanLatch" not in types.values()
    links = {(lk["source_name"], lk["target_name"], lk["target_slot"]) for lk in b._links}
    assert ("clr", "lat__notClr", "in") in links
    assert ("clr", "lat__clrRise", "in") in links
    assert ("u", "lat__edge", "in") in links
    assert ("u", "lat__armU", "inB") in links
    assert ("u", "lat__stickyHold", "inB") in links
    assert ("clr", "lat__arm", "inB") in links
    assert ("clr", "lat__blkSet", "inB") in links
    assert ("lat", "lat__hold", "inB") in links


def test_latch_sets_after_clr_pulse_when_u_rises_from_false() -> None:
    """A station-length clr OneShot must not block a fresh u rising edge when u was low."""
    b = import_cdl_json(_latch_doc(), dev_note=False)
    b._sim_properties["lat__clrRise"]["timed"] = True
    b._components["lat__clrRise"]["properties"] = {"time": 5000}
    graph = timed_graph_from_builder(b)
    graph.reset(0.0)
    trace = [
        (False, True),
        (False, False),
        (True, False),
        (True, False),
    ]
    expected = [False, False, True, True]
    got = []
    for i, (u, c) in enumerate(trace):
        if i:
            graph.advance(1.0)
        got.append(bool(graph.evaluate({"u": u, "clr": c})["lat"]["out"]))
    assert got == expected


def test_latch_does_not_set_when_clr_falls_on_tainted_u_edge() -> None:
    """If clr was high during a station-length u OneShot, clr falling must not set y."""
    b = import_cdl_json(_latch_doc(), dev_note=False)
    b._sim_properties["lat__edge"]["timed"] = True
    b._components["lat__edge"]["properties"] = {"time": 5000}
    graph = timed_graph_from_builder(b)
    graph.reset(0.0)
    trace = [(True, False), (True, True), (False, True), (True, True), (True, False)]
    expected = [True, False, False, False, False]
    got = []
    for i, (u, c) in enumerate(trace):
        if i:
            graph.advance(1.0)
        got.append(bool(graph.evaluate({"u": u, "clr": c})["lat"]["out"]))
    assert got == expected


def test_latch_does_not_reassert_during_station_length_u_edge() -> None:
    """A OneShot(u) pulse longer than a clr pulse must not set y again when clr falls."""
    b = import_cdl_json(_latch_doc(), dev_note=False)
    b._sim_properties["lat__edge"]["timed"] = True
    b._components["lat__edge"]["properties"] = {"time": 5000}
    graph = timed_graph_from_builder(b)
    graph.reset(0.0)
    trace = [(True, False), (True, True), (True, False), (True, False)]
    expected = [True, False, False, False]
    got = []
    for i, (u, c) in enumerate(trace):
        if i:
            graph.advance(1.0)
        got.append(bool(graph.evaluate({"u": u, "clr": c})["lat"]["out"]))
    assert got == expected


def test_latch_matches_cdl_on_random_traces() -> None:
    import random

    rng = random.Random(7)
    b = import_cdl_json(_latch_doc(), dev_note=False)
    for _ in range(100):
        us = [rng.random() < 0.5 for _ in range(25)]
        cs = [rng.random() < 0.3 for _ in range(25)]
        graph = timed_graph_from_builder(b)
        graph.reset(0.0)
        got = []
        for i, (u, c) in enumerate(zip(us, cs, strict=True)):
            if i:
                graph.advance(1.0)
            got.append(bool(graph.evaluate({"u": u, "clr": c})["lat"]["out"]))
        assert got == _cdl_latch(us, cs), (us, cs)


def test_not_of_a_source_does_not_fire_a_held_one_shot_at_start() -> None:
    """A Not between a source and a self-holding loop must not glitch at t=0."""
    doc = _latch_doc()
    doc["blocks"].append({"id": "inv", "class": f"{L}.Not", "parameters": {}})
    doc["connections"] = [
        {"from": "u", "to": "inv.u"},
        {"from": "inv", "to": "lat.u"},
        {"from": "clr", "to": "lat.clr"},
        {"from": "lat", "to": "y"},
    ]
    b = import_cdl_json(doc, dev_note=False)
    graph = timed_graph_from_builder(b)
    graph.reset(0.0)
    assert graph.evaluate({"u": True, "clr": False})["lat"]["out"] is False


def test_sample_trigger_saves_as_stock_and_is_refused_in_commissioning(tmp_path) -> None:
    doc = {
        "name": "trig",
        "inputs": [],
        "outputs": [{"name": "y", "type": "boolean"}],
        "blocks": [
            {
                "id": "samTri",
                "class": f"{L}.Sources.SampleTrigger",
                "parameters": {"period": 120, "shift": 0},
            }
        ],
        "connections": [{"from": "samTri", "to": "y"}],
    }
    b = import_cdl_json(doc, dev_note=False)
    types = {n: c["type"] for n, c in b._components.items()}
    assert types["samTri"] == "kitControl:OneShot"
    assert types["samTri__clk"] == "kitControl:MultiVibrator"
    b.save(str(tmp_path / "trig.bog"))
    with pytest.raises(ValueError, match="SampleTrigger"):
        import_cdl_json(doc, policy=ExportPolicy.COMMISSIONING)
