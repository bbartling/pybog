"""Discrete.Sampler / ZeroOrderHold: SampleTrigger + NumericLatch (#88)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from bog_builder.bog_inspect import assert_valid_bog
from bog_builder.cdl import CommissioningExportError, ExportPolicy, import_cdl_json
from bog_builder.cdl.export_policy import Fidelity, blocking
from bog_builder.cdl.mapping import lookup_cdl_mapping
from bog_builder.cdl.timed_simulator import timed_graph_from_builder

REPO = Path(__file__).resolve().parents[2]
CDL_S = "Buildings.Controls.OBC.CDL.Discrete.Sampler"
CDL_Z = "Buildings.Controls.OBC.CDL.Discrete.ZeroOrderHold"


def _doc(cdl_class: str, *, sample_period: float = 1.0, y_start: float = 0.0) -> dict:
    return {
        "name": "sampler_sheet",
        "inputs": [{"name": "u", "type": "real", "default": 0.0}],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [
            {
                "id": "sam",
                "class": cdl_class,
                "parameters": {"samplePeriod": sample_period, "y_start": y_start},
            }
        ],
        "connections": [{"from": "u", "to": "sam.u"}, {"from": "sam.y", "to": "y"}],
    }


@pytest.mark.parametrize("cdl_class", [CDL_S, CDL_Z])
def test_sampler_maps_to_latch_composition(cdl_class: str) -> None:
    mapping = lookup_cdl_mapping(cdl_class)
    assert mapping is not None
    assert mapping.kitcontrol_type == "kitControl:NumericLatch"
    assert not mapping.offline_only


@pytest.mark.parametrize("cdl_class", [CDL_S, CDL_Z])
def test_sampler_saves_stock_without_cdlsim(cdl_class: str, tmp_path: Path) -> None:
    builder = import_cdl_json(_doc(cdl_class), policy="exploratory", dev_note=False)
    types = {n: c["type"] for n, c in builder._components.items()}
    assert types["sam"] == "kitControl:NumericLatch"
    assert types["sam__trig"] == "kitControl:OneShot"
    assert types["sam__trig__clk"] == "kitControl:MultiVibrator"
    out = tmp_path / "sampler.bog"
    builder.save(str(out))
    assert_valid_bog(out)
    assert "cdlSim" not in out.read_bytes().decode("latin-1", errors="ignore")


@pytest.mark.parametrize("cdl_class", [CDL_S, CDL_Z])
def test_sampler_commissioning_blocked_by_sample_trigger(cdl_class: str) -> None:
    with pytest.raises(CommissioningExportError, match="SampleTrigger|offline"):
        import_cdl_json(_doc(cdl_class), policy=ExportPolicy.COMMISSIONING, dev_note=False)
    diags = import_cdl_json(_doc(cdl_class), policy="exploratory", dev_note=False).export_diagnostics
    assert any(d.fidelity is Fidelity.OFFLINE_SUBSTITUTE for d in diags)
    assert not any(d.fidelity is Fidelity.UNDEMONSTRATED for d in diags)


def test_sampler_holds_between_sample_instants() -> None:
    builder = import_cdl_json(_doc(CDL_S, sample_period=1.0, y_start=-9.0), dev_note=False)
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    # t=0: SampleTrigger fires; Sampler samples at init (skip_initial_edge=False).
    assert graph.evaluate({"u": 3.0})["y"]["out"] == 3.0
    # Small step so phase >= last_dt and the trigger drops (coarse dt keeps it high).
    graph.advance(0.01)
    assert graph.evaluate({"u": 99.0})["y"]["out"] == 3.0
    graph.advance(0.99)  # next period edge
    assert graph.evaluate({"u": 7.0})["y"]["out"] == 7.0


def test_system_requests_sampler_findings_drop_numeric_delay() -> None:
    src = (
        REPO
        / "examples/cdl_bogs/sources/official/"
        "TerminalUnits_CoolingOnly_Subsequences_SystemRequests.json"
    )
    doc = json.loads(src.read_text(encoding="utf-8"))
    builder = import_cdl_json(doc, policy="exploratory", dev_note=False)
    blocked = blocking(builder.export_diagnostics)
    sampler_undemonstrated = [
        d
        for d in blocked
        if "Sampler" in d.cdl_class and d.fidelity is Fidelity.UNDEMONSTRATED
    ]
    assert not sampler_undemonstrated
    # Still commissioning-blocked (SampleTrigger offline_substitute + TrueDelay, …)
    assert blocked
