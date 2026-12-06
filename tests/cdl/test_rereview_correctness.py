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
def test_strict_import_rejects_parameter_dependent_lowering(cls: str) -> None:
    with pytest.raises(ValueError, match="allow_approximate=True"):
        import_cdl_json(_compare_doc(cls, 1.0), allow_approximate=False)
    # The same block without hysteresis is stock and stays importable in strict mode.
    import_cdl_json(_compare_doc(cls, 0.0), allow_approximate=False)
    # Exploratory keeps the offline path.
    import_cdl_json(_compare_doc(cls, 1.0))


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