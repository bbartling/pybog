"""CDL v14 port names: Line points and PID setpoint/measurement inputs."""

from __future__ import annotations

import pytest

from bog_builder.cdl import import_cdl_json
from bog_builder.cdl.export_policy import ExportPolicy
from bog_builder.cdl.timed_simulator import timed_graph_from_builder

LINE = "Buildings.Controls.OBC.CDL.Reals.Line"


def _line_doc(limit_below: bool = True) -> dict:
    names = ["u", "x1", "f1", "x2", "f2"]
    return {
        "name": "LinePorts",
        "inputs": [{"name": n, "type": "real"} for n in names],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [
            {
                "id": "lin",
                "class": LINE,
                "parameters": {"limitBelow": limit_below, "limitAbove": True},
            }
        ],
        "connections": [{"from": n, "to": f"lin.{n}"} for n in names]
        + [{"from": "lin.y", "to": "y"}],
    }


def _targets(builder, comp: str) -> dict[str, str]:
    return {
        link["target_slot"]: link["source_name"]
        for link in builder._links
        if link["target_name"] == comp
    }


def test_line_points_link_to_reset_limit_slots() -> None:
    builder = import_cdl_json(_line_doc(), dev_note=False)
    assert _targets(builder, "lin") == {
        "inA": "u",
        "inputLowLimit": "x1",
        "outputLowLimit": "f1",
        "inputHighLimit": "x2",
        "outputHighLimit": "f2",
    }


@pytest.mark.parametrize(
    ("u", "expected"),
    [(40.0, 0.11), (10.0, 0.15), (80.0, 0.05)],
)
def test_line_replay_matches_cdl_line(u: float, expected: float) -> None:
    builder = import_cdl_json(_line_doc(), dev_note=False)
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    values = graph.evaluate({"u": u, "x1": 20.0, "f1": 0.15, "x2": 70.0, "f2": 0.05})
    assert float(values["lin"]["out"]) == pytest.approx(expected, abs=1e-12)


def test_line_without_lower_limit_is_blocked_in_commissioning() -> None:
    builder = import_cdl_json(_line_doc(limit_below=False), dev_note=False)
    msgs = [d.message for d in builder.export_diagnostics if d.blocking]
    assert any("limitBelow=false" in m for m in msgs)
    with pytest.raises(ValueError, match="limitBelow"):
        import_cdl_json(
            _line_doc(limit_below=False), policy=ExportPolicy.COMMISSIONING, dev_note=False
        )


@pytest.mark.parametrize(
    "cdl_class",
    [
        "Buildings.Controls.OBC.CDL.Reals.PID",
        "Buildings.Controls.OBC.CDL.Reals.LimPID",
    ],
)
def test_pid_setpoint_and_measurement_ports(cdl_class: str) -> None:
    doc = {
        "name": "PidPorts",
        "inputs": [{"name": "TSet", "type": "real"}, {"name": "TMea", "type": "real"}],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [{"id": "con", "class": cdl_class, "parameters": {"k": 0.5, "Ti": 60}}],
        "connections": [
            {"from": "TSet", "to": "con.u_s"},
            {"from": "TMea", "to": "con.u_m"},
            {"from": "con.y", "to": "y"},
        ],
    }
    builder = import_cdl_json(doc, dev_note=False)
    loop = "con__pid" if cdl_class.endswith("LimPID") else "con"
    assert _targets(builder, loop) == {"setpoint": "TSet", "controlledVariable": "TMea"}