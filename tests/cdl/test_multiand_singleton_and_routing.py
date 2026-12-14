"""Red tests for #123: MultiAnd nin=1 pass-through and routing driver validation.

Codex smoking guns (develop @ e86a6e6):
- Logical.MultiAnd with nin=1 wired as u1 or u[1] evaluates True to False.
- Scalar u already feeds both And pins and stays True; nin=3 stays True.
- Two sources into RealScalarReplicator.u collapse to the last driver.
- Reals.Add with only u1 commissions; Boolean into MultiplyByParameter auto-converts.
"""

from __future__ import annotations

import pytest

from bog_builder.cdl import CommissioningExportError, graph_from_builder, import_cdl_json
from bog_builder.cdl.timed_simulator import timed_graph_from_builder

CDL = "Buildings.Controls.OBC.CDL.Logical.MultiAnd"
ROUTING = "Buildings.Controls.OBC.CDL.Routing"


def _commission(doc: dict):
    return import_cdl_json(doc, policy="commissioning", dev_note=False)


def _eval_bool(doc: dict, external: dict, out: str = "y"):
    """Both offline evaluators, as used in tests/cdl/ (timed reset/evaluate + step)."""
    builder = _commission(doc)
    timed = timed_graph_from_builder(builder)
    timed.reset(0.0)
    timed_y = timed.evaluate(external)[out]["out"]
    simple_y = graph_from_builder(builder).step(external)[out]
    return timed_y, simple_y, builder


def _multiand_doc(*, nin: int, to_ports: list[str], input_names: list[str] | None = None) -> dict:
    names = input_names or [f"u{i}" for i in range(1, nin + 1)]
    return {
        "name": "multiand",
        "inputs": [{"name": n, "type": "boolean"} for n in names],
        "outputs": [{"name": "y", "type": "boolean"}],
        "blocks": [{"id": "a", "class": CDL, "parameters": {"nin": nin}}],
        "connections": [
            {"from": src, "to": f"a.{port}"}
            for src, port in zip(names, to_ports, strict=True)
        ]
        + [{"from": "a.y", "to": "y"}],
    }


# --- MultiAnd singleton (issue #123 Codex repro) ---


def test_multiand_nin1_u1_true_is_true() -> None:
    """Issue #123 JSON: a.u1 with True must pass through (currently False)."""
    doc = {
        "name": "one",
        "inputs": [{"name": "x", "type": "boolean"}],
        "outputs": [{"name": "z", "type": "boolean"}],
        "blocks": [{"id": "a", "class": CDL, "parameters": {"nin": 1}}],
        "connections": [{"from": "x", "to": "a.u1"}, {"from": "a.y", "to": "z"}],
    }
    timed_y, simple_y, _ = _eval_bool(doc, {"x": True}, out="z")
    assert (timed_y, simple_y) == (True, True)


def test_multiand_nin1_u_bracket_1_true_is_true() -> None:
    """Modelica u[1] normalizes to u1; same pass-through oracle."""
    doc = _multiand_doc(nin=1, to_ports=["u[1]"], input_names=["x"])
    timed_y, simple_y, _ = _eval_bool(doc, {"x": True})
    assert (timed_y, simple_y) == (True, True)


def test_multiand_nin1_scalar_u_true_stays_true() -> None:
    """Scalar u already feeds both And pins; keep this green."""
    doc = _multiand_doc(nin=1, to_ports=["u"], input_names=["x"])
    timed_y, simple_y, _ = _eval_bool(doc, {"x": True})
    assert (timed_y, simple_y) == (True, True)


def test_multiand_nin3_lbnl_style_stays_true() -> None:
    """Tracker nin=3 qualification row must remain green."""
    doc = _multiand_doc(nin=3, to_ports=["u1", "u2", "u3"])
    timed_y, simple_y, _ = _eval_bool(
        doc, {"u1": True, "u2": True, "u3": True}
    )
    assert (timed_y, simple_y) == (True, True)
    timed_y, simple_y, _ = _eval_bool(
        doc, {"u1": True, "u2": False, "u3": True}
    )
    assert (timed_y, simple_y) == (False, False)


# --- Routing / driver validation ---


