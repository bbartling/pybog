"""The CDL registry: one row per v14 class, aliases apart, and the lowerings added with it."""

from __future__ import annotations

import pytest

from bog_builder.bog_inspect import assert_valid_bog
from bog_builder.cdl import import_cdl_json
from bog_builder.cdl.export_policy import CommissioningExportError, Fidelity
from bog_builder.cdl.mapping import (
    CDL_ALIAS_MAPPINGS,
    CDL_KITCONTROL_MAPPINGS,
    CDL_V14_ELEMENTARY_CLASSES,
    MappingKind,
    coverage_summary,
    lookup_cdl_mapping,
    unmapped_cdl_classes,
)
from bog_builder.cdl.timed_simulator import timed_graph_from_builder

CDL = "Buildings.Controls.OBC.CDL."


def _links(builder) -> set[tuple[str, str, str, str]]:
    return {
        (link["source_name"], link["source_slot"], link["target_name"], link["target_slot"])
        for link in builder._links
    }


def test_registry_has_exactly_one_row_per_v14_class() -> None:
    rows = [m.cdl_class for m in CDL_KITCONTROL_MAPPINGS]
    assert len(CDL_V14_ELEMENTARY_CLASSES) == len(set(CDL_V14_ELEMENTARY_CLASSES))
    assert len(rows) == len(set(rows))
    assert set(rows) == set(CDL_V14_ELEMENTARY_CLASSES)


def test_aliases_are_not_v14_classes_and_name_a_mapped_one() -> None:
    v14 = set(CDL_V14_ELEMENTARY_CLASSES)
    names = [m.cdl_class for m in CDL_ALIAS_MAPPINGS]
    assert len(names) == len(set(names))
    assert not set(names) & v14
    for alias in CDL_ALIAS_MAPPINGS:
        assert alias.supported
        assert lookup_cdl_mapping(alias.cdl_class) is alias
        if alias.v14_class:
            assert alias.v14_class in v14
            assert lookup_cdl_mapping(alias.v14_class).supported
    assert all(not m.v14_class for m in CDL_KITCONTROL_MAPPINGS)


def test_unsupported_rows_carry_a_reason_and_no_target() -> None:
    unsupported = [m for m in CDL_KITCONTROL_MAPPINGS if m.kind == MappingKind.UNSUPPORTED]
    assert unsupported
    for m in unsupported:
        assert m.kitcontrol_type is None
        assert m.notes.strip()
        assert not m.supported and not m.offline_only
    assert unmapped_cdl_classes() == tuple(sorted(m.cdl_class for m in unsupported))


def test_coverage_summary_separates_offline_only_and_unsupported() -> None:
    summary = coverage_summary()
    rows = [m for m in CDL_KITCONTROL_MAPPINGS if m.supported]
    offline = [m for m in rows if (m.kitcontrol_type or "").startswith("cdlSim:")]
    assert offline
    assert summary["offline_only"] == len(offline)
    assert summary["exact"] == sum(
        1 for m in rows if m.kind == MappingKind.EXACT and m not in offline
    )
    assert summary["approximate"] == sum(
        1 for m in rows if m.kind == MappingKind.APPROXIMATE and m not in offline
    )
    assert summary["mapped"] == (
        summary["exact"] + summary["approximate"] + summary["offline_only"]
    )
    assert summary["total"] == summary["mapped"] + summary["unsupported"]
    assert summary["total"] == len(CDL_V14_ELEMENTARY_CLASSES)
    assert summary["aliases"] == len(CDL_ALIAS_MAPPINGS)


def test_importing_an_unmapped_class_gives_the_registry_reason() -> None:
    cls = CDL + "Reals.MatrixMax"
    doc = {"name": "mm", "blocks": [{"id": "mm", "class": cls, "parameters": {}}]}
    with pytest.raises(ValueError) as err:
        import_cdl_json(doc, dev_note=False)
    first, reason = str(err.value).splitlines()
    assert first == f"No mapping for CDL class {cls!r}"
    assert reason == f"Reason: {lookup_cdl_mapping(cls).notes}"


def test_alias_still_imports() -> None:
    doc = {
        "name": "alias",
        "inputs": [{"name": "a", "type": "real"}, {"name": "b", "type": "real"}],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [{"id": "mul", "class": CDL + "Reals.Product"}],
        "connections": [
            {"from": "a", "to": "mul.u1"},
            {"from": "b", "to": "mul.u2"},
            {"from": "mul.y", "to": "y"},
        ],
    }
    builder = import_cdl_json(doc, allow_approximate=False, dev_note=False)
    assert builder._components["mul"]["type"] == "kitControl:Multiply"


def _routing_doc(cls: str, params: dict, n_in: int, outs: list[int]) -> dict:
    return {
        "name": "route",
        "inputs": [{"name": f"a{i}", "type": "real"} for i in range(1, n_in + 1)],
        "outputs": [{"name": f"y{i}", "type": "real"} for i in outs],
        "blocks": [{"id": "rt", "class": CDL + f"Routing.{cls}", "parameters": params}],
        "connections": [{"from": f"a{i}", "to": f"rt.u{i}"} for i in range(1, n_in + 1)]
        + [{"from": f"rt.y{i}", "to": f"y{i}"} for i in outs],
    }


@pytest.mark.parametrize("kind", ["Boolean", "Integer", "Real"])
@pytest.mark.parametrize("extract", [[3, 1], "{3, 1}"])
def test_extract_signal_is_folded_into_links(kind: str, extract) -> None:
    doc = _routing_doc(
        f"{kind}ExtractSignal", {"nin": 3, "nout": 2, "extract": extract}, 3, [1, 2]
    )
    builder = import_cdl_json(doc, allow_approximate=False, policy="commissioning", dev_note=False)
    assert "rt" not in builder._components
    assert _links(builder) == {("a3", "out", "y1", "in16"), ("a1", "out", "y2", "in16")}


def test_extract_signal_defaults_to_the_first_nout_inputs() -> None:
    doc = _routing_doc("RealExtractSignal", {"nin": 3, "nout": 2}, 3, [1, 2])
    builder = import_cdl_json(doc, dev_note=False)
    assert _links(builder) == {("a1", "out", "y1", "in16"), ("a2", "out", "y2", "in16")}


@pytest.mark.parametrize("kind", ["Boolean", "Integer", "Real"])
@pytest.mark.parametrize("msk", [[False, True, True], "{false, true, true}"])
def test_vector_filter_is_folded_into_links(kind: str, msk) -> None:
    doc = _routing_doc(f"{kind}VectorFilter", {"nin": 3, "nout": 2, "msk": msk}, 3, [1, 2])
    builder = import_cdl_json(doc, allow_approximate=False, policy="commissioning", dev_note=False)
    assert "rt" not in builder._components
    assert _links(builder) == {("a2", "out", "y1", "in16"), ("a3", "out", "y2", "in16")}


def test_vector_filter_keeps_every_input_by_default() -> None:
    doc = _routing_doc("RealVectorFilter", {"nin": 2, "nout": 2}, 2, [1, 2])
    builder = import_cdl_json(doc, dev_note=False)
    assert _links(builder) == {("a1", "out", "y1", "in16"), ("a2", "out", "y2", "in16")}


@pytest.mark.parametrize(
    ("cls", "params", "outs", "match"),
    [
        ("RealExtractSignal", {"nin": 2, "nout": 1, "extract": [3]}, [1], "outside 1..2"),
        ("RealExtractSignal", {"nin": 2, "nout": 2, "extract": [1]}, [1], "nout is 2"),
        ("RealExtractSignal", {"nin": 2, "nout": 1, "extract": "ind"}, [1], "list of values"),
        ("RealExtractSignal", {"nin": 2, "nout": 1}, [2], "1 output"),
        ("RealVectorFilter", {"nin": 2, "msk": [True]}, [1], "nin is 2"),
        ("RealVectorFilter", {"nin": 2, "msk": [False, True]}, [2], "1 output"),
    ],
)
def test_folded_routing_block_with_bad_parameters_is_refused(cls, params, outs, match) -> None:
    with pytest.raises(ValueError, match=match):
        import_cdl_json(_routing_doc(cls, params, 2, outs), dev_note=False)


def test_folded_routing_block_with_an_open_input_is_refused() -> None:
    doc = _routing_doc("RealExtractSignal", {"nin": 2, "nout": 1, "extract": [2]}, 1, [1])
    with pytest.raises(ValueError, match="'rt': input u2 is not connected"):
        import_cdl_json(doc, dev_note=False)


def _assert_doc() -> dict:
    return {
        "name": "checked",
        "inputs": [{"name": "ok", "type": "boolean"}],
        "outputs": [{"name": "y", "type": "boolean"}],
        "blocks": [
            {"id": "inv", "class": CDL + "Logical.Not"},
            {"id": "chk", "class": CDL + "Utilities.Assert", "parameters": {"message": "m"}},
        ],
        "connections": [
            {"from": "ok", "to": "inv.u"},
            {"from": "inv.y", "to": "y"},
            {"from": "ok", "to": "chk.u"},
        ],
    }


def test_assert_is_dropped_and_blocks_commissioning() -> None:
    with pytest.raises(CommissioningExportError, match="Assert is not exported"):
        import_cdl_json(_assert_doc(), policy="commissioning", dev_note=False)
    builder = import_cdl_json(_assert_doc(), policy="exploratory", dev_note=True)
    assert "chk" not in builder._components
    assert all(link["target_name"] != "chk" for link in builder._links)
    (finding,) = [d for d in builder.export_diagnostics if d.block_id == "chk"]
    assert finding.blocking
    assert finding.niagara_target == "no block"
    assert "raises no warning" in finding.message
    note = next(iter(builder._text_notes.values()))["text"]
    assert "chk (CDL.Utilities.Assert)" in note


def test_assert_is_refused_when_only_exact_lowerings_are_allowed() -> None:
    with pytest.raises(ValueError, match="Utilities.Assert' is approximate"):
        import_cdl_json(_assert_doc(), allow_approximate=False, dev_note=False)


def _boolean_extractor_doc(nin: int = 3) -> dict:
    return {
        "name": "pick",
        "inputs": [{"name": f"a{i}", "type": "boolean"} for i in range(1, nin + 1)]
        + [{"name": "index", "type": "integer"}],
        "outputs": [{"name": "y", "type": "boolean"}],
        "blocks": [
            {"id": "ext", "class": CDL + "Routing.BooleanExtractor", "parameters": {"nin": nin}}
        ],
        "connections": [{"from": f"a{i}", "to": f"ext.u{i}"} for i in range(1, nin + 1)]
        + [{"from": "index", "to": "ext.index"}, {"from": "ext.y", "to": "y"}],
    }


def test_boolean_extractor_lowers_to_boolean_select_with_a_clamped_index() -> None:
    builder = import_cdl_json(_boolean_extractor_doc(), dev_note=False)
    assert builder._components["ext"]["type"] == "kitControl:BooleanSelect"
    assert ("a2", "out", "ext", "inB") in _links(builder)
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    vals = {"a1": True, "a2": False, "a3": True}
    got = [graph.evaluate({**vals, "index": i})["y"]["out"] for i in (-1, 1, 2, 3, 7)]
    assert got == [True, True, False, True, True]


def test_boolean_extractor_passes_commissioning_after_station_check() -> None:
    """BooleanSelect 1→inA station-checked 2026-12-12 (wb-punchlist-w-booleanselect)."""
    builder = import_cdl_json(
        _boolean_extractor_doc(), policy="commissioning", dev_note=False
    )
    assert not [d for d in builder.export_diagnostics if d.blocking]


def test_boolean_extractor_with_more_than_ten_inputs_is_refused() -> None:
    with pytest.raises(ValueError, match="BooleanSelect"):
        import_cdl_json(_boolean_extractor_doc(nin=11), dev_note=False)


def _ramp_doc() -> dict:
    return {
        "name": "ramp",
        "inputs": [{"name": "u", "type": "real"}, {"name": "active", "type": "boolean"}],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [
            {"id": "ram", "class": CDL + "Reals.Ramp", "parameters": {"raisingSlewRate": 0.5}}
        ],
        "connections": [
            {"from": "u", "to": "ram.u"},
            {"from": "active", "to": "ram.active"},
            {"from": "ram.y", "to": "y"},
        ],
    }


def test_ramp_has_an_active_input() -> None:
    builder = import_cdl_json(_ramp_doc(), dev_note=False)
    assert builder._components["ram"]["type"] == "kitControl:NumericSwitch"
    lim = builder._components["ram__lim"]
    assert lim["type"] == "kitControl:NumericDelay"
    assert lim["properties"] == {"updateTime": "1000", "maxStepSize": 0.5}
    assert {
        ("active", "out", "ram", "inSwitch"),
        ("u", "out", "ram", "inFalse"),
        ("u", "out", "ram__lim", "in"),
        ("ram__lim", "out", "ram", "inTrue"),
    } <= _links(builder)


def test_ramp_passes_u_when_inactive_and_limits_the_rate_when_active() -> None:
    graph = timed_graph_from_builder(import_cdl_json(_ramp_doc(), dev_note=False))
    graph.reset(0.0)
    assert graph.evaluate({"u": 3.0, "active": False})["y"]["out"] == 3.0
    seen = []
    for _ in range(3):
        graph.advance(1.0)
        seen.append(graph.evaluate({"u": 3.0, "active": True})["y"]["out"])
    # The delay ran while inactive too: 0.5 per second from its start value of 0.
    assert seen == [0.5, 1.0, 1.5]


def test_ramp_is_undemonstrated_so_commissioning_refuses_it() -> None:
    with pytest.raises(CommissioningExportError) as err:
        import_cdl_json(_ramp_doc(), policy="commissioning", dev_note=False)
    (finding,) = err.value.diagnostics
    assert finding.fidelity is Fidelity.UNDEMONSTRATED
    assert "active" in finding.message


@pytest.mark.parametrize("make", [_boolean_extractor_doc, _ramp_doc, _assert_doc])
def test_new_lowerings_save_archives_that_pass_inspection(make, tmp_path) -> None:
    builder = import_cdl_json(make())
    path = tmp_path / "out.bog"
    builder.save(str(path))
    assert_valid_bog(path)
