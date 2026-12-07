"""Codex re-review: Hysteresis lowering, strict guard after lowering, writable priorities."""

from __future__ import annotations

from pathlib import Path

import pytest

from bog_builder import BogFolderBuilder
from bog_builder.bog_inspect import inspect_bog_archive
from bog_builder.cdl import CommissioningExportError, Fidelity, import_cdl_json
from bog_builder.cdl.timed_simulator import timed_graph_from_builder

R = "Buildings.Controls.OBC.CDL.Reals"
U_LOW, U_HIGH = 0.2, 0.8


def _hyst_doc(pre_y_start: object | None, u0: float = 0.5) -> dict:
    params: dict = {"uLow": U_LOW, "uHigh": U_HIGH}
    if pre_y_start is not None:
        params["pre_y_start"] = pre_y_start
    return {
        "name": "hys",
        "inputs": [{"name": "u", "type": "real", "default": u0}],
        "outputs": [{"name": "y", "type": "boolean"}],
        "blocks": [{"id": "h", "class": f"{R}.Hysteresis", "parameters": params}],
        "connections": [{"from": "u", "to": "h.u"}, {"from": "h", "to": "y"}],
    }


def _cdl_reference(us: list[float], pre: bool) -> list[bool]:
    """CDL: y = not pre(y) and u > uHigh or pre(y) and u >= uLow; pre(y)=pre_y_start."""
    out = []
    for u in us:
        y = (not pre and u > U_HIGH) or (pre and u >= U_LOW)
        out.append(y)
        pre = y
    return out


def _replay(builder: BogFolderBuilder, us: list[float]) -> list[bool]:
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    ys = []
    for u in us:
        ys.append(bool(graph.evaluate({"u": u})["h"]["out"]))
        graph.advance(1.0)
    return ys


# Start inside the deadband, cross high, sit in the deadband, cross low, sit again,
# jump straight from above uHigh to below uLow, and touch both thresholds exactly.
TRACE = [0.5, 0.9, 0.5, 0.1, 0.5, 0.95, 0.05, 0.5, 0.8, 0.81, 0.2, 0.19, 0.2]


@pytest.mark.parametrize("pre", [False, True])
def test_hysteresis_offline_trace_matches_cdl(pre: bool) -> None:
    builder = import_cdl_json(_hyst_doc(pre))
    assert _replay(builder, TRACE) == _cdl_reference(TRACE, pre)


@pytest.mark.parametrize("pre", [False, True])
def test_hysteresis_startup_inside_deadband(pre: bool) -> None:
    builder = import_cdl_json(_hyst_doc(pre))
    assert _replay(builder, [0.5, 0.5, 0.5]) == [pre, pre, pre]


def test_hysteresis_archive_has_reset_path(tmp_path: Path) -> None:
    builder = import_cdl_json(_hyst_doc(False))
    types = {n: d["type"] for n, d in builder._components.items()}
    assert "kitControl:BooleanLatch" not in types.values()
    links = {(lk["source_name"], lk["target_name"], lk["target_slot"]) for lk in builder._links}
    assert ("h__lt", "h__ge_lo", "in") in links
    assert ("h__ge_lo", "h__hold", "inB") in links
    assert ("h__set", "h__hold", "inA") in links
    assert ("h__hold", "h__set", "inB") in links
    path = tmp_path / "hys.bog"
    builder.save(str(path))
    assert inspect_bog_archive(path).errors == []


def test_hysteresis_commissioning_default_start_is_accepted() -> None:
    builder = import_cdl_json(_hyst_doc(False), policy="commissioning")
    (diag,) = [d for d in builder.export_diagnostics if d.block_id == "h"]
    assert diag.fidelity is Fidelity.INITIAL_CONDITION
    assert not diag.blocking


@pytest.mark.parametrize("pre", [True, "true"])
def test_hysteresis_commissioning_rejects_pre_y_start_true(pre: object) -> None:
    with pytest.raises(CommissioningExportError, match="pre_y_start=true is not exported"):
        import_cdl_json(_hyst_doc(pre), policy="commissioning")
    builder = import_cdl_json(_hyst_doc(pre))  # exploratory still emits, and says why
    assert any(
        d.blocking and d.fidelity is Fidelity.DROPPED_PARAMETER
        for d in builder.export_diagnostics
    )


def test_hysteresis_rejects_inverted_limits() -> None:
    doc = _hyst_doc(False)
    doc["blocks"][0]["parameters"] = {"uLow": 1.0, "uHigh": 0.5}
    with pytest.raises(ValueError, match="uHigh"):
        import_cdl_json(doc)


def _compare_doc(cls: str, h: float) -> dict:
    return {
        "name": "cmp",
        "inputs": [
            {"name": "a", "type": "real", "default": 0.0},
            {"name": "b", "type": "real", "default": 0.0},
        ],
        "outputs": [{"name": "y", "type": "boolean"}],
        "blocks": [{"id": "c", "class": f"{R}.{cls}", "parameters": {"h": h}}],
        "connections": [
            {"from": "a", "to": "c.u1"},
            {"from": "b", "to": "c.u2"},
            {"from": "c", "to": "y"},
        ],
    }