def test_two_drivers_to_real_scalar_replicator_u_rejected(tmp_path) -> None:
    """Two distinct sources into the same folded u must raise before save."""
    bog = tmp_path / "should_not_write.bog"
    doc = {
        "name": "dup_rep",
        "inputs": [
            {"name": "src_a", "type": "real", "default": 1.0},
            {"name": "src_b", "type": "real", "default": 2.0},
        ],
        "outputs": [
            {"name": "y1", "type": "real"},
            {"name": "y2", "type": "real"},
        ],
        "blocks": [
            {
                "id": "rep",
                "class": f"{ROUTING}.RealScalarReplicator",
                "parameters": {"nout": 2},
            }
        ],
        "connections": [
            {"from": "src_a", "to": "rep.u"},
            {"from": "src_b", "to": "rep.u"},
            {"from": "rep.y1", "to": "y1"},
            {"from": "rep.y2", "to": "y2"},
        ],
    }
    with pytest.raises(ValueError, match=r"rep\.u") as info:
        builder = import_cdl_json(doc, policy="commissioning", dev_note=False)
        builder.save(str(bog))
    msg = str(info.value)
    assert "src_a" in msg
    assert "src_b" in msg
    assert not bog.exists()


def test_add_with_only_u1_rejected_under_commissioning() -> None:
    doc = {
        "name": "add_u1",
        "inputs": [{"name": "x", "type": "real", "default": 1.0}],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [{"id": "add", "class": "Buildings.Controls.OBC.CDL.Reals.Add"}],
        "connections": [{"from": "x", "to": "add.u1"}, {"from": "add.y", "to": "y"}],
    }
    with pytest.raises(CommissioningExportError, match=r"add.*u2") as info:
        import_cdl_json(doc, policy="commissioning", dev_note=False)
    msg = str(info.value)
    assert "add" in msg
    assert "u2" in msg


def test_boolean_into_real_gain_without_explicit_conversion_rejected(tmp_path) -> None:
    """Boolean must not auto-convert into Reals.MultiplyByParameter under commissioning."""
    bog = tmp_path / "should_not_write.bog"
    doc = {
        "name": "bool_gain",
        "inputs": [{"name": "bool_in", "type": "boolean", "default": True}],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [
            {
                "id": "gain",
                "class": "Buildings.Controls.OBC.CDL.Reals.MultiplyByParameter",
                "parameters": {"k": 2.0},
            }
        ],
        "connections": [{"from": "bool_in", "to": "gain.u"}, {"from": "gain.y", "to": "y"}],
    }
    with pytest.raises(CommissioningExportError, match=r"gain") as info:
        builder = import_cdl_json(doc, policy="commissioning", dev_note=False)
        builder.save(str(bog))
    msg = str(info.value)
    assert "gain" in msg
    assert "bool_in" in msg
    assert "Boolean" in msg
    assert not bog.exists()


def test_reals_greater_y_into_real_gain_refused_under_commissioning(tmp_path) -> None:
    """Reals.Greater.y is Boolean; package prefix Reals must not skip the check."""
    bog = tmp_path / "should_not_write.bog"
    doc = {
        "name": "greater_gain",
        "inputs": [
            {"name": "a", "type": "real", "default": 2.0},
            {"name": "b", "type": "real", "default": 1.0},
        ],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [
            {"id": "gt", "class": "Buildings.Controls.OBC.CDL.Reals.Greater"},
            {
                "id": "gain",
                "class": "Buildings.Controls.OBC.CDL.Reals.MultiplyByParameter",
                "parameters": {"k": 2.0},
            },
        ],
        "connections": [
            {"from": "a", "to": "gt.u1"},
            {"from": "b", "to": "gt.u2"},
            {"from": "gt.y", "to": "gain.u"},
            {"from": "gain.y", "to": "y"},
        ],
    }
    with pytest.raises(CommissioningExportError, match=r"gain") as info:
        builder = import_cdl_json(doc, policy="commissioning", dev_note=False)
        builder.save(str(bog))
    msg = str(info.value)
    assert "gain" in msg
    assert "gt.y" in msg
    assert "Boolean" in msg
    assert "BooleanToReal" in msg
    assert not bog.exists()


