"""Routing blocks (scalar replicators, extractors) and the PIDWithReset trigger."""

from __future__ import annotations

import pytest

from bog_builder.cdl import import_cdl_json
from bog_builder.cdl.export_policy import CommissioningExportError
from bog_builder.cdl.timed_simulator import timed_graph_from_builder

R = "Buildings.Controls.OBC.CDL.Routing"


def _extractor_doc(cls: str = "RealExtractor", nin: int = 3) -> dict:
    ins = [{"name": f"a{i}", "type": "real"} for i in range(1, nin + 1)]
    return {
        "name": "extract",
        "inputs": ins + [{"name": "index", "type": "real"}],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [{"id": "ext", "class": f"{R}.{cls}", "parameters": {"nin": nin}}],
        "connections": [{"from": f"a{i}", "to": f"ext.u{i}"} for i in range(1, nin + 1)]
        + [{"from": "index", "to": "ext.index"}, {"from": "ext.y", "to": "y"}],
    }


@pytest.mark.parametrize("cls", ["RealExtractor", "IntegerExtractor"])
def test_extractor_is_stock_and_clamps_index_like_cdl(cls: str) -> None:
    b = import_cdl_json(_extractor_doc(cls), policy="commissioning", dev_note=False)
    assert b._components["ext"]["type"] == "kitControl:NumericSelect"
    graph = timed_graph_from_builder(b)
    graph.reset(0.0)
    vals = {"a1": 10.0, "a2": 20.0, "a3": 30.0}
    got = [graph.evaluate({**vals, "index": i})["ext"]["out"] for i in (-2, 0, 1, 2, 3, 4, 9)]
    # CDL takes the element with the nearest valid index when out of range.
    assert got == [10.0, 10.0, 10.0, 20.0, 30.0, 30.0, 30.0]


def test_extractor_with_more_than_ten_inputs_is_refused() -> None:
    with pytest.raises(ValueError, match="NumericSelect"):
        import_cdl_json(_extractor_doc(nin=11), dev_note=False)


@pytest.mark.parametrize(
    ("cls", "kind"),
    [
        ("BooleanScalarReplicator", "boolean"),
        ("RealScalarReplicator", "real"),
        ("IntegerScalarReplicator", "real"),
    ],
)
def test_scalar_replicator_folds_into_links(cls: str, kind: str, tmp_path) -> None:
    doc = {
        "name": "rep",
        "inputs": [{"name": "u", "type": kind}],
        "outputs": [{"name": f"y{i}", "type": kind} for i in (1, 2, 3)],
        "blocks": [
            {"id": "rep", "class": f"{R}.{cls}", "parameters": {"nout": 2}},
            {"id": "rep2", "class": f"{R}.{cls}", "parameters": {"nout": 1}},
        ],
        "connections": [
            {"from": "u", "to": "rep.u"},
            {"from": "rep.y1", "to": "y1"},
            {"from": "rep.y2", "to": "rep2.u"},  # chained replicators
            {"from": "rep2.y1", "to": "y2"},
            {"from": "rep.y1", "to": "y3"},
        ],
    }
    b = import_cdl_json(doc, policy="commissioning", dev_note=False)
    assert "rep" not in b._components and "rep2" not in b._components
    links = {(link["source_name"], link["target_name"]) for link in b._links}
    assert {("u", "y1"), ("u", "y2"), ("u", "y3")} <= links
    b.save(str(tmp_path / "rep.bog"))


def test_unconnected_replicator_is_an_error() -> None:
    doc = {
        "name": "rep",
        "inputs": [],
        "outputs": [{"name": "y", "type": "boolean"}],
        "blocks": [{"id": "rep", "class": f"{R}.BooleanScalarReplicator", "parameters": {"nout": 1}}],
        "connections": [{"from": "rep.y1", "to": "y"}],
    }
    with pytest.raises(ValueError, match="not connected"):
        import_cdl_json(doc, dev_note=False)


def _pid_reset_doc() -> dict:
    return {
        "name": "pid",
        "inputs": [
            {"name": "sp", "type": "real"},
            {"name": "m", "type": "real"},
            {"name": "trg", "type": "boolean"},
        ],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [
            {
                "id": "pid",
                "class": "Buildings.Controls.OBC.CDL.Reals.PIDWithReset",
                "parameters": {"controllerType": "PI", "k": 1.0, "Ti": 60.0},
            }
        ],
        "connections": [
            {"from": "sp", "to": "pid.u_s"},
            {"from": "m", "to": "pid.u_m"},
            {"from": "trg", "to": "pid.trigger"},
            {"from": "pid.y", "to": "y"},
        ],
    }


def test_pid_with_reset_trigger_is_not_wired_and_is_reported() -> None:
    b = import_cdl_json(_pid_reset_doc(), dev_note=False)
    assert not [link for link in b._links if link["source_name"] == "trg"]
    messages = [d.message for d in b.export_diagnostics if d.block_id == "pid"]
    assert any("trigger/y_reset are not exported" in m for m in messages)


def test_pid_with_reset_is_refused_in_commissioning() -> None:
    with pytest.raises(CommissioningExportError, match="trigger/y_reset are not exported"):
        import_cdl_json(_pid_reset_doc(), policy="commissioning", dev_note=False)
