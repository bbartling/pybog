"""Reals/Integers.Sources.Pulse: offline cdlSim numeric pulse sources."""

from __future__ import annotations

import pytest

from bog_builder.cdl import import_cdl_json
from bog_builder.cdl.mapping import coverage_summary, lookup_cdl_mapping, unmapped_cdl_classes
from bog_builder.cdl.timed_simulator import timed_graph_from_builder

REAL = "Buildings.Controls.OBC.CDL.Reals.Sources.Pulse"
INT = "Buildings.Controls.OBC.CDL.Integers.Sources.Pulse"


def _doc(cdl: str, *, amplitude: float = 1.0, width: float = 0.5, period: float = 2.0) -> dict:
    return {
        "name": "sources_pulse",
        "inputs": [],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [
            {
                "id": "pul",
                "class": cdl,
                "parameters": {
                    "amplitude": amplitude,
                    "width": width,
                    "period": period,
                    "shift": 0.0,
                    "offset": 0.0,
                },
            }
        ],
        "connections": [{"from": "pul.y", "to": "y"}],
    }


@pytest.mark.parametrize("cdl", [REAL, INT])
def test_numeric_pulse_is_mapped_offline(cdl: str) -> None:
    assert cdl not in unmapped_cdl_classes()
    mapping = lookup_cdl_mapping(cdl)
    assert mapping is not None and mapping.offline_only
    assert mapping.kitcontrol_type == "cdlSim:NumericPulseSource"
    summary = coverage_summary()
    assert summary["total"] == 132
    assert summary["mapped"] >= 117
    assert summary["unsupported"] <= 15


def test_real_pulse_high_then_low() -> None:
    builder = import_cdl_json(_doc(REAL, amplitude=2.0, width=0.5, period=2.0))
    assert builder._components["pul"]["type"] == "cdlSim:NumericPulseSource"
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    assert graph.evaluate({})["pul"]["out"] == pytest.approx(2.0)
    graph.advance(0.9)
    assert graph.evaluate({})["pul"]["out"] == pytest.approx(2.0)
    graph.advance(0.2)  # t=1.1 > width*period=1.0
    assert graph.evaluate({})["pul"]["out"] == pytest.approx(0.0)


def test_integer_pulse_cannot_save(tmp_path) -> None:
    builder = import_cdl_json(_doc(INT))
    with pytest.raises(ValueError, match="cdlSim"):
        builder.save(str(tmp_path / "int_pulse.bog"))
