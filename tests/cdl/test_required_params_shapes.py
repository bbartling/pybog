"""Codex #122: required parameters, array shapes, and v14 defaults.

Under ``policy="commissioning"``, missing or malformed parameters must refuse
before an archive is written — not invent silent fallbacks (0/1 thresholds,
0 s delay, padded MultiSum gains, 1×1 MatrixGain, NaN constants).
"""

from __future__ import annotations

import math
import re

import pytest

from bog_builder.cdl import CommissioningExportError, import_cdl_json
from bog_builder.cdl.timed_simulator import timed_graph_from_builder

R = "Buildings.Controls.OBC.CDL.Reals"
I = "Buildings.Controls.OBC.CDL.Integers"
L = "Buildings.Controls.OBC.CDL.Logical"


def _unary(
    cdl_class: str,
    parameters: dict,
    *,
    u_type: str = "real",
    y_type: str | None = None,
) -> dict:
    y_type = y_type or u_type
    return {
        "name": "required_params",
        "inputs": [{"name": "u", "type": u_type, "default": 0}],
        "outputs": [{"name": "y", "type": y_type}],
        "blocks": [{"id": "blk", "class": cdl_class, "parameters": parameters}],
        "connections": [{"from": "u", "to": "blk.u"}, {"from": "blk", "to": "y"}],
    }


def _source_constant(cdl_class: str, y_type: str, parameters: dict | None = None) -> dict:
    return {
        "name": "const",
        "inputs": [],
        "outputs": [{"name": "y", "type": y_type}],
        "blocks": [{"id": "c", "class": cdl_class, "parameters": parameters or {}}],
        "connections": [{"from": "c", "to": "y"}],
    }


def _matrix_gain_doc(*, nin: int, nout: int, parameters: dict) -> dict:
    return {
        "name": "matrix_gain",
        "inputs": [
            {"name": f"u{i}", "type": "real", "default": 0.0} for i in range(1, nin + 1)
        ],
        "outputs": [{"name": f"y{i}", "type": "real"} for i in range(1, nout + 1)],
        "blocks": [{"id": "a", "class": f"{R}.MatrixGain", "parameters": parameters}],
        "connections": (
            [{"from": f"u{i}", "to": f"a.u{i}"} for i in range(1, nin + 1)]
            + [{"from": f"a.y{i}", "to": f"y{i}"} for i in range(1, nout + 1)]
        ),
    }


def test_hysteresis_missing_both_thresholds_refused_under_commissioning() -> None:
    """Codex: neither uLow nor uHigh invents 0 and 1 today."""
    doc = _unary(f"{R}.Hysteresis", {}, y_type="boolean")
    with pytest.raises(CommissioningExportError, match=r"uLow|uHigh|threshold|required"):
        import_cdl_json(doc, policy="commissioning", dev_note=False)


def test_true_delay_missing_delay_time_refused_under_commissioning() -> None:
    """Codex: omitted delayTime becomes a zero-second BooleanDelay."""
    doc = _unary(f"{L}.TrueDelay", {}, u_type="boolean", y_type="boolean")
    with pytest.raises(CommissioningExportError, match=r"delayTime|required"):
        import_cdl_json(doc, policy="commissioning", dev_note=False)


def test_integers_add_parameter_missing_p_refused_under_commissioning() -> None:
    """Codex: Integers.AddParameter without p adds 0."""
    doc = _unary(f"{I}.AddParameter", {}, u_type="integer", y_type="integer")
    with pytest.raises(CommissioningExportError, match=r"required parameter p"):
        import_cdl_json(doc, policy="commissioning", dev_note=False)


def test_reals_round_missing_n_refused_under_commissioning() -> None:
    """Codex: Round without n uses n=0 (truncation scale)."""
    doc = _unary(f"{R}.Round", {})
    with pytest.raises(CommissioningExportError, match=r"required parameter n|\bn\b"):
        import_cdl_json(doc, policy="commissioning", dev_note=False)


@pytest.mark.parametrize(
    ("cdl_class", "y_type"),
    [
        (f"{R}.Sources.Constant", "real"),
        (f"{I}.Sources.Constant", "integer"),
        (f"{L}.Sources.Constant", "boolean"),
    ],
)
def test_sources_constant_missing_k_refused_under_commissioning(
    cdl_class: str, y_type: str
) -> None:
    """Codex: Sources.*Constant without k become 0 / false."""
    with pytest.raises(CommissioningExportError, match=r"required parameter k|\bk\b"):
        import_cdl_json(
            _source_constant(cdl_class, y_type),
            policy="commissioning",
            dev_note=False,
        )


