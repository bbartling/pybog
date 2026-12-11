"""Utilities.SunRiseSet: offline next sunrise/sunset and sunUp."""

from __future__ import annotations

import math

import pytest

from bog_builder.cdl import import_cdl_json
from bog_builder.cdl.mapping import coverage_summary, lookup_cdl_mapping, unmapped_cdl_classes
from bog_builder.cdl.timed_simulator import timed_graph_from_builder

CDL = "Buildings.Controls.OBC.CDL.Utilities.SunRiseSet"

# San Francisco approx (Buildings validation uses similar)
_LAT = 37.7749 * math.pi / 180.0
_LON = -122.4194 * math.pi / 180.0
_TIM_ZON = -8.0 * 3600.0


def _doc() -> dict:
    return {
        "name": "sun",
        "inputs": [],
        "outputs": [
            {"name": "nextSunRise", "type": "real"},
            {"name": "nextSunSet", "type": "real"},
            {"name": "sunUp", "type": "boolean"},
        ],
        "blocks": [
            {
                "id": "srs",
                "class": CDL,
                "parameters": {"lat": _LAT, "lon": _LON, "timZon": _TIM_ZON},
            }
        ],
        "connections": [
            {"from": "srs.nextSunRise", "to": "nextSunRise"},
            {"from": "srs.nextSunSet", "to": "nextSunSet"},
            {"from": "srs.sunUp", "to": "sunUp"},
        ],
    }


def test_sun_rise_set_is_mapped_offline() -> None:
    assert CDL not in unmapped_cdl_classes()
    mapping = lookup_cdl_mapping(CDL)
    assert mapping is not None and mapping.offline_only
    assert mapping.kitcontrol_type == "cdlSim:SunRiseSet"
    summary = coverage_summary()
    assert summary["mapped"] >= 124
    assert summary["unsupported"] <= 8


def test_sun_rise_set_sf_midwinter_fields() -> None:
    builder = import_cdl_json(_doc())
    assert builder._components["srs"]["type"] == "cdlSim:SunRiseSet"
    graph = timed_graph_from_builder(builder)
    # ~2020-01-01 UTC midnight as civil-ish epoch for reproducible fields
    t0 = 1_577_836_800.0
    graph.reset(t0)
    out = graph.evaluate({})
    rise = out["srs"]["nextSunRise"]
    sunset = out["srs"]["nextSunSet"]
    assert rise > t0
    assert sunset > t0
    # Within a day of start for SF midwinter
    assert rise - t0 < 86400.0
    assert abs(sunset - rise) < 86400.0
    # sunUp is true when next sunset is before next sunrise (sun currently up)
    assert isinstance(out["srs"]["sunUp"], bool)
    assert out["nextSunRise"]["out"] == pytest.approx(rise)


def test_sun_rise_set_advances_after_event() -> None:
    builder = import_cdl_json(_doc())
    graph = timed_graph_from_builder(builder)
    t0 = 1_577_836_800.0
    graph.reset(t0)
    first = graph.evaluate({})
    rise0 = first["srs"]["nextSunRise"]
    graph.advance(rise0 - t0 + 1.0)
    second = graph.evaluate({})
    assert second["srs"]["nextSunRise"] > rise0


def test_sun_rise_set_cannot_save(tmp_path) -> None:
    with pytest.raises(ValueError, match="cdlSim"):
        import_cdl_json(_doc()).save(str(tmp_path / "sun.bog"))
