"""Offline qualification for approximate-65 rows that do not need a station.

Workbench-gated timing, psychrometrics, derivative, ramp, modulo sign, PID Td,
and Assert stay out of this file. Integer arithmetic that fits in StatusNumeric
is checked here; 32-bit wrap is recorded as a remaining gap.
"""

from __future__ import annotations

import pytest

from bog_builder.cdl import CommissioningExportError, Fidelity, import_cdl_json
from bog_builder.cdl.timed_simulator import timed_graph_from_builder

CDL = "Buildings.Controls.OBC.CDL"
INT32_MAX = 2_147_483_647


def _commission(doc: dict):
    return import_cdl_json(doc, policy="commissioning", dev_note=False)


def _eval(doc: dict, external: dict, out: str = "y"):
    builder = _commission(doc)
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    return graph.evaluate(external)[out]["out"], builder


def _unary(cls: str, params: dict, u, u_type: str = "real"):
    doc = {
        "name": "u1",
        "inputs": [{"name": "u", "type": u_type}],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [{"id": "b", "class": f"{CDL}.{cls}", "parameters": params}],
        "connections": [{"from": "u", "to": "b.u"}, {"from": "b", "to": "y"}],
    }
    return _eval(doc, {"u": u})


def _binary(cls: str, u1, u2, *, u1_type: str = "real", u2_type: str = "real"):
    doc = {
        "name": "b2",
        "inputs": [
            {"name": "u1", "type": u1_type},
            {"name": "u2", "type": u2_type},
        ],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [{"id": "b", "class": f"{CDL}.{cls}"}],
        "connections": [
            {"from": "u1", "to": "b.u1"},
            {"from": "u2", "to": "b.u2"},
            {"from": "b", "to": "y"},
        ],
    }
    return _eval(doc, {"u1": u1, "u2": u2})


@pytest.mark.parametrize(
    ("cls", "u1", "u2", "expected"),
    [
        ("Integers.Equal", 3, 3, True),
        ("Integers.Equal", 3, 4, False),
        ("Integers.Greater", 4, 3, True),
        ("Integers.Greater", 3, 3, False),
        ("Integers.GreaterEqual", 3, 3, True),
        ("Integers.Less", 2, 3, True),
        ("Integers.Less", 3, 3, False),
        ("Integers.LessEqual", 3, 3, True),
        ("Integers.Max", 2, 9, 9.0),
        ("Integers.Min", 2, 9, 2.0),
        ("Integers.Add", -4, 9, 5.0),
        ("Integers.Subtract", 9, 4, 5.0),
        ("Integers.Multiply", -3, 5, -15.0),
        ("Logical.Nand", True, True, False),
        ("Logical.Nand", True, False, True),
        ("Logical.Nor", False, False, True),
        ("Logical.Nor", True, False, False),
    ],
)
def test_stock_binary_commissioning(cls, u1, u2, expected) -> None:
    u_type = "boolean" if cls.startswith("Logical") else "real"
    y, builder = _binary(cls, u1, u2, u1_type=u_type, u2_type=u_type)
    assert y == expected
    assert all(d.fidelity is Fidelity.STOCK and not d.blocking for d in builder.export_diagnostics)


@pytest.mark.parametrize(
    ("cls", "t", "u", "expected"),
    [
        ("Integers.GreaterThreshold", 2, 3, True),
        ("Integers.GreaterThreshold", 2, 2, False),
        ("Integers.GreaterEqualThreshold", 2, 2, True),
        ("Integers.LessThreshold", 2, 2, False),
        ("Integers.LessEqualThreshold", 2, 2, True),
    ],
)
def test_integer_thresholds_commission(cls, t, u, expected) -> None:
    y, builder = _unary(cls, {"t": t}, u)
    assert y is expected
    assert all(not d.blocking for d in builder.export_diagnostics)


def test_integers_abs_and_add_parameter() -> None:
    assert _unary("Integers.Abs", {}, -8)[0] == 8.0
    assert _unary("Integers.AddParameter", {"p": 5}, 2)[0] == 7.0


def test_integer_add_does_not_wrap_at_int32_max() -> None:
    """CDL Integer wrap is not carried by kitControl StatusNumeric (float)."""
    y, _ = _binary("Integers.Add", float(INT32_MAX), 1.0)
    assert y == float(INT32_MAX) + 1.0
    assert y != float(-INT32_MAX - 1)


def test_integers_constant_and_switch() -> None:
    const = {
        "name": "k",
        "inputs": [],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [
            {
                "id": "k",
                "class": f"{CDL}.Integers.Sources.Constant",
                "parameters": {"k": 7},
            }
        ],
        "connections": [{"from": "k", "to": "y"}],
    }
    y, builder = _eval(const, {})
    assert y == 7.0
    assert builder._components["k"]["type"] == "kitControl:NumericConst"

    sw = {
        "name": "sw",
        "inputs": [
            {"name": "u1", "type": "real"},
            {"name": "u2", "type": "boolean"},
            {"name": "u3", "type": "real"},
        ],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [{"id": "s", "class": f"{CDL}.Integers.Switch"}],
        "connections": [
            {"from": "u1", "to": "s.u1"},
            {"from": "u2", "to": "s.u2"},
            {"from": "u3", "to": "s.u3"},
            {"from": "s", "to": "y"},
        ],
    }
    assert _eval(sw, {"u1": 10.0, "u2": True, "u3": 1.0})[0] == 10.0
    assert _eval(sw, {"u1": 10.0, "u2": False, "u3": 1.0})[0] == 1.0


