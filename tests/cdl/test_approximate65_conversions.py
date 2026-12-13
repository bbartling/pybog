"""Qualify the four Conversions rows of the original 65 approximate set.

These lowerings already emit stock kitControl and pass commissioning. The
checks lock nondefault parameters, IntegerToReal identity, RealToInteger
half-away rounding, and archive types so the 65-class tracker can count them
qualified without reclassifying them as exact.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from bog_builder.cdl import Fidelity, MappingKind, import_cdl_json, lookup_cdl_mapping
from bog_builder.cdl.timed_simulator import timed_graph_from_builder

REPO = Path(__file__).resolve().parents[2]
SOURCES = REPO / "examples" / "cdl_bogs" / "sources" / "elementary"
CDL = "Buildings.Controls.OBC.CDL"


def _doc(cls: str, params: dict, u_type: str, u_port: str = "u") -> dict:
    return {
        "name": "conv",
        "inputs": [{"name": "u", "type": u_type}],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [{"id": "c", "class": f"{CDL}.{cls}", "parameters": params}],
        "connections": [{"from": "u", "to": f"c.{u_port}"}, {"from": "c", "to": "y"}],
    }


def _eval(doc: dict, u) -> float:
    graph = timed_graph_from_builder(import_cdl_json(doc, policy="commissioning", dev_note=False))
    graph.reset(0.0)
    return float(graph.evaluate({"u": u})["c"]["out"])


CONVERSIONS = (
    "Conversions.BooleanToInteger",
    "Conversions.BooleanToReal",
    "Conversions.IntegerToReal",
    "Conversions.RealToInteger",
)


@pytest.mark.parametrize("short", CONVERSIONS)
def test_conversion_mapping_stays_approximate(short: str) -> None:
    mapping = lookup_cdl_mapping(f"{CDL}.{short}")
    assert mapping is not None
    assert mapping.kind is MappingKind.APPROXIMATE


@pytest.mark.parametrize("short", CONVERSIONS)
def test_conversion_commissions_as_stock(short: str, tmp_path: Path) -> None:
    u_type = "boolean" if "Boolean" in short else "real"
    builder = import_cdl_json(
        _doc(short, {}, u_type), policy="commissioning", dev_note=False
    )
    assert builder.export_diagnostics
    assert all(d.fidelity is Fidelity.STOCK and not d.blocking for d in builder.export_diagnostics)
    out = tmp_path / f"{short.replace('.', '_')}.bog"
    builder.save(str(out))
    assert out.is_file()


def test_boolean_to_integer_nondefault_parameters() -> None:
    doc = _doc("Conversions.BooleanToInteger", {"integerTrue": 3, "integerFalse": -1}, "boolean")
    assert _eval(doc, True) == 3.0
    assert _eval(doc, False) == -1.0
    builder = import_cdl_json(doc, policy="commissioning", dev_note=False)
    assert builder._components["c"]["type"] == "kitControl:NumericSwitch"
    assert builder._components["c__true"]["properties"]["value"] == 3.0
    assert builder._components["c__false"]["properties"]["value"] == -1.0


def test_boolean_to_real_defaults_and_parameters() -> None:
    default = _doc("Conversions.BooleanToReal", {}, "boolean")
    assert _eval(default, True) == 1.0
    assert _eval(default, False) == 0.0
    custom = _doc("Conversions.BooleanToReal", {"realTrue": 0.5, "realFalse": -2.0}, "boolean")
    assert _eval(custom, True) == 0.5
    assert _eval(custom, False) == -2.0


@pytest.mark.parametrize("u", [-7.0, 0.0, 1.0, 42.0])
def test_integer_to_real_is_identity(u: float) -> None:
    doc = _doc("Conversions.IntegerToReal", {}, "real")
    assert _eval(doc, u) == u
    builder = import_cdl_json(doc, policy="commissioning", dev_note=False)
    assert builder._components["c"]["type"] == "kitControl:Multiply"
    assert builder._components["c__k"]["properties"]["value"] == 1.0


@pytest.mark.parametrize(("u", "expected"), [(2.5, 3.0), (-2.5, -3.0), (-0.4, 0.0), (0.6, 1.0)])
def test_real_to_integer_half_away_from_zero(u: float, expected: float) -> None:
    assert _eval(_doc("Conversions.RealToInteger", {}, "real"), u) == expected


@pytest.mark.parametrize(
    "stem",
    ["conversion_boolean_to_integer", "conversion_boolean_to_real", "conversion_real_to_integer"],
)
def test_elementary_conversion_sources_commission(stem: str, tmp_path: Path) -> None:
    document = json.loads((SOURCES / f"{stem}.json").read_text(encoding="utf-8"))
    builder = import_cdl_json(document, policy="commissioning", dev_note=False)
    assert all(not d.blocking for d in builder.export_diagnostics)
    builder.save(str(tmp_path / f"{stem}.bog"))
