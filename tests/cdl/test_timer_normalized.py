"""Timer.y vs passed normalization and offline types (#124)."""

from bog_builder.cdl import import_cdl_json, normalize_cdl_graph
from bog_builder.cdl.timed_simulator import timed_graph_from_builder

CDL = "Buildings.Controls.OBC.CDL.Logical."


def _timer_doc(connections):
    return {
        "name": "t",
        "inputs": [{"name": "u", "type": "boolean", "default": False}],
        "outputs": [{"name": "y", "type": "boolean"}],
        "blocks": [
            {"id": "tim", "class": CDL + "Timer", "parameters": {"t": 1.0}},
            {"id": "pre", "class": CDL + "Pre", "parameters": {}},
        ],
        "connections": connections,
    }


def test_bare_timer_source_not_coerced_to_y():
    doc = _timer_doc(
        [
            {"from": "u", "to": "tim.u"},
            {"from": "tim", "to": "pre.u"},
            {"from": "pre.y", "to": "y"},
        ]
    )
    norm = normalize_cdl_graph(doc)
    assert {"from": "tim", "to": "pre.u"} in norm["connections"]
    assert not any(c["from"] == "tim.y" for c in norm["connections"])


def test_explicit_timer_y_and_passed_preserved():
    doc = _timer_doc(
        [
            {"from": "u", "to": "tim.u"},
            {"from": "tim.y", "to": "pre.u"},
        ]
    )
    norm = normalize_cdl_graph(doc)
    assert {"from": "tim.y", "to": "pre.u"} in norm["connections"]


def test_timer_ports_offline_types():
    doc = _timer_doc([{"from": "u", "to": "tim.u"}, {"from": "tim.passed", "to": "y"}])
    builder = import_cdl_json(doc, policy="exploratory", dev_note=False)
    assert builder._components["tim"]["type"] == "kitControl:BooleanDelay"
    doc2 = {
        "name": "timer_y",
        "inputs": [{"name": "u", "type": "boolean", "default": False}],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [
            {"id": "tim", "class": CDL + "Timer", "parameters": {"t": 1.0}},
            {
                "id": "gain",
                "class": "Buildings.Controls.OBC.CDL.Reals.MultiplyByParameter",
                "parameters": {"k": 1.0},
            },
        ],
        "connections": [
            {"from": "u", "to": "tim.u"},
            {"from": "tim.y", "to": "gain.u"},
            {"from": "gain.y", "to": "y"},
        ],
    }
    builder2 = import_cdl_json(doc2, policy="exploratory", dev_note=False)
    assert builder2._components["tim"]["type"] == "cdlSim:Timer"


def test_logical_pre_same_time_events_do_not_raise():
    doc = {
        "name": "pre_hold",
        "inputs": [{"name": "u", "type": "boolean", "default": False}],
        "outputs": [{"name": "y", "type": "boolean"}],
        "blocks": [{"id": "pre", "class": CDL + "Pre", "parameters": {}}],
        "connections": [{"from": "u", "to": "pre.u"}, {"from": "pre.y", "to": "y"}],
    }
    builder = import_cdl_json(doc, policy="exploratory", dev_note=False)
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    for u in (True, False, True):
        graph.evaluate({"u": u})
        graph.advance(0.0)
    graph.advance(1.0)
    assert isinstance(graph.evaluate({"u": False})["pre"]["out"], bool)