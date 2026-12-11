"""Reals.Sources.CalendarTime: offline multi-output calendar fields."""

from __future__ import annotations

import pytest

from bog_builder.cdl import import_cdl_json
from bog_builder.cdl.mapping import coverage_summary, lookup_cdl_mapping, unmapped_cdl_classes
from bog_builder.cdl.timed_simulator import timed_graph_from_builder

CDL = "Buildings.Controls.OBC.CDL.Reals.Sources.CalendarTime"


def _doc() -> dict:
    return {
        "name": "calendar_time",
        "inputs": [],
        "outputs": [
            {"name": "year", "type": "real"},
            {"name": "month", "type": "real"},
            {"name": "day", "type": "real"},
            {"name": "weekDay", "type": "real"},
        ],
        "blocks": [
            {
                "id": "cal",
                "class": CDL,
                "parameters": {"zerTim": "UnixTimeStamp", "offset": 0.0},
            }
        ],
        "connections": [
            {"from": "cal.year", "to": "year"},
            {"from": "cal.month", "to": "month"},
            {"from": "cal.day", "to": "day"},
            {"from": "cal.weekDay", "to": "weekDay"},
        ],
    }


def test_calendar_time_is_mapped_offline() -> None:
    assert CDL not in unmapped_cdl_classes()
    mapping = lookup_cdl_mapping(CDL)
    assert mapping is not None and mapping.offline_only
    assert mapping.kitcontrol_type == "cdlSim:CalendarTime"
    summary = coverage_summary()
    assert summary["mapped"] >= 122
    assert summary["unsupported"] <= 10


def test_calendar_time_unix_epoch_fields() -> None:
    builder = import_cdl_json(_doc())
    assert builder._components["cal"]["type"] == "cdlSim:CalendarTime"
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    out = graph.evaluate({})
    # t=0 with UnixTimeStamp → 1970-01-01 Thursday (weekDay 4)
    assert out["cal"]["year"] == pytest.approx(1970.0)
    assert out["cal"]["month"] == pytest.approx(1.0)
    assert out["cal"]["day"] == pytest.approx(1.0)
    assert out["cal"]["weekDay"] == pytest.approx(4.0)
    assert out["year"]["out"] == pytest.approx(1970.0)


def test_calendar_time_cannot_save(tmp_path) -> None:
    with pytest.raises(ValueError, match="cdlSim"):
        import_cdl_json(_doc()).save(str(tmp_path / "cal.bog"))