def test_multi_and_or_nin3() -> None:
    def doc(cls: str) -> dict:
        return {
            "name": "m",
            "inputs": [{"name": f"u{i}", "type": "boolean"} for i in range(1, 4)],
            "outputs": [{"name": "y", "type": "boolean"}],
            "blocks": [{"id": "m", "class": f"{CDL}.Logical.{cls}", "parameters": {"nin": 3}}],
            "connections": [{"from": f"u{i}", "to": f"m.u{i}"} for i in range(1, 4)]
            + [{"from": "m", "to": "y"}],
        }

    and_doc = doc("MultiAnd")
    or_doc = doc("MultiOr")
    assert _eval(and_doc, {"u1": True, "u2": True, "u3": True})[0] is True
    assert _eval(and_doc, {"u1": True, "u2": False, "u3": True})[0] is False
    assert _eval(or_doc, {"u1": False, "u2": False, "u3": False})[0] is False
    assert _eval(or_doc, {"u1": False, "u2": True, "u3": False})[0] is True
    _commission(and_doc)
    _commission(or_doc)


def test_reals_parameter_limiter_round_switch() -> None:
    assert _unary("Reals.AddParameter", {"p": 0.5}, 2.0)[0] == 2.5
    assert _unary("Reals.MultiplyByParameter", {"k": 3.0}, 2.0)[0] == 6.0
    assert _unary("Reals.Limiter", {"uMin": 0.0, "uMax": 1.0}, 1.5)[0] == 1.0
    assert _unary("Reals.Limiter", {"uMin": 0.0, "uMax": 1.0}, -0.2)[0] == 0.0
    assert _unary("Reals.Round", {"n": 0}, 2.5)[0] == 3.0
    sw = {
        "name": "sw",
        "inputs": [
            {"name": "u1", "type": "real"},
            {"name": "u2", "type": "boolean"},
            {"name": "u3", "type": "real"},
        ],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [{"id": "s", "class": f"{CDL}.Reals.Switch"}],
        "connections": [
            {"from": "u1", "to": "s.u1"},
            {"from": "u2", "to": "s.u2"},
            {"from": "u3", "to": "s.u3"},
            {"from": "s", "to": "y"},
        ],
    }
    assert _eval(sw, {"u1": 4.0, "u2": True, "u3": 9.0})[0] == 4.0
    assert _eval(sw, {"u1": 4.0, "u2": False, "u3": 9.0})[0] == 9.0


def test_reals_line_default_clamp_commissions() -> None:
    doc = {
        "name": "line",
        "inputs": [{"name": "u", "type": "real"}],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [
            {
                "id": "ln",
                "class": f"{CDL}.Reals.Line",
                "parameters": {"x1": 0.0, "f1": 0.0, "x2": 10.0, "f2": 20.0},
            }
        ],
        "connections": [{"from": "u", "to": "ln.u"}, {"from": "ln", "to": "y"}],
    }
    y, builder = _eval(doc, {"u": 5.0}, out="y")
    assert y == 10.0
    assert all(not d.blocking for d in builder.export_diagnostics)
    with pytest.raises(CommissioningExportError, match="limitBelow"):
        extra = dict(doc)
        extra["blocks"] = [
            {
                **doc["blocks"][0],
                "parameters": {**doc["blocks"][0]["parameters"], "limitBelow": False},
            }
        ]
        _commission(extra)


def test_reals_multi_max_min_nin4() -> None:
    vals = [2.0, 5.0, -1.0, 3.0]
    for cls, expected in (("MultiMax", 5.0), ("MultiMin", -1.0)):
        doc = {
            "name": "m",
            "inputs": [{"name": f"u{i}", "type": "real"} for i in range(1, 5)],
            "outputs": [{"name": "y", "type": "real"}],
            "blocks": [{"id": "m", "class": f"{CDL}.Reals.{cls}", "parameters": {"nin": 4}}],
            "connections": [{"from": f"u{i}", "to": f"m.u{i}"} for i in range(1, 5)]
            + [{"from": "m", "to": "y"}],
        }
        y, builder = _eval(doc, {f"u{i}": v for i, v in enumerate(vals, start=1)})
        assert y == expected
        assert all(not d.blocking for d in builder.export_diagnostics)


def test_reals_greater_threshold_h0_stock_h1_seeds_pre_out() -> None:
    y, builder = _unary("Reals.GreaterThreshold", {"t": 2.0}, 3.0)
    assert y is True
    assert all(d.fidelity is Fidelity.STOCK and not d.blocking for d in builder.export_diagnostics)
    _, hyst = _unary("Reals.GreaterThreshold", {"t": 2.0, "h": 1.0}, 3.0)
    notes = [d for d in hyst.export_diagnostics if d.block_id == "b"]
    assert notes and notes[0].fidelity is Fidelity.INITIAL_CONDITION
    assert not notes[0].blocking


def test_integers_multisum_nin3() -> None:
    doc = {
        "name": "ms",
        "inputs": [{"name": f"u{i}", "type": "real"} for i in range(1, 4)],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [
            {
                "id": "m",
                "class": f"{CDL}.Integers.MultiSum",
                "parameters": {"nin": 3, "k": [1, 2, -1]},
            }
        ],
        "connections": [{"from": f"u{i}", "to": f"m.u{i}"} for i in range(1, 4)]
        + [{"from": "m", "to": "y"}],
    }
    y, builder = _eval(doc, {"u1": 1.0, "u2": 2.0, "u3": 3.0})
    assert y == 1.0 + 4.0 - 3.0
    assert all(not d.blocking for d in builder.export_diagnostics)