def test_limiter_u_min_above_u_max_refused_under_commissioning() -> None:
    """Codex / v14: Limiter asserts uMax >= uMin; uMin=8, uMax=2 must refuse."""
    doc = _unary(f"{R}.Limiter", {"uMin": 8, "uMax": 2})
    with pytest.raises(CommissioningExportError, match=r"uMin|uMax|order"):
        import_cdl_json(doc, policy="commissioning", dev_note=False)


def test_limiter_non_finite_bounds_refused_under_commissioning() -> None:
    doc = _unary(f"{R}.Limiter", {"uMin": float("nan"), "uMax": 1.0})
    with pytest.raises(CommissioningExportError, match=r"finite|uMin|uMax"):
        import_cdl_json(doc, policy="commissioning", dev_note=False)


def test_multisum_empty_k_zero_nin_commissions() -> None:
    """v14 default nin=0: parameters={\"k\": []} with no inputs must not reject."""
    doc = {
        "name": "multisum_zero",
        "inputs": [],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [
            {
                "id": "m",
                "class": f"{R}.MultiSum",
                "parameters": {"k": []},
            }
        ],
        "connections": [{"from": "m", "to": "y"}],
    }
    import_cdl_json(doc, policy="commissioning", dev_note=False)


def test_multisum_k_length_must_match_nin_under_commissioning() -> None:
    """Codex: nin=2 with k=[4] pads the last coefficient to 1.0."""
    doc = {
        "name": "multisum",
        "inputs": [
            {"name": "u1", "type": "real", "default": 0.0},
            {"name": "u2", "type": "real", "default": 0.0},
        ],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [
            {
                "id": "m",
                "class": f"{R}.MultiSum",
                "parameters": {"nin": 2, "k": [4]},
            }
        ],
        "connections": [
            {"from": "u1", "to": "m.u1"},
            {"from": "u2", "to": "m.u2"},
            {"from": "m", "to": "y"},
        ],
    }
    with pytest.raises(CommissioningExportError, match=r"k|nin|length|coefficient"):
        import_cdl_json(doc, policy="commissioning", dev_note=False)


def test_matrix_gain_default_is_v14_2x2_identity_or_refuses_1x1() -> None:
    """v14 MatrixGain default K is identity(2); inventing [[1]] is forbidden.

    Accept either: refuse omitted K under commissioning, or install the legal
    2×2 identity so u1/u2 → y1/y2 pass through.
    """
    doc_2x2 = _matrix_gain_doc(nin=2, nout=2, parameters={})
    try:
        builder = import_cdl_json(doc_2x2, policy="commissioning", dev_note=False)
    except CommissioningExportError as exc:
        assert re.search(r"K|2\s*[×x]\s*2|identity|required|default", str(exc), re.I)
        return

    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    result = graph.evaluate({"u1": 3.0, "u2": 5.0})
    assert result["y1"]["out"] == 3.0
    assert result["y2"]["out"] == 5.0

    # Smoking gun: a lone u1/y1 wiring must not silently commission as 1×1.
    doc_1x1 = _matrix_gain_doc(nin=1, nout=1, parameters={})
    with pytest.raises(CommissioningExportError, match=r"K|2\s*[×x]\s*2|identity|required"):
        import_cdl_json(doc_1x1, policy="commissioning", dev_note=False)


def test_multiply_by_parameter_nan_k_refused_under_commissioning() -> None:
    """Codex: a NaN gain via the Python API serializes today; commissioning must refuse."""
    doc = _unary(f"{R}.MultiplyByParameter", {"k": float("nan")})
    with pytest.raises(CommissioningExportError, match=r"nan|nonfinite|finite|k"):
        import_cdl_json(doc, policy="commissioning", dev_note=False)

    # Guard the smoking gun: exploratory still invents a NumericConst with NaN.
    exploratory = import_cdl_json(doc, policy="exploratory", dev_note=False)
    assert math.isnan(float(exploratory._components["blk__k"]["properties"]["value"]))