def test_logical_timer_y_into_real_gain_not_labeled_boolean() -> None:
    """Logical.Timer.y is Real elapsed; must not be refused as a Boolean source.

    Timer.y is offline-only (cdlSim:Timer, not stock-saveable), so commissioning
    still refuses — for simulation-only, not for Boolean→Real.
    """
    doc = {
        "name": "timer_gain",
        "inputs": [{"name": "u", "type": "boolean", "default": True}],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [
            {
                "id": "tim",
                "class": "Buildings.Controls.OBC.CDL.Logical.Timer",
                "parameters": {"t": 1.0},
            },
            {
                "id": "gain",
                "class": "Buildings.Controls.OBC.CDL.Reals.MultiplyByParameter",
                "parameters": {"k": 2.0},
            },
        ],
        "connections": [
            {"from": "u", "to": "tim.u"},
            {"from": "tim.y", "to": "gain.u"},
            {"from": "gain.y", "to": "y"},
        ],
    }
    with pytest.raises(CommissioningExportError) as info:
        import_cdl_json(doc, policy="commissioning", dev_note=False)
    msg = str(info.value)
    assert "Boolean source" not in msg
    assert "BooleanToReal" not in msg
    assert "cdlSim" in msg or "offline" in msg.lower()


def test_logical_timer_passed_into_real_gain_refused(tmp_path) -> None:
    """Logical.Timer.passed is Boolean even though y is Real."""
    bog = tmp_path / "should_not_write.bog"
    doc = {
        "name": "timer_passed_gain",
        "inputs": [{"name": "u", "type": "boolean", "default": True}],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [
            {
                "id": "tim",
                "class": "Buildings.Controls.OBC.CDL.Logical.Timer",
                "parameters": {"t": 1.0},
            },
            {
                "id": "gain",
                "class": "Buildings.Controls.OBC.CDL.Reals.MultiplyByParameter",
                "parameters": {"k": 2.0},
            },
        ],
        "connections": [
            {"from": "u", "to": "tim.u"},
            {"from": "tim.passed", "to": "gain.u"},
            {"from": "gain.y", "to": "y"},
        ],
    }
    with pytest.raises(CommissioningExportError, match=r"gain") as info:
        builder = import_cdl_json(doc, policy="commissioning", dev_note=False)
        builder.save(str(bog))
    msg = str(info.value)
    assert "tim.passed" in msg
    assert "Boolean" in msg
    assert not bog.exists()


def test_greater_y_through_boolean_to_real_still_commissions() -> None:
    """Explicit Conversions.BooleanToReal keeps a Boolean comparator driving a Real gain."""
    doc = {
        "name": "greater_conv_gain",
        "inputs": [
            {"name": "a", "type": "real", "default": 2.0},
            {"name": "b", "type": "real", "default": 1.0},
        ],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [
            {"id": "gt", "class": "Buildings.Controls.OBC.CDL.Reals.Greater"},
            {"id": "conv", "class": "Buildings.Controls.OBC.CDL.Conversions.BooleanToReal"},
            {
                "id": "gain",
                "class": "Buildings.Controls.OBC.CDL.Reals.MultiplyByParameter",
                "parameters": {"k": 2.0},
            },
        ],
        "connections": [
            {"from": "a", "to": "gt.u1"},
            {"from": "b", "to": "gt.u2"},
            {"from": "gt.y", "to": "conv.u"},
            {"from": "conv.y", "to": "gain.u"},
            {"from": "gain.y", "to": "y"},
        ],
    }
    builder = import_cdl_json(doc, policy="commissioning", dev_note=False)
    assert not [d for d in builder.export_diagnostics if d.blocking]

def test_trim_and_respond_utim_commissions_as_boolean_clock() -> None:
    """Fable #123: TrimAndRespond.uTim lowers to NumericLatch.clock (Boolean)."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    sources = [
        root / "examples/cdl_bogs/sources/g36/g36_duct_static_trim_respond.json",
        root / "examples/cdl_bogs/sources/g36/g36_sat_trim_respond.json",
    ]
    import json

    for path in sources:
        doc = json.loads(path.read_text(encoding="utf-8"))
        builder = import_cdl_json(doc, policy="commissioning", dev_note=False)
        blocking = [d for d in builder.export_diagnostics if d.blocking]
        assert blocking == [], f"{path.name}: {[str(d) for d in blocking]}"