@pytest.mark.parametrize("cls", ["Greater", "Less"])
def test_hysteresis_compare_lowers_to_stock_blocks(cls: str) -> None:
    # h > 0 is a stock set/hold loop, so strict mode accepts it.
    b = import_cdl_json(_compare_doc(cls, 1.0), allow_approximate=False)
    types = {c["type"] for c in b._components.values()}
    assert not any(t.startswith("cdlSim:") for t in types), types
    assert {"kitControl:And", "kitControl:Or"} <= types
    import_cdl_json(_compare_doc(cls, 0.0), allow_approximate=False)


@pytest.mark.parametrize("slot", [f"in{i}" for i in range(1, 17)])
@pytest.mark.parametrize("kind", ["numeric", "boolean"])
def test_writable_priority_links_validate(tmp_path: Path, slot: str, kind: str) -> None:
    b = BogFolderBuilder("w", debug=False)
    add = b.add_numeric_writable if kind == "numeric" else b.add_boolean_writable
    add("src")
    add("dst")
    b.add_link("src", "out", "dst", slot)
    path = tmp_path / f"{kind}_{slot}.bog"
    b.save(str(path))
    report = inspect_bog_archive(path)
    assert report.errors == [], report.errors


def test_evaluation_order_places_upstream_feedback_before_downstream() -> None:
    """Downstream hysteresis compare loops must settle after the blocks that feed them."""
    b = BogFolderBuilder("order", debug=False)
    # Declare downstream loop first (worst declaration order).
    b.add_or("down__set")
    b.add_and("down__hold")
    b.add_greater_than("down__band")
    b.add_subtract("down__shift")
    b.add_greater_than("down")
    b.add_numeric_const("down__h", 2.0)
    b.add_not("bridge")
    b.add_not("up__not")
    b.add_one_shot("up__os")
    b.add_or("up__hold")
    b.add_and("up")
    b.add_link("bridge", "out", "down", "inB")
    b.add_link("bridge", "out", "down__shift", "inA")
    b.add_link("down__h", "out", "down__shift", "inB")
    b.add_link("down__shift", "out", "down__band", "inB")
    b.add_link("down", "out", "down__set", "inA")
    b.add_link("down__hold", "out", "down__set", "inB")
    b.add_link("down__set", "out", "down__hold", "inA")
    b.add_link("down__band", "out", "down__hold", "inB")
    b.add_link("up__os", "out", "up__hold", "inA")
    b.add_link("up", "out", "up__hold", "inB")
    b.add_link("up__not", "out", "up", "inA")
    b.add_link("up", "out", "up__not", "in")
    b.add_link("up", "out", "bridge", "in")
    order = timed_graph_from_builder(b)._evaluation_order(b._components)
    assert order.index("up") < order.index("down__set")
    assert order.index("bridge") < order.index("down")


def test_evaluation_order_counts_parallel_links_to_same_target() -> None:
    """Two wires from one source into the same block must not strand that target."""
    b = BogFolderBuilder("par", debug=False)
    b.add_numeric_const("src", 1.0)
    b.add_add("sum")
    b.add_link("src", "out", "sum", "inA")
    b.add_link("src", "out", "sum", "inB")
    graph = timed_graph_from_builder(b)
    order = graph._evaluation_order(graph.block_types)
    assert len(order) == len(graph.block_types)
    assert "sum" in order
    graph.reset(0.0)
    assert graph.evaluate()["sum"]["out"] == 2.0


def test_compare_hysteresis_does_not_latch_stale_writable_on_first_pass() -> None:
    """Writable priority must be applied before a downstream set/hold loop settles."""
    b = import_cdl_json(
        {
            "name": "cmp",
            "inputs": [
                {"name": "a", "type": "real", "default": 1.0},
                {"name": "b", "type": "real", "default": 3.0},
            ],
            "outputs": [{"name": "y", "type": "boolean"}],
            "blocks": [{"id": "c", "class": f"{R}.Greater", "parameters": {"h": 2.0}}],
            "connections": [
                {"from": "a", "to": "c.u1"},
                {"from": "b", "to": "c.u2"},
                {"from": "c", "to": "y"},
            ],
        }
    )
    graph = timed_graph_from_builder(b)
    graph.reset(0.0)
    graph.carried[("b", "out")] = 0.0
    graph.advance(1.0)
    assert graph.evaluate({"a": 1.0, "b": 3.0})["c"]["out"] is False


def test_writable_highest_priority_link_wins_offline() -> None:
    b = BogFolderBuilder("w", debug=False)
    b.add_numeric_writable("lo_src", default_value=1.0)
    b.add_numeric_writable("hi_src", default_value=2.0)
    b.add_numeric_writable("dst")
    b.add_link("lo_src", "out", "dst", "in16")
    b.add_link("hi_src", "out", "dst", "in8")
    graph = timed_graph_from_builder(b)
    graph.reset(0.0)
    assert graph.evaluate()["dst"]["out"] == 2.0