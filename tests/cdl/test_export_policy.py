"""Export policy: offline CDL behavior vs what the emitted .bog deploys."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from bog_builder.bog_inspect import read_bog_xml
from bog_builder.cdl import CommissioningExportError, Fidelity, import_cdl_json
from bog_builder.cdl.timed_simulator import timed_graph_from_builder

REPO = Path(__file__).resolve().parents[2]
SOURCES = REPO / "examples" / "cdl_bogs" / "sources"
R = "Buildings.Controls.OBC.CDL.Reals"


def _load(rel: str) -> dict:
    return json.loads((SOURCES / rel).read_text(encoding="utf-8"))


def _pid_doc(td: float) -> dict:
    return {
        "name": "pid",
        "inputs": [
            {"name": "m", "type": "real", "default": 1.0},
            {"name": "s", "type": "real", "default": 2.0},
        ],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [
            {
                "id": "pid",
                "class": f"{R}.PID",
                "parameters": {"k": 1.0, "Ti": 60.0, "Td": td,
                               "controllerType": "PID" if td else "PI"},
            }
        ],
        "connections": [
            {"from": "m", "to": "pid.yMea"},
            {"from": "s", "to": "pid.ySet"},
            {"from": "pid", "to": "y"},
        ],
    }


def test_time_suppression_exploratory_flags_substitute(tmp_path: Path) -> None:
    builder = import_cdl_json(_load("importer_fixtures/time_suppression.json"))
    (diag,) = [d for d in builder.export_diagnostics if d.block_id == "timSup"]
    assert diag.fidelity is Fidelity.OFFLINE_SUBSTITUTE
    assert diag.blocking
    assert diag.niagara_target == "kitControl:GreaterThan"
    assert "cdlSim:TimeSuppression" in diag.message
    builder.save(str(tmp_path / "ts.bog"))  # exploratory path still emits


def test_time_suppression_commissioning_rejected() -> None:
    with pytest.raises(CommissioningExportError) as info:
        import_cdl_json(_load("importer_fixtures/time_suppression.json"), policy="commissioning")
    assert [d.block_id for d in info.value.diagnostics] == ["timSup"]
    assert "GreaterThan" in str(info.value)


def test_pid_derivative_is_reported_not_silently_dropped(tmp_path: Path) -> None:
    pi = import_cdl_json(_pid_doc(0.0), dev_note=False)
    pid = import_cdl_json(_pid_doc(180.0), dev_note=False)
    pi.save(str(tmp_path / "pi.bog"))
    pid.save(str(tmp_path / "pid.bog"))
    # The archive still cannot carry Td (derivativeConstant not demonstrated) ...
    assert read_bog_xml(tmp_path / "pi.bog") == read_bog_xml(tmp_path / "pid.bog")
    # ... the wire-sheet note on a default import discloses it ...
    assert "Td=180" in import_cdl_json(_pid_doc(180.0)).get_text_note()
    # ... so the concrete instance says so. PI with Td=0 may commission.
    dropped = [d for d in pid.export_diagnostics if d.fidelity is Fidelity.DROPPED_PARAMETER]
    assert dropped and "controllerType=PID" in dropped[0].message
    assert not [d for d in pi.export_diagnostics if d.blocking]
    import_cdl_json(_pid_doc(0.0), policy="commissioning")
    with pytest.raises(CommissioningExportError, match="controllerType=PID"):
        import_cdl_json(_pid_doc(180.0), policy="commissioning")


def test_pi_with_inactive_td_may_commission() -> None:
    """CDL PI leaves the derivative branch unused; a nonzero Td must not block."""
    doc = _pid_doc(0.1)
    doc["blocks"][0]["parameters"]["controllerType"] = "PI"
    built = import_cdl_json(doc, policy="commissioning", dev_note=False)
    assert not [d for d in built.export_diagnostics if d.blocking]


def test_unsupported_controller_type_blocks_commissioning() -> None:
    doc = _pid_doc(0.0)
    doc["blocks"][0]["parameters"]["controllerType"] = "PDI"
    with pytest.raises(CommissioningExportError, match="controllerType=PDI"):
        import_cdl_json(doc, policy="commissioning", dev_note=False)


def test_pi_with_k_not_1_commissions_after_unsaturated_station_check() -> None:
    doc = _pid_doc(0.0)
    doc["blocks"][0]["parameters"]["k"] = 2.0
    built = import_cdl_json(doc, policy="commissioning", dev_note=False)
    assert not [d for d in built.export_diagnostics if d.blocking]


def test_dropped_asserts_in_provenance_block_commissioning() -> None:
    doc = _load("official/Generic_AirEconomizerHighLimits.json")
    assert doc["provenance"]["dropped_asserts"]
    with pytest.raises(CommissioningExportError, match="Assert was discarded"):
        import_cdl_json(doc, policy="commissioning", dev_note=False)
    exploratory = import_cdl_json(doc, policy="exploratory", dev_note=False)
    ids = {d.block_id for d in exploratory.export_diagnostics if "Assert" in d.cdl_class}
    assert ids >= set(doc["provenance"]["dropped_asserts"])


def test_flatten_placeholders_block_commissioning() -> None:
    doc = {
        "name": "with_placeholder",
        "inputs": [],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [{"id": "c", "class": f"{R}.Sources.Constant", "parameters": {"k": 1.0}}],
        "connections": [{"from": "c", "to": "y"}],
        "provenance": {"placeholders": ["seq.unresolvedParam"]},
    }
    with pytest.raises(CommissioningExportError, match="placeholder"):
        import_cdl_json(doc, policy="commissioning", dev_note=False)


def test_civil_time_strict_import_fails_early() -> None:
    doc = {
        "name": "ct",
        "inputs": [],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [{"id": "civ", "class": f"{R}.Sources.CivilTime"}],
        "connections": [{"from": "civ", "to": "y"}],
    }
    with pytest.raises(ValueError, match="simulation-only"):
        import_cdl_json(doc, allow_approximate=False)
    builder = import_cdl_json(doc)  # exploratory import for offline replay
    assert any(d.fidelity is Fidelity.SIMULATION_ONLY for d in builder.export_diagnostics)


def test_stock_only_sequence_passes_commissioning(tmp_path: Path) -> None:
    builder = import_cdl_json(_load("elementary/reals_add.json"), policy="commissioning")
    assert builder.export_diagnostics
    assert all(d.fidelity is Fidelity.STOCK and not d.blocking for d in builder.export_diagnostics)
    builder.save(str(tmp_path / "add.bog"))


@pytest.mark.parametrize(
    ("load", "expected"),
    [(250.0, 1.25), (100.0, 1.0), (1000.0, 4.0), (400.0, 2.0)],
)
def test_chiller_example_is_fractional_capacity_demand(load: float, expected: float) -> None:
    graph = timed_graph_from_builder(import_cdl_json(_load("importer_fixtures/chiller_staging.json")))
    graph.reset(0.0)
    out = graph.evaluate({"Load_Tons": load, "Chiller_Capacity": 200.0})
    assert out["Chiller_Capacity_Demand"]["out"] == pytest.approx(expected)


def test_block_diagnostics_use_only_that_blocks_components() -> None:
    from bog_builder.cdl import Fidelity

    doc = {
        "name": "own",
        "inputs": [
            {"name": "a1", "type": "real", "default": 1.0},
            {"name": "a2", "type": "real", "default": 2.0},
            {"name": "TSet", "type": "real", "default": 295.15},
            {"name": "TZon", "type": "real", "default": 298.15},
        ],
        "outputs": [{"name": "y", "type": "real"}, {"name": "s", "type": "boolean"}],
        "blocks": [
            {"id": "a", "class": "Buildings.Controls.OBC.CDL.Reals.Add"},
            {"id": "a__b", "class": "Buildings.Controls.OBC.ASHRAE.G36.Generic.TimeSuppression"},
        ],
        "connections": [
            {"from": "a1", "to": "a.u1"},
            {"from": "a2", "to": "a.u2"},
            {"from": "a", "to": "y"},
            {"from": "TSet", "to": "a__b.TSet"},
            {"from": "TZon", "to": "a__b.TZon"},
            {"from": "a__b.yAftSup", "to": "s"},
        ],
    }
    from bog_builder.cdl import import_cdl_json

    diags = import_cdl_json(doc).export_diagnostics
    mine = [d for d in diags if d.block_id == "a"]
    assert mine and all(d.fidelity is Fidelity.STOCK and not d.blocking for d in mine)
    assert any(d.block_id == "a__b" and d.blocking for d in diags)


def test_commissioning_build_removes_stale_rejected_archive(tmp_path) -> None:
    import importlib.util

    script = REPO / "examples" / "cdl_bogs" / "build_cdl_bogs.py"
    spec = importlib.util.spec_from_file_location("build_cdl_bogs_under_test", script)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    stale = REPO / "examples" / "cdl_bogs" / "importer_fixtures" / "time_suppression.bog"
    stale.parent.mkdir(parents=True, exist_ok=True)
    stale.write_bytes(b"stale")
    report = tmp_path / "diag.json"
    code = mod.main(["--policy", "commissioning", "--quiet", "--diagnostics-json", str(report)])
    assert code == 1
    assert not stale.exists()
    data = json.loads(report.read_text(encoding="utf-8"))["sequences"]["importer_fixtures/time_suppression"]
    assert data["written"] is False and data["diagnostics"]


def _single_block_doc(cdl_class: str, parameters: dict | None = None) -> dict:
    return {
        "name": "one",
        "inputs": [],
        "outputs": [],
        "blocks": [{"id": "blk", "class": cdl_class, "parameters": parameters or {}}],
        "connections": [],
    }


@pytest.mark.parametrize("name", ["UnitDelay", "FirstOrderHold"])
def test_discrete_delay_placeholders_are_rejected_for_commissioning(name: str) -> None:
    doc = _single_block_doc(f"Buildings.Controls.OBC.CDL.Discrete.{name}", {"samplePeriod": 120.0})
    (diag,) = import_cdl_json(doc, dev_note=False).export_diagnostics
    assert diag.fidelity is Fidelity.UNDEMONSTRATED
    assert diag.blocking
    assert "samplePeriod is not exported" in diag.message
    with pytest.raises(CommissioningExportError, match="NumericDelay"):
        import_cdl_json(doc, policy="commissioning")


@pytest.mark.parametrize("name", ["Sampler", "ZeroOrderHold"])
def test_sampler_family_refuses_commissioning_via_sample_trigger(name: str) -> None:
    doc = _single_block_doc(f"Buildings.Controls.OBC.CDL.Discrete.{name}", {"samplePeriod": 120.0})
    diags = import_cdl_json(doc, dev_note=False).export_diagnostics
    assert any(d.fidelity is Fidelity.OFFLINE_SUBSTITUTE and d.blocking for d in diags)
    assert not any(d.fidelity is Fidelity.UNDEMONSTRATED for d in diags)
    with pytest.raises(CommissioningExportError, match="SampleTrigger|offline"):
        import_cdl_json(doc, policy="commissioning")


def test_modulo_is_rejected_for_commissioning() -> None:
    doc = _single_block_doc(f"{R}.Modulo")
    with pytest.raises(CommissioningExportError, match="negative operand"):
        import_cdl_json(doc, policy="commissioning")
    with pytest.raises(ValueError, match="approximate"):
        import_cdl_json(doc, allow_approximate=False)


@pytest.mark.parametrize(
    ("cdl", "match"),
    [
        (f"{R}.MultiplyByParameter", r"required parameter k"),
        (f"{R}.AddParameter", r"required parameter p"),
        (f"{R}.Limiter", r"uMin/uMax"),
    ],
)
def test_missing_required_parameters_block_commissioning(cdl: str, match: str) -> None:
    with pytest.raises(CommissioningExportError, match=match):
        import_cdl_json(_single_block_doc(cdl), policy="commissioning", dev_note=False)


@pytest.mark.parametrize(
    "cdl",
    [
        f"{R}.MatrixMax",
        f"{R}.MatrixMin",
        "Buildings.Controls.OBC.CDL.Routing.BooleanVectorReplicator",
        "Buildings.Controls.OBC.CDL.Routing.IntegerVectorReplicator",
        "Buildings.Controls.OBC.CDL.Routing.RealVectorReplicator",
    ],
)
def test_unsupported_classes_refuse_import(cdl: str) -> None:
    with pytest.raises(ValueError, match=r"No mapping|two-dimensional"):
        import_cdl_json(_single_block_doc(cdl), policy="exploratory", dev_note=False)


@pytest.mark.parametrize(("pre_u_start", "blocked"), [(False, False), (True, True)])
def test_pre_start_value_is_reported(pre_u_start: bool, blocked: bool) -> None:
    doc = _single_block_doc(
        "Buildings.Controls.OBC.CDL.Logical.Pre", {"pre_u_start": pre_u_start}
    )
    diagnostics = import_cdl_json(doc, dev_note=False).export_diagnostics
    assert any(d.blocking for d in diagnostics) is blocked
    if blocked:
        assert "pre_u_start=true is not exported" in diagnostics[0].message


def test_integrator_with_reset_is_registered_as_offline_only() -> None:
    from bog_builder.cdl import lookup_cdl_mapping

    mapping = lookup_cdl_mapping(f"{R}.IntegratorWithReset")
    assert mapping.kitcontrol_type == "cdlSim:IntegratorWithReset"
    (diag,) = import_cdl_json(_single_block_doc(f"{R}.IntegratorWithReset"), dev_note=False).export_diagnostics
    assert diag.fidelity is Fidelity.SIMULATION_ONLY
