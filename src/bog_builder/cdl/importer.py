"""CDL-JSON importer that builds a :class:`BogFolderBuilder` graph."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from bog_builder import BogFolderBuilder
from bog_builder.models import validate_niagara_name

from .compose import (
    NUMERIC_SELECT_INPUTS,
    install_add_parameter,
    install_boolean_extractor,
    install_boolean_to_integer,
    install_boolean_to_real,
    install_calendar_time,
    install_change,
    install_civil_time,
    install_compare_hysteresis,
    install_derivative,
    install_dewpoint_tdrybul_phi,
    install_edge,
    install_extractor,
    install_falling_edge,
    install_gain,
    install_greater_equal_threshold,
    install_greater_threshold,
    install_hysteresis,
    install_integer_change,
    install_integer_time_table,
    install_integer_to_real,
    install_integrator_with_reset,
    install_latch,
    install_less_equal_threshold,
    install_less_threshold,
    install_lim_pid,
    install_limit_slew_rate,
    install_limiter,
    install_line_reset,
    install_logical_time_table,
    install_matrix_gain,
    install_moving_average,
    install_multi_and,
    install_multi_max,
    install_multi_min,
    install_multi_or,
    install_multisum,
    install_nand,
    install_nor,
    install_numeric_pulse_source,
    install_on_counter,
    install_pid_loop,
    install_proof,
    install_pulse_source,
    install_ramp,
    install_ramp_source,
    install_real_to_boolean,
    install_real_to_integer,
    install_round,
    install_sample_trigger,
    install_sampler,
    install_sin_source,
    install_sort,
    install_specific_enthalpy_tdrybul_phi,
    install_stage,
    install_sun_rise_set,
    install_time_suppression,
    install_time_table,
    install_timer,
    install_timer_accumulating,
    install_timer_passed,
    install_toggle,
    install_triggered_max,
    install_triggered_moving_mean,
    install_triggered_sampler,
    install_trim_and_respond,
    install_true_delay,
    install_true_false_hold,
    install_variable_pulse,
    install_wetbulb_tdrybul_phi,
    round_scale,
    truthy_param,
)
from .dev_note import build_dev_note
from .export_policy import (
    CommissioningExportError,
    ExportDiagnostic,
    ExportPolicy,
    Fidelity,
    blocking,
    diagnose_block,
)
from .mapping import MappingKind, lookup_cdl_mapping

_BUILDER_HOOKS = {
    "kitControl:Add": "add_add",
    "kitControl:Subtract": "add_subtract",
    "kitControl:Multiply": "add_multiply",
    "kitControl:Divide": "add_divide",
    "kitControl:Average": "add_average",
    "kitControl:GreaterThan": "add_greater_than",
    "kitControl:GreaterThanEqual": "add_greater_than_equal",
    "kitControl:LessThan": "add_less_than",
    "kitControl:LessThanEqual": "add_less_than_equal",
    "kitControl:Equal": "add_equal",
    "kitControl:NotEqual": "add_not_equal",
    "kitControl:And": "add_and",
    "kitControl:Or": "add_or",
    "kitControl:Xor": "add_xor",
    "kitControl:Not": "add_not",
    "kitControl:OneShot": "add_one_shot",
    "kitControl:NumericConst": "add_numeric_const",
    "kitControl:BooleanConst": "add_boolean_const",
    "kitControl:AbsValue": "add_abs_value",
    "kitControl:Sine": "add_sine",
    "kitControl:Cosine": "add_cosine",
    "kitControl:Tangent": "add_tangent",
    "kitControl:ArcSine": "add_arc_sine",
    "kitControl:ArcCosine": "add_arc_cosine",
    "kitControl:ArcTangent": "add_arc_tangent",
    "kitControl:ArcTangent2": "add_arc_tangent2",
    "kitControl:Exponential": "add_exponential",
    "kitControl:LogNatural": "add_log_natural",
    "kitControl:LogBase10": "add_log_base10",
    "kitControl:SquareRoot": "add_square_root",
    "kitControl:Derivative": "add_derivative",
    "kitControl:Maximum": "add_maximum",
    "kitControl:Minimum": "add_minimum",
    "kitControl:Modulus": "add_modulus",
    "kitControl:NumericSwitch": "add_numeric_switch",
    "kitControl:BooleanSwitch": "add_boolean_switch",
    "kitControl:Reset": "add_reset",
    "kitControl:LoopPoint": "add_loop_point",
    "kitControl:BooleanDelay": "add_boolean_delay",
    "kitControl:BooleanLatch": "add_boolean_latch",
    "kitControl:NumericDelay": "add_numeric_delay",
}

_COMPOSITE_BY_CLASS: dict[str, Callable[..., str]] = {
    "Buildings.Controls.OBC.CDL.Reals.Gain": install_gain,
    "Buildings.Controls.OBC.CDL.Logical.TrueDelay": install_true_delay,
    "Buildings.Controls.OBC.CDL.Logical.TrueFalseHold": install_true_false_hold,
    "Buildings.Controls.OBC.CDL.Logical.Latch": install_latch,
    # Logical.Timer: install_timer_passed (stock) or install_timer (offline) chosen in _lower_block.
    "Buildings.Controls.OBC.CDL.Reals.MultiplyByParameter": install_gain,
    "Buildings.Controls.OBC.CDL.Reals.Derivative": install_derivative,
    "Buildings.Controls.OBC.CDL.Reals.Sources.CivilTime": install_civil_time,
    "Buildings.Controls.OBC.CDL.Reals.Sources.CalendarTime": install_calendar_time,
    "Buildings.Controls.OBC.CDL.Logical.MultiOr": install_multi_or,
    "Buildings.Controls.OBC.CDL.Reals.Limiter": install_limiter,
    "Buildings.Controls.OBC.CDL.Reals.Line": install_line_reset,
    "Buildings.Controls.OBC.CDL.Reals.PID": install_pid_loop,
    "Buildings.Controls.OBC.CDL.Reals.PIDWithReset": install_pid_loop,
    "Buildings.Controls.OBC.CDL.Routing.RealExtractor": install_extractor,
    "Buildings.Controls.OBC.CDL.Routing.IntegerExtractor": install_extractor,
    "Buildings.Controls.OBC.CDL.Routing.BooleanExtractor": install_boolean_extractor,
    "Buildings.Controls.OBC.CDL.Reals.LimPID": install_lim_pid,
    "Buildings.Controls.OBC.CDL.Reals.Hysteresis": install_hysteresis,
    "Buildings.Controls.OBC.CDL.Reals.G36.TrimAndRespond": install_trim_and_respond,
    "Buildings.Controls.OBC.CDL.Reals.LimitSlewRate": install_limit_slew_rate,
    "Buildings.Controls.OBC.CDL.Reals.Ramp": install_ramp,
    "Buildings.Controls.OBC.CDL.Reals.Sources.Ramp": install_ramp_source,
    "Buildings.Controls.OBC.CDL.Reals.Sources.Sin": install_sin_source,
    "Buildings.Controls.OBC.CDL.Logical.Sources.Pulse": install_pulse_source,
    "Buildings.Controls.OBC.CDL.Reals.Sources.Pulse": install_numeric_pulse_source,
    "Buildings.Controls.OBC.CDL.Integers.Sources.Pulse": install_numeric_pulse_source,
    "Buildings.Controls.OBC.CDL.Integers.Sources.TimeTable": install_integer_time_table,
    "Buildings.Controls.OBC.CDL.Logical.Sources.TimeTable": install_logical_time_table,
    "Buildings.Controls.OBC.CDL.Discrete.TriggeredMax": install_triggered_max,
    "Buildings.Controls.OBC.CDL.Discrete.TriggeredMovingMean": install_triggered_moving_mean,
    "Buildings.Controls.OBC.CDL.Integers.Change": install_integer_change,
    "Buildings.Controls.OBC.CDL.Reals.MovingAverage": install_moving_average,
    "Buildings.Controls.OBC.CDL.Logical.TimerAccumulating": install_timer_accumulating,
    "Buildings.Controls.OBC.CDL.Integers.OnCounter": install_on_counter,
    "Buildings.Controls.OBC.CDL.Logical.Toggle": install_toggle,
    "Buildings.Controls.OBC.CDL.Integers.Stage": install_stage,
    "Buildings.Controls.OBC.CDL.Utilities.SunRiseSet": install_sun_rise_set,
    "Buildings.Controls.OBC.CDL.Reals.Sort": install_sort,
    "Buildings.Controls.OBC.CDL.Logical.VariablePulse": install_variable_pulse,
    "Buildings.Controls.OBC.CDL.Logical.Proof": install_proof,
    "Buildings.Controls.OBC.CDL.Reals.MatrixGain": install_matrix_gain,
    "Buildings.Controls.OBC.CDL.Reals.MultiSum": install_multisum,
    "Buildings.Controls.OBC.CDL.Reals.IntegratorWithReset": install_integrator_with_reset,
    "Buildings.Controls.OBC.CDL.Conversions.BooleanToReal": install_boolean_to_real,
    "Buildings.Controls.OBC.CDL.Conversions.RealToBoolean": install_real_to_boolean,
    "Buildings.Controls.OBC.CDL.Conversions.IntegerToReal": install_integer_to_real,
    "Buildings.Controls.OBC.CDL.Logical.Edge": install_edge,
    "Buildings.Controls.OBC.CDL.Logical.FallingEdge": install_falling_edge,
    "Buildings.Controls.OBC.CDL.Logical.Change": install_change,
    "Buildings.Controls.OBC.CDL.Discrete.TriggeredSampler": install_triggered_sampler,
    "Buildings.Controls.OBC.CDL.Discrete.Sampler": install_sampler,
    "Buildings.Controls.OBC.CDL.Discrete.ZeroOrderHold": install_sampler,
    "Buildings.Controls.OBC.CDL.Logical.Nand": install_nand,
    "Buildings.Controls.OBC.CDL.Logical.Nor": install_nor,
    "Buildings.Controls.OBC.CDL.Logical.MultiAnd": install_multi_and,
    "Buildings.Controls.OBC.CDL.Logical.Sources.SampleTrigger": install_sample_trigger,
    "Buildings.Controls.OBC.CDL.Psychrometrics.WetBulb_TDryBulPhi": install_wetbulb_tdrybul_phi,
    "Buildings.Controls.OBC.CDL.Psychrometrics.DewPoint_TDryBulPhi": install_dewpoint_tdrybul_phi,
    "Buildings.Controls.OBC.CDL.Psychrometrics.SpecificEnthalpy_TDryBulPhi": install_specific_enthalpy_tdrybul_phi,
    "Buildings.Controls.OBC.ASHRAE.G36.Generic.TimeSuppression": install_time_suppression,
    "Buildings.Controls.OBC.CDL.Reals.AddParameter": install_add_parameter,
    "Buildings.Controls.OBC.CDL.Integers.AddParameter": install_add_parameter,
    "Buildings.Controls.OBC.CDL.Reals.GreaterThreshold": install_greater_threshold,
    "Buildings.Controls.OBC.CDL.Reals.LessThreshold": install_less_threshold,
    "Buildings.Controls.OBC.CDL.Integers.GreaterThreshold": install_greater_threshold,
    "Buildings.Controls.OBC.CDL.Integers.GreaterEqualThreshold": install_greater_equal_threshold,
    "Buildings.Controls.OBC.CDL.Integers.LessThreshold": install_less_threshold,
    "Buildings.Controls.OBC.CDL.Integers.LessEqualThreshold": install_less_equal_threshold,
    "Buildings.Controls.OBC.CDL.Reals.MultiMax": install_multi_max,
    "Buildings.Controls.OBC.CDL.Reals.MultiMin": install_multi_min,
    "Buildings.Controls.OBC.CDL.Reals.Round": install_round,
    "Buildings.Controls.OBC.CDL.Conversions.RealToInteger": install_real_to_integer,
    "Buildings.Controls.OBC.CDL.Conversions.BooleanToInteger": install_boolean_to_integer,
    "Buildings.Controls.OBC.CDL.Integers.MultiSum": install_multisum,
    "Buildings.Controls.OBC.CDL.Reals.Sources.TimeTable": install_time_table,
}

SlotRef = tuple[str, str]
InputMap = dict[str, SlotRef | list[SlotRef]]


@dataclass
class _PortMap:
    output_component: str
    output_slot: str = "out"
    inputs: InputMap | None = None
    output_names: tuple[str, ...] = ("y", "out")
    #: Named CDL outputs that resolve to a specific component/slot (multi-out blocks).
    outputs: dict[str, SlotRef] | None = None
    #: CDL outputs with no stock equivalent, mapped to the reason links fail.
    unsupported_outputs: dict[str, str] | None = None



# Fidelities that mean the archive does not hold the block the offline result came from.
_STRICT_REJECT = frozenset({Fidelity.SIMULATION_ONLY, Fidelity.OFFLINE_SUBSTITUTE})


def _extend_strict(
    diagnostics: list[ExportDiagnostic],
    block_diagnostics: list[ExportDiagnostic],
    allow_approximate: bool,
) -> None:
    """Record one block's diagnostics; in strict mode reject non-stock lowerings.

    The registry check runs before lowering, but some lowerings depend on
    parameters (``Reals.Greater``/``Less`` with ``h > 0``), so strict mode also
    checks what was actually emitted for this instance.
    """
    diagnostics.extend(block_diagnostics)
    if allow_approximate:
        return
    bad = [d for d in block_diagnostics if d.fidelity in _STRICT_REJECT]
    if bad:
        d = bad[0]
        raise ValueError(
            f"CDL class {d.cdl_class!r} (block {d.block_id!r}) lowers to "
            f"{d.niagara_target} which is {d.fidelity.value}: {d.message}. "
            "Set allow_approximate=True to import it for offline replay only."
        )


_CDL_PACKAGE = "Buildings.Controls.OBC.CDL."


def _niagara_root_folder_name(name: str) -> str:
    """Return a legal Niagara root folder name for a CDL document ``name``.

    Programmatic :class:`BogFolderBuilder` callers still get a hard reject for
    illegal names. The importer soft-sanitizes Modelica-style dotted names so
    convert/save does not emit archives Workbench refuses with IllegalNameException.
    """
    try:
        return validate_niagara_name(name, kind="root folder name")
    except ValueError:
        cleaned = re.sub(r"[^A-Za-z0-9_]+", "_", name).strip("_")
        if not cleaned:
            cleaned = "CDL_Sequence"
        if cleaned[0].isdigit():
            cleaned = f"CDL_{cleaned}"
        return validate_niagara_name(cleaned, kind="root folder name")


def _no_mapping_error(cdl_class: str) -> ValueError:
    if cdl_class.startswith("Buildings.Controls.OBC.") and not cdl_class.startswith(_CDL_PACKAGE):
        return ValueError(
            f"No mapping for CDL class {cdl_class!r}: it is a composite sequence, not an "
            "elementary CDL block. Flatten the enclosing class first "
            "(python -m bog_builder.cdl.flatten, see docs/making-cdl.md)."
        )
    mapping = lookup_cdl_mapping(cdl_class)
    if mapping is not None and mapping.notes:
        # A v14 class the registry lists as not lowered, with what is missing.
        return ValueError(f"No mapping for CDL class {cdl_class!r}\nReason: {mapping.notes}")
    return ValueError(f"No mapping for CDL class {cdl_class!r}")


def _lowering_error(block_id: str, cdl_class: str, exc: Exception) -> ValueError:
    """``exc`` from lowering one block, with the block it came from."""
    text = str(exc)
    hint = ""
    kind = None
    if "could not convert string to float" in text or "invalid literal for int" in text:
        kind = "a number"
    elif "not a Boolean value" in text:
        kind = "true or false"
    if kind:
        hint = (
            f" A parameter value must be {kind} here, not a reference or an expression. "
            "For CXF input, give the referenced parameter a value with "
            "import_cxf(..., parameters={...})."
        )
    return ValueError(f"Block {block_id!r} ({cdl_class}): {text}.{hint}")


def _timer_blocks_wiring_y(document: dict[str, Any]) -> frozenset[str]:
    """Block ids whose ``Logical.Timer.y`` is linked (need offline ``cdlSim:Timer``)."""
    timer_ids = {
        b["id"]
        for b in document.get("blocks", [])
        if b.get("class") == "Buildings.Controls.OBC.CDL.Logical.Timer"
    }
    needed: set[str] = set()
    for conn in document.get("connections", []):
        src = conn.get("from", "")
        if "." not in src:
            continue
        block_id, port = src.split(".", 1)
        if block_id in timer_ids and port == "y":
            needed.add(block_id)
    return frozenset(needed)


def _lower_block(
    builder: BogFolderBuilder,
    block_id: str,
    cdl_class: str,
    kit_type: str | None,
    params: dict[str, Any],
    const_ids: set[str],
    *,
    timer_needs_y: frozenset[str] = frozenset(),
) -> _PortMap:
    """Add the stock blocks for one CDL block and return how its ports map."""
    if (
        cdl_class
        in ("Buildings.Controls.OBC.CDL.Reals.Greater", "Buildings.Controls.OBC.CDL.Reals.Less")
        and float(params.get("h", 0.0)) >= 1e-10
    ):
        op = "greater" if cdl_class.endswith("Greater") else "less"
        out_id = install_compare_hysteresis(builder, block_id, params, op)
        return _compare_hysteresis_port_map(block_id, out_id, ("u1", "u2"))
    if cdl_class == "Buildings.Controls.OBC.CDL.Logical.Timer":
        if block_id in timer_needs_y:
            out_id = install_timer(builder, block_id, params)
            return _PortMap(
                out_id,
                inputs={"u": (out_id, "in")},
                output_names=("y", "out", "passed"),
                outputs={
                    "y": (out_id, "out"),
                    "out": (out_id, "out"),
                    "passed": (out_id, "passed"),
                },
            )
        out_id = install_timer_passed(builder, block_id, params)
        return _PortMap(
            out_id,
            inputs={"u": (block_id, "in")},
            output_names=("passed",),
            unsupported_outputs={
                "y": "Timer elapsed-time output y requires offline cdlSim:Timer "
                "(passed-only sequences use BooleanDelay)",
            },
        )
    if cdl_class in _COMPOSITE_BY_CLASS:
        out_id = _COMPOSITE_BY_CLASS[cdl_class](builder, block_id, params)
        return _composite_port_map(cdl_class, block_id, out_id, params)

    assert kit_type is not None
    if kit_type == "kitControl:NumericConst":
        raw = params.get("k", params.get("value", 0.0))
        if isinstance(raw, bool):
            raise ValueError(f"parameter k must be a number, got {raw!r}")
        builder.add_numeric_const(block_id, value=float(raw))
        const_ids.add(block_id)
    elif kit_type == "kitControl:BooleanConst":
        builder.add_boolean_const(
            block_id, value=truthy_param(params.get("k", params.get("value", False)))
        )
        const_ids.add(block_id)
    elif kit_type == "kitControl:BooleanDelay":
        # Logical.Pre: y = pre(u) has no duration, so neither delay is set.
        builder.add_boolean_delay(block_id, on_delay=0, off_delay=0)
    elif kit_type == "kitControl:Reset":
        install_line_reset(builder, block_id, params)
    elif kit_type == "kitControl:LoopPoint":
        install_pid_loop(builder, block_id, params)
    else:
        hook = _BUILDER_HOOKS.get(kit_type)
        if hook is None:
            raise ValueError(f"No builder hook for {kit_type}")
        getattr(builder, hook)(block_id)
    return _default_port_map(cdl_class, kit_type, block_id)


def _created(builder: BogFolderBuilder, n_before: int) -> list[str]:
    """Component names added since ``n_before`` (insertion order is preserved)."""
    return list(builder._components)[n_before:]


def import_cdl_json(
    document: dict[str, Any],
    *,
    allow_approximate: bool = True,
    policy: ExportPolicy | str = ExportPolicy.EXPLORATORY,
    dev_note: bool = True,
    handle_base: int = 0,
) -> BogFolderBuilder:
    """Build a :class:`BogFolderBuilder` from a CDL-JSON document.

    ``allow_approximate=False`` accepts only blocks mapped ``exact`` that also
    have a stock Niagara target (simulation-only classes are rejected here
    rather than at :meth:`BogFolderBuilder.save`).

    ``policy`` selects the export policy (see :mod:`bog_builder.cdl.export_policy`).
    ``"exploratory"`` (default) emits every mappable block. ``"commissioning"``
    raises :class:`CommissioningExportError` listing every block whose deployed
    behavior would differ from the offline result. In both cases the per-block
    findings are on ``builder.export_diagnostics``.

    ``dev_note`` (default ``True``) adds a wire-sheet text note describing the
    sequence, its inputs and outputs, and any stand-in blocks
    (see :mod:`bog_builder.cdl.dev_note`).

    ``handle_base`` offsets Niagara ``h:`` ords. When several archives will be
    pasted into one station folder, give each a disjoint base (for example
    ``index * 0x1000``) so links are not remapped onto the wrong sheet.
    """
    policy = ExportPolicy(policy)
    _validate_original_cdl_graph(document, policy)
    document = _fold_routing(document)
    name = document.get("name", "CDL_Sequence")
    if not isinstance(name, str) or not name.strip():
        name = "CDL_Sequence"
    # Root folder becomes the Niagara folder name. Modelica/CDL docs often use
    # dotted FQ names; sanitize those so Workbench does not raise IllegalNameException.
    name = _niagara_root_folder_name(name)
    builder = BogFolderBuilder(name, debug=False, handle_base=handle_base)
    diagnostics: list[ExportDiagnostic] = []

    for entry in document.get("inputs", []):
        _add_interface_point(builder, entry, writable=True)
    for entry in document.get("outputs", []):
        _add_interface_point(builder, entry, writable=False)

    const_ids: set[str] = set()
    port_maps: dict[str, _PortMap] = {}
    not_exported: set[str] = set()
    timer_needs_y = _timer_blocks_wiring_y(document)

    for block in document.get("blocks", []):
        block_id = block["id"]
        cdl_class = block["class"]
        mapping = lookup_cdl_mapping(cdl_class)
        if mapping is None or not mapping.supported:
            raise _no_mapping_error(cdl_class)
        if mapping.kind == MappingKind.UNSUPPORTED:
            raise ValueError(f"CDL class {cdl_class!r} is unsupported in kitControl.")
        if mapping.kind != MappingKind.EXACT and not allow_approximate:
            raise ValueError(
                f"CDL class {cdl_class!r} is {mapping.kind.value}; "
                "set allow_approximate=True to import."
            )
        if (
            not allow_approximate
            and mapping.kitcontrol_type
            and mapping.kitcontrol_type.startswith("cdlSim:")
        ):
            raise ValueError(
                f"CDL class {cdl_class!r} (block {block['id']!r}) is simulation-only: "
                f"{mapping.kitcontrol_type} has no stock Niagara block, so the result "
                "cannot be saved as a .bog. Set allow_approximate=True to import it for "
                "offline replay only."
            )

        if cdl_class == _ASSERT:
            not_exported.add(block_id)
            diagnostics.append(
                ExportDiagnostic(
                    block_id,
                    cdl_class,
                    "no block",
                    Fidelity.UNDEMONSTRATED,
                    "Utilities.Assert is not exported: the archive carries no check "
                    "and raises no warning when u is false",
                    True,
                )
            )
            continue

        params = block.get("parameters", {})
        n_before = len(builder._components)
        try:
            port_maps[block_id] = _lower_block(
                builder,
                block_id,
                cdl_class,
                mapping.kitcontrol_type,
                params,
                const_ids,
                timer_needs_y=timer_needs_y,
            )
        except (TypeError, ValueError) as exc:
            raise _lowering_error(block_id, cdl_class, exc) from exc
        _extend_strict(
            diagnostics,
            diagnose_block(builder, block_id, cdl_class, params, _created(builder, n_before)),
            allow_approximate,
        )

    for conn in document.get("connections", []):
        if conn["to"].split(".", 1)[0] in not_exported:
            continue
        src, src_slot = _parse_endpoint(
            conn["from"], const_ids, port_maps, is_source=True
        )
        for tgt, tgt_slot in _parse_target_endpoints(
            conn["to"], const_ids, port_maps
        ):
            builder.add_link(src, src_slot, tgt, tgt_slot)

    builder._cdl_output_alias = {
        block_id: pm.output_component for block_id, pm in port_maps.items()
    }
    prov = document.get("provenance") or {}
    # Flatten provenance lists Asserts that never become document blocks.
    for aid in prov.get("dropped_asserts") or []:
        diagnostics.append(
            ExportDiagnostic(
                str(aid),
                _ASSERT,
                "no block",
                Fidelity.UNDEMONSTRATED,
                "Utilities.Assert was discarded when the sequence was flattened; "
                "the archive carries no check when u is false",
                True,
            )
        )
    placeholders = prov.get("placeholders") or []
    if placeholders:
        names = ", ".join(sorted(placeholders))
        diagnostics.append(
            ExportDiagnostic(
                "provenance",
                document.get("cdl_class") or document.get("name", ""),
                "flatten placeholder",
                Fidelity.DROPPED_PARAMETER,
                "Flatten left parameter(s) with no value anywhere and filled them "
                f"with placeholders ({names}); set real values before commissioning",
                True,
            )
        )
    builder.export_diagnostics = diagnostics
    if policy is ExportPolicy.COMMISSIONING:
        rejected = blocking(diagnostics)
        if rejected:
            raise CommissioningExportError(rejected, diagnostics)
    if dev_note:
        builder.set_text_note(build_dev_note(document, diagnostics, policy.value))
    return builder


_ASSERT = "Buildings.Controls.OBC.CDL.Utilities.Assert"
_ROUTING = "Buildings.Controls.OBC.CDL.Routing."
_KINDS = ("Boolean", "Integer", "Real")
_REPLICATORS = frozenset(f"{_ROUTING}{k}ScalarReplicator" for k in _KINDS)
_EXTRACT_SIGNALS = frozenset(f"{_ROUTING}{k}ExtractSignal" for k in _KINDS)
_VECTOR_FILTERS = frozenset(f"{_ROUTING}{k}VectorFilter" for k in _KINDS)
_FOLDED = _REPLICATORS | _EXTRACT_SIGNALS | _VECTOR_FILTERS
_REALS_ADD = "Buildings.Controls.OBC.CDL.Reals.Add"
_BOOLEAN_TO_NUMERIC = frozenset(
    {
        "Buildings.Controls.OBC.CDL.Conversions.BooleanToReal",
        "Buildings.Controls.OBC.CDL.Conversions.BooleanToInteger",
    }
)
_REAL_TO_BOOLEAN = frozenset({"Buildings.Controls.OBC.CDL.Conversions.RealToBoolean"})
_INTEGER_TO_REAL = frozenset({"Buildings.Controls.OBC.CDL.Conversions.IntegerToReal"})
_REAL_TO_INTEGER = frozenset({"Buildings.Controls.OBC.CDL.Conversions.RealToInteger"})
# Includes Approximate / G36 ports that lower to Boolean Niagara slots
# (e.g. TrimAndRespond.uTim -> NumericLatch.clock).
_BOOLEAN_CONNECTOR_NAMES = frozenset(
    {"trigger", "active", "reset", "clr", "enable", "uTim"}
)
# Comparator / hysteresis ``y`` is Boolean even when the class lives in Reals or Integers.
_BOOLEAN_Y_CLASSES = frozenset(
    f"{_CDL_PACKAGE}{name}"
    for name in (
        "Reals.Greater",
        "Reals.Less",
        "Reals.GreaterThreshold",
        "Reals.LessThreshold",
        "Reals.Hysteresis",
        "Integers.Equal",
        "Integers.Greater",
        "Integers.GreaterEqual",
        "Integers.GreaterEqualThreshold",
        "Integers.GreaterThreshold",
        "Integers.Less",
        "Integers.LessEqual",
        "Integers.LessEqualThreshold",
        "Integers.LessThreshold",
    )
)
_TIMER_CLASSES = frozenset(
    {
        f"{_CDL_PACKAGE}Logical.Timer",
        f"{_CDL_PACKAGE}Logical.TimerAccumulating",
    }
)
_INTEGER_CHANGE = f"{_CDL_PACKAGE}Integers.Change"
_SUN_RISE_SET = f"{_CDL_PACKAGE}Utilities.SunRiseSet"


def _canonical_endpoint(endpoint: str) -> str:
    """Normalize ``blk.u[1]`` to ``blk.u1`` so driver checks share one key."""
    if "." not in endpoint:
        return endpoint
    block_id, port = endpoint.split(".", 1)
    return f"{block_id}.{_normalize_cdl_slot(port)}"


def _split_endpoint(endpoint: str) -> tuple[str, str | None]:
    if "." not in endpoint:
        return endpoint, None
    name, port = endpoint.split(".", 1)
    return name, _normalize_cdl_slot(port)


def _cdl_package_kind(cdl_class: str) -> str | None:
    """Fallback kind from the CDL package when a connector is not mixed-type.

    Do not use this for Boolean↔Real checks: ``Reals.Greater.y`` is Boolean and
    ``Logical.Timer.y`` is Real. Prefer :func:`_block_output_kind` /
    :func:`_block_input_kind`.
    """
    rest = cdl_class.removeprefix(_CDL_PACKAGE)
    if rest.startswith("Logical.") or rest.startswith("Utilities."):
        return "boolean"
    if rest.startswith("Integers."):
        return "integer"
    if rest.startswith(("Reals.", "Psychrometrics.", "Discrete.")):
        return "real"
    if rest.startswith("Routing.Boolean"):
        return "boolean"
    if rest.startswith("Routing.Integer"):
        return "integer"
    if rest.startswith("Routing.Real"):
        return "real"
    return None


def _canonical_kind_port(port: str | None) -> str:
    slot = _normalize_cdl_slot(port) if port else "y"
    return "y" if slot == "out" else slot


def _block_output_kind(cdl_class: str, port: str) -> str | None:
    """CDL kind of a block output connector (not the enclosing package)."""
    port = _canonical_kind_port(port)
    if cdl_class in _BOOLEAN_TO_NUMERIC:
        return "integer" if cdl_class.endswith("BooleanToInteger") else "real"
    if cdl_class in _REAL_TO_BOOLEAN:
        return "boolean"
    if cdl_class in _INTEGER_TO_REAL:
        return "real"
    if cdl_class in _REAL_TO_INTEGER:
        return "integer"
    if cdl_class in _TIMER_CLASSES:
        if port == "passed":
            return "boolean"
        if port == "y":
            return "real"
        return _cdl_package_kind(cdl_class)
    if cdl_class in _BOOLEAN_Y_CLASSES and port == "y":
        return "boolean"
    if cdl_class == _INTEGER_CHANGE and port in {"y", "up", "down"}:
        return "boolean"
    if cdl_class == _SUN_RISE_SET:
        if port == "sunUp":
            return "boolean"
        if port in {"nextSunRise", "nextSunSet", "y"}:
            return "real"
    return _cdl_package_kind(cdl_class)


def _block_input_kind(cdl_class: str, port: str) -> str | None:
    """CDL kind of a block input connector (not the enclosing package)."""
    port = _normalize_cdl_slot(port)
    if cdl_class in _BOOLEAN_TO_NUMERIC:
        return "boolean"
    if cdl_class in _REAL_TO_BOOLEAN or cdl_class in _REAL_TO_INTEGER:
        return "real"
    if cdl_class in _INTEGER_TO_REAL:
        return "integer"
    if cdl_class.endswith(".Switch") and port == "u2":
        return "boolean"
    if port in _BOOLEAN_CONNECTOR_NAMES:
        return "boolean"
    return _cdl_package_kind(cdl_class)


def _source_kind(
    endpoint: str, inputs: dict[str, str | None], blocks: dict[str, str]
) -> str | None:
    name, port = _split_endpoint(endpoint)
    if name in inputs:
        return inputs[name]
    cls = blocks.get(name)
    if cls is None:
        return None
    return _block_output_kind(cls, port or "y")


def _sink_kind(endpoint: str, blocks: dict[str, str]) -> str | None:
    """Expected CDL kind of a block input pin, or None for document I/O."""
    name, port = _split_endpoint(endpoint)
    if port is None:
        return None
    cls = blocks.get(name)
    if cls is None:
        return None
    return _block_input_kind(cls, port)


def _graph_diagnostic(block_id: str, cdl_class: str, message: str) -> ExportDiagnostic:
    mapping = lookup_cdl_mapping(cdl_class) if cdl_class else None
    target = (
        mapping.kitcontrol_type
        if mapping and mapping.kitcontrol_type
        else "unmapped"
    )
    return ExportDiagnostic(
        block_id,
        cdl_class or "unknown",
        target,
        Fidelity.UNDEMONSTRATED,
        message,
        True,
    )


def _validate_original_cdl_graph(
    document: dict[str, Any], policy: ExportPolicy
) -> None:
    """Reject ill-formed drivers on the original CDL graph, before routing fold.

    Folding collapses ``connections`` into a dict keyed by ``to``, so a second
    source on the same input would otherwise vanish. Duplicate drivers are
    always an error. Incomplete ``Reals.Add`` and Boolean→Real without an
    explicit conversion block are commissioning refusals.
    """
    blocks = {b["id"]: b["class"] for b in document.get("blocks", [])}
    inputs = {e["name"]: e.get("type") for e in document.get("inputs", [])}
    conns = document.get("connections", [])

    drivers: dict[str, list[str]] = {}
    for conn in conns:
        drivers.setdefault(_canonical_endpoint(conn["to"]), []).append(conn["from"])
    for sink, sources in drivers.items():
        distinct = list(dict.fromkeys(sources))
        if len(distinct) > 1:
            raise ValueError(
                f"Multiple drivers for {sink}: {distinct[0]} is already linked; "
                f"refusing {distinct[1]}."
            )

    if policy is not ExportPolicy.COMMISSIONING:
        return

    diagnostics: list[ExportDiagnostic] = []
    for block in document.get("blocks", []):
        if block["class"] != _REALS_ADD:
            continue
        driven = {
            port
            for conn in conns
            for name, port in (_split_endpoint(conn["to"]),)
            if name == block["id"] and port
        }
        for port in ("u1", "u2"):
            if port not in driven:
                diagnostics.append(
                    _graph_diagnostic(
                        block["id"],
                        block["class"],
                        f"input {port} is not connected; commissioning would add "
                        "0.0 on the missing Real addend instead of refusing the "
                        "incomplete Add",
                    )
                )

    for conn in conns:
        if _source_kind(conn["from"], inputs, blocks) != "boolean":
            continue
        if _sink_kind(conn["to"], blocks) != "real":
            continue
        name, port = _split_endpoint(conn["to"])
        diagnostics.append(
            _graph_diagnostic(
                name,
                blocks.get(name, ""),
                f"port {port or name}: Boolean source {conn['from']!r} cannot "
                "drive a Real input without an explicit Conversions.BooleanToReal",
            )
        )

    if diagnostics:
        raise CommissioningExportError(diagnostics, diagnostics)


def _vector_param(value: Any, block_id: str, name: str) -> list[Any]:
    """A vector parameter as a list: a JSON array or a Modelica ``{a, b}`` literal."""
    if isinstance(value, (list, tuple)):
        return list(value)
    if isinstance(value, str):
        text = value.strip()
        if text.startswith("{") and text.endswith("}"):
            return [item.strip() for item in text[1:-1].split(",") if item.strip()]
    raise ValueError(
        f"Block {block_id!r}: parameter {name} must be a list of values, got {value!r}"
    )


def _selected_inputs(block: dict[str, Any]) -> list[int] | None:
    """For each output ``y[i]`` of a folded routing block, the 1-based index of
    the input it copies. ``None`` for a scalar replicator (one input ``u``)."""
    cdl_class = block["class"]
    block_id = block["id"]
    params = block.get("parameters", {})
    if cdl_class in _REPLICATORS:
        return None
    nin = int(params["nin"]) if "nin" in params else None
    if cdl_class in _EXTRACT_SIGNALS:
        if "extract" in params:
            picks = [int(float(v)) for v in _vector_param(params["extract"], block_id, "extract")]
        elif "nout" in params:
            picks = list(range(1, int(params["nout"]) + 1))
        else:
            raise ValueError(f"Block {block_id!r}: ExtractSignal needs nout or extract")
        if "nout" in params and int(params["nout"]) != len(picks):
            raise ValueError(
                f"Block {block_id!r}: extract has {len(picks)} element(s) but nout is "
                f"{params['nout']}"
            )
    else:
        if "msk" in params:
            mask = [truthy_param(v) for v in _vector_param(params["msk"], block_id, "msk")]
        elif nin is not None:
            mask = [True] * nin
        else:
            raise ValueError(f"Block {block_id!r}: VectorFilter needs nin or msk")
        if nin is not None and nin != len(mask):
            raise ValueError(
                f"Block {block_id!r}: msk has {len(mask)} element(s) but nin is {nin}"
            )
        picks = [i for i, keep in enumerate(mask, 1) if keep]
        nin = len(mask)
    bad = [i for i in picks if i < 1 or (nin is not None and i > nin)]
    if bad:
        raise ValueError(
            f"Block {block_id!r}: input index {bad[0]} is outside 1..{nin if nin else 'nin'}"
        )
    return picks


def _fold_routing(document: dict[str, Any]) -> dict[str, Any]:
    """Replace routing blocks that only rewire signals with direct links.

    A scalar replicator has ``y[i] = u``, an ExtractSignal ``y[i] = u[extract[i]]``
    and a VectorFilter ``y = u[the elements whose msk is true]``. Each connection
    from such a block's ``y<i>`` is wired from whatever drives the input it
    copies, and the block itself is not emitted.
    """
    blocks = document.get("blocks", [])
    folded = {b["id"]: _selected_inputs(b) for b in blocks if b["class"] in _FOLDED}
    if not folded:
        return document

    replicator_nout = {
        b["id"]: int(b.get("parameters", {}).get("nout", 0) or 0)
        for b in blocks
        if b["class"] in _REPLICATORS
    }

    def head(endpoint: str) -> str | None:
        return endpoint.split(".", 1)[0] if "." in endpoint else None

    conns = document.get("connections", [])
    feed: dict[str, str] = {}
    for conn in conns:
        if head(conn["to"]) not in folded:
            continue
        key = _canonical_endpoint(conn["to"])
        src = conn["from"]
        if key in feed and feed[key] != src:
            raise ValueError(
                f"Multiple drivers for {key}: {feed[key]} is already linked; "
                f"refusing {src}."
            )
        feed[key] = src

    def input_port(endpoint: str) -> str:
        block_id, port = endpoint.split(".", 1)
        port = _normalize_cdl_slot(port)
        picks = folded[block_id]
        if picks is None:
            nout = replicator_nout.get(block_id)
            if nout and port.startswith("y") and port[1:].isdigit():
                index = int(port[1:])
                if not 1 <= index <= nout:
                    raise ValueError(
                        f"{endpoint}: {block_id!r} has {nout} output(s)"
                    )
            return f"{block_id}.u"
        if not (port.startswith("y") and port[1:].isdigit()):
            raise ValueError(
                f"{endpoint}: outputs of {block_id!r} are y1..y{len(picks)}"
            )
        index = int(port[1:])
        if not 1 <= index <= len(picks):
            raise ValueError(f"{endpoint}: {block_id!r} has {len(picks)} output(s)")
        return f"{block_id}.u{picks[index - 1]}"

    def resolve(src: str) -> str:
        seen: set[str] = set()
        while head(src) in folded:
            port = input_port(src)
            if port in seen or port not in feed:
                kind = "replicator" if folded[head(src)] is None else "routing block"
                name = "u" if folded[head(src)] is None else port.split(".", 1)[1]
                raise ValueError(
                    f"{kind} {head(src)!r}: input {name} is not connected"
                )
            seen.add(port)
            src = feed[port]
        return src

    return {
        **document,
        "blocks": [b for b in blocks if b["id"] not in folded],
        "connections": [
            {**c, "from": resolve(c["from"])} for c in conns if head(c["to"]) not in folded
        ],
    }


def _composite_port_map(
    cdl_class: str, block_id: str, out_id: str, parameters: dict[str, Any] | None = None
) -> _PortMap:
    parameters = parameters or {}
    if cdl_class in (
        "Buildings.Controls.OBC.CDL.Routing.RealExtractor",
        "Buildings.Controls.OBC.CDL.Routing.IntegerExtractor",
        "Buildings.Controls.OBC.CDL.Routing.BooleanExtractor",
    ):
        inputs: InputMap = {
            f"u{i}": (block_id, slot) for i, slot in enumerate(NUMERIC_SELECT_INPUTS, 1)
        }
        inputs["index"] = (f"{block_id}__index__max", "inA")
        return _PortMap(out_id, inputs=inputs)
    if cdl_class == "Buildings.Controls.OBC.CDL.Reals.Line":
        return _default_port_map(cdl_class, "kitControl:Reset", block_id)
    if cdl_class == "Buildings.Controls.OBC.CDL.Logical.TrueDelay":
        from .compose import true_delay_uses_coldstart

        if true_delay_uses_coldstart(parameters):
            return _PortMap(
                out_id,
                inputs={
                    "u": [
                        (f"{block_id}__td", "in"),
                        (f"{block_id}__setInit", "inB"),
                        (f"{block_id}__holdAnd", "inB"),
                    ]
                },
            )
        return _PortMap(out_id, inputs={"u": (block_id, "in")})
    if cdl_class == "Buildings.Controls.OBC.CDL.Logical.TrueFalseHold":
        return _PortMap(out_id, inputs={"u": (f"{block_id}__pass", "inA")})
    if cdl_class == "Buildings.Controls.OBC.CDL.Logical.Latch":
        return _PortMap(
            out_id,
            inputs={
                "u": [
                    (f"{block_id}__edge", "in"),
                    (f"{block_id}__armU", "inB"),
                    (f"{block_id}__stickyHold", "inB"),
                ],
                "clr": [
                    (f"{block_id}__notClr", "in"),
                    (f"{block_id}__clrRise", "in"),
                    (f"{block_id}__arm", "inB"),
                    (f"{block_id}__blkSet", "inB"),
                ],
            },
        )
    if cdl_class == "Buildings.Controls.OBC.CDL.Reals.Limiter":
        return _PortMap(out_id, inputs={"u": (f"{block_id}__max", "inA")})
    if cdl_class in (
        "Buildings.Controls.OBC.CDL.Reals.Gain",
        "Buildings.Controls.OBC.CDL.Reals.MultiplyByParameter",
    ):
        return _PortMap(out_id, inputs={"u": (block_id, "inA"), "u1": (block_id, "inA")})
    if cdl_class in (
        "Buildings.Controls.OBC.CDL.Reals.PID",
        "Buildings.Controls.OBC.CDL.Reals.PIDWithReset",
    ):
        return _PortMap(
            out_id,
            inputs={
                "u_s": (block_id, "setpoint"),
                "u_m": (block_id, "controlledVariable"),
                "u": (block_id, "controlledVariable"),
                "yMea": (block_id, "controlledVariable"),
                "ySet": (block_id, "setpoint"),
                # Not wired: see the PIDWithReset finding in export_policy.
                "trigger": [],
            },
        )
    if cdl_class == "Buildings.Controls.OBC.CDL.Reals.LimPID":
        pid = f"{block_id}__pid"
        return _PortMap(
            out_id,
            inputs={
                "u_s": (pid, "setpoint"),
                "u_m": (pid, "controlledVariable"),
                "u": (pid, "controlledVariable"),
                "yMea": (pid, "controlledVariable"),
                "ySet": (pid, "setpoint"),
            },
        )
    if cdl_class == "Buildings.Controls.OBC.CDL.Reals.Hysteresis":
        return _PortMap(
            out_id,
            inputs={
                "u": [
                    (f"{block_id}__gt", "inA"),
                    (f"{block_id}__lt", "inA"),
                ]
            },
        )
    if cdl_class == "Buildings.Controls.OBC.CDL.Reals.G36.TrimAndRespond":
        return _PortMap(
            out_id,
            inputs={
                "uNumReq": [
                    (f"{block_id}__is_resp", "inA"),
                    (f"{block_id}__excess", "inA"),
                ],
                "uTim": (f"{block_id}__state", "clock"),
            },
        )
    if cdl_class == "Buildings.Controls.OBC.CDL.Conversions.BooleanToReal":
        return _PortMap(out_id, inputs={"u": (block_id, "inSwitch")})
    if cdl_class == "Buildings.Controls.OBC.CDL.Conversions.RealToBoolean":
        return _PortMap(out_id, inputs={"u": (block_id, "inA")})
    if cdl_class == "Buildings.Controls.OBC.CDL.Conversions.IntegerToReal":
        return _PortMap(out_id, inputs={"u": (block_id, "inA"), "u1": (block_id, "inA")})
    if cdl_class in (
        "Buildings.Controls.OBC.CDL.Logical.Nand",
        "Buildings.Controls.OBC.CDL.Logical.Nor",
    ):
        gate = "and" if "Nand" in cdl_class else "or"
        return _PortMap(
            out_id,
            inputs={
                "u1": (f"{block_id}__{gate}", "inA"),
                "u2": (f"{block_id}__{gate}", "inB"),
            },
        )
    if cdl_class == "Buildings.Controls.OBC.CDL.Logical.Edge":
        return _PortMap(out_id, inputs={"u": (out_id, "in")})
    if cdl_class == "Buildings.Controls.OBC.CDL.Logical.FallingEdge":
        return _PortMap(out_id, inputs={"u": (f"{block_id}__n", "in")})
    if cdl_class == "Buildings.Controls.OBC.CDL.Logical.Change":
        return _PortMap(
            out_id, inputs={"u": [(f"{block_id}__r", "in"), (f"{block_id}__n", "in")]}
        )
    if cdl_class == "Buildings.Controls.OBC.CDL.Integers.Change":
        return _PortMap(
            out_id,
            inputs={"u": (out_id, "in")},
            output_names=("y", "out", "up", "down"),
            outputs={
                "y": (out_id, "out"),
                "out": (out_id, "out"),
                "up": (out_id, "up"),
                "down": (out_id, "down"),
            },
        )
    if cdl_class == "Buildings.Controls.OBC.CDL.Reals.MovingAverage":
        return _PortMap(out_id, inputs={"u": (out_id, "in")})
    if cdl_class == "Buildings.Controls.OBC.CDL.Logical.TimerAccumulating":
        return _PortMap(
            out_id,
            inputs={"u": (out_id, "in"), "reset": (out_id, "reset")},
            output_names=("y", "out", "passed"),
            outputs={
                "y": (out_id, "out"),
                "out": (out_id, "out"),
                "passed": (out_id, "passed"),
            },
        )
    if cdl_class == "Buildings.Controls.OBC.CDL.Integers.OnCounter":
        return _PortMap(
            out_id,
            inputs={"trigger": (out_id, "in"), "reset": (out_id, "reset")},
        )
    if cdl_class == "Buildings.Controls.OBC.CDL.Logical.Toggle":
        return _PortMap(
            out_id,
            inputs={"u": (out_id, "in"), "clr": (out_id, "clr")},
        )
    if cdl_class == "Buildings.Controls.OBC.CDL.Integers.Stage":
        return _PortMap(out_id, inputs={"u": (out_id, "in")})
    if cdl_class == "Buildings.Controls.OBC.CDL.Utilities.SunRiseSet":
        fields = ("nextSunRise", "nextSunSet", "sunUp")
        return _PortMap(
            out_id,
            output_names=("out", *fields),
            outputs={
                "nextSunRise": (out_id, "nextSunRise"),
                "nextSunSet": (out_id, "nextSunSet"),
                "sunUp": (out_id, "sunUp"),
                "out": (out_id, "nextSunRise"),
            },
        )
    if cdl_class == "Buildings.Controls.OBC.CDL.Reals.Sort":
        nin = int(parameters.get("nin", 1))
        inputs = {f"u{i}": (out_id, f"in{i}") for i in range(1, nin + 1)}
        if nin == 1:
            inputs["u"] = inputs["u1"]
        outputs = {f"y{i}": (out_id, f"y{i}") for i in range(1, nin + 1)}
        outputs.update({f"yIdx{i}": (out_id, f"yIdx{i}") for i in range(1, nin + 1)})
        outputs["y"] = outputs["y1"]
        outputs["yIdx"] = outputs["yIdx1"]
        return _PortMap(
            out_id,
            inputs=inputs,
            output_names=tuple(["y", "yIdx", "out", *outputs]),
            outputs=outputs,
        )
    if cdl_class == "Buildings.Controls.OBC.CDL.Logical.VariablePulse":
        return _PortMap(out_id, inputs={"u": (out_id, "in")})
    if cdl_class == "Buildings.Controls.OBC.CDL.Logical.Proof":
        return _PortMap(
            out_id,
            inputs={"u_s": (out_id, "u_s"), "u_m": (out_id, "u_m")},
            output_names=("out", "yLocFal", "yLocTru"),
            outputs={
                "yLocFal": (out_id, "yLocFal"),
                "yLocTru": (out_id, "yLocTru"),
                "out": (out_id, "yLocFal"),
            },
        )
    if cdl_class == "Buildings.Controls.OBC.CDL.Reals.MatrixGain":
        from .compose import _matrix_k

        k = _matrix_k(parameters, block_id)
        nout = len(k)
        nin = len(k[0])

        def row_out(r: int) -> str:
            row_id = f"{block_id}__r{r}"
            if nin == 1:
                return f"{row_id}__mul0"
            return f"{row_id}__add{nin - 1}"

        inputs: InputMap = {
            f"u{c + 1}": [(f"{block_id}__r{r}__mul{c}", "inA") for r in range(nout)]
            for c in range(nin)
        }
        if nin == 1:
            inputs["u"] = inputs["u1"]
        outputs = {f"y{i + 1}": (row_out(i), "out") for i in range(nout)}
        outputs["y"] = outputs["y1"]
        return _PortMap(
            row_out(0),
            inputs=inputs,
            output_names=tuple(["y", "out", *outputs]),
            outputs=outputs,
        )
    if cdl_class == "Buildings.Controls.OBC.CDL.Discrete.TriggeredSampler":
        return _PortMap(
            out_id, inputs={"u": (block_id, "in"), "trigger": (block_id, "clock")}
        )
    if cdl_class in (
        "Buildings.Controls.OBC.CDL.Discrete.Sampler",
        "Buildings.Controls.OBC.CDL.Discrete.ZeroOrderHold",
    ):
        # Clock is internal (SampleTrigger helper); only u is a document port.
        return _PortMap(out_id, inputs={"u": (block_id, "in")})
    if cdl_class in (
        "Buildings.Controls.OBC.CDL.Discrete.TriggeredMax",
        "Buildings.Controls.OBC.CDL.Discrete.TriggeredMovingMean",
    ):
        return _PortMap(
            out_id,
            inputs={"u": (out_id, "in"), "trigger": (out_id, "trigger")},
        )
    if cdl_class == "Buildings.Controls.OBC.CDL.Reals.IntegratorWithReset":
        return _PortMap(
            out_id,
            inputs={
                "u": (block_id, "inA"),
                "trigger": (block_id, "inB"),
                "y_reset_in": (block_id, "inC"),
            },
        )
    if cdl_class == "Buildings.Controls.OBC.CDL.Reals.LimitSlewRate":
        # Stock stand-in is kitControl:NumericDelay, whose input slot is "in".
        return _PortMap(out_id, inputs={"u": (out_id, "in")})
    if cdl_class == "Buildings.Controls.OBC.CDL.Reals.Ramp":
        return _PortMap(
            out_id,
            inputs={
                "u": [(f"{block_id}__lim", "in"), (block_id, "inFalse")],
                "active": (block_id, "inSwitch"),
            },
        )
    if cdl_class == "Buildings.Controls.OBC.CDL.Logical.MultiAnd":
        nin = int(parameters.get("nin", 1))
        if nin <= 0:
            return _PortMap(out_id)
        if nin == 1:
            # And(u, u) is identity; matches MultiAnd.mo y = u[1] for nin=1.
            both = [(f"{block_id}__pas", "inA"), (f"{block_id}__pas", "inB")]
            return _PortMap(
                f"{block_id}__pas",
                inputs={"u1": both, "u": both},
            )
        port_inputs: InputMap = {
            "u1": (f"{block_id}__and0", "inA"),
            "u2": (f"{block_id}__and0", "inB"),
        }
        for i in range(2, nin):
            port_inputs[f"u{i + 1}"] = (f"{block_id}__and{i - 1}", "inB")
        return _PortMap(f"{block_id}__and{nin - 2}", inputs=port_inputs)
    if cdl_class == "Buildings.Controls.OBC.CDL.Logical.MultiOr":
        nin = int(parameters.get("nin", 0))
        if nin <= 0:
            return _PortMap(out_id)
        if nin == 1:
            return _PortMap(
                f"{block_id}__pas",
                inputs={
                    "u1": (f"{block_id}__pas", "inA"),
                    "u": [(f"{block_id}__pas", "inA"), (f"{block_id}__pas", "inB")],
                },
            )
        port_inputs = {
            "u1": (f"{block_id}__or0", "inA"),
            "u2": (f"{block_id}__or0", "inB"),
        }
        for i in range(2, nin):
            port_inputs[f"u{i + 1}"] = (f"{block_id}__or{i - 1}", "inB")
        return _PortMap(f"{block_id}__or{nin - 2}", inputs=port_inputs)
    if cdl_class == "Buildings.Controls.OBC.CDL.Reals.Derivative":
        return _PortMap(
            out_id,
            inputs={"u": (out_id, "inA"), "k": (out_id, "inB"), "T": (out_id, "inC")},
        )
    if cdl_class in ("Buildings.Controls.OBC.CDL.Reals.Sources.CivilTime", "cdlSim:CivilTime"):
        return _PortMap(out_id)
    if cdl_class == "Buildings.Controls.OBC.CDL.Reals.Sources.CalendarTime":
        fields = ("year", "month", "day", "hour", "minute", "weekDay")
        return _PortMap(
            out_id,
            output_names=("out", *fields),
            outputs={name: (out_id, name) for name in fields}
            | {"out": (out_id, "year")},
        )
    if cdl_class in (
        "cdlSim:RampSource",
        "cdlSim:SinSource",
        "cdlSim:PulseSource",
        "cdlSim:NumericPulseSource",
    ):
        return _PortMap(out_id)
    if cdl_class in (
        "Buildings.Controls.OBC.CDL.Reals.GreaterThreshold",
        "Buildings.Controls.OBC.CDL.Reals.LessThreshold",
    ) and out_id == f"{block_id}__set":
        return _compare_hysteresis_port_map(block_id, out_id, ("u",))
    if cdl_class in (
        "Buildings.Controls.OBC.CDL.Reals.MultiMax",
        "Buildings.Controls.OBC.CDL.Reals.MultiMin",
    ):
        kind = "max" if cdl_class.endswith("MultiMax") else "min"
        nin = int(parameters.get("nin", 1))
        if nin <= 1:
            pas = f"{block_id}__pas"
            both = [(pas, "inA"), (pas, "inB")]
            return _PortMap(pas, inputs={"u1": both, "u": both})
        port_inputs: InputMap = {
            "u1": (f"{block_id}__{kind}0", "inA"),
            "u2": (f"{block_id}__{kind}0", "inB"),
        }
        for i in range(2, nin):
            port_inputs[f"u{i + 1}"] = (f"{block_id}__{kind}{i - 1}", "inB")
        return _PortMap(out_id, inputs=port_inputs)
    if cdl_class in (
        "Buildings.Controls.OBC.CDL.Reals.Round",
        "Buildings.Controls.OBC.CDL.Conversions.RealToInteger",
    ):
        scaled = cdl_class.endswith("Round") and round_scale(parameters) is not None
        if scaled:
            return _PortMap(out_id, inputs={"u": (f"{block_id}__scl", "inA")})
        return _PortMap(
            out_id,
            inputs={"u": [(f"{block_id}__abs", "inA"), (f"{block_id}__pos", "inA")]},
        )
    if cdl_class == "Buildings.Controls.OBC.CDL.Conversions.BooleanToInteger":
        return _PortMap(out_id, inputs={"u": (block_id, "inSwitch")})
    if cdl_class == "Buildings.Controls.OBC.CDL.Reals.Sources.TimeTable":
        return _PortMap(out_id, output_names=("y", "out", "y1"))
    if cdl_class in (
        "Buildings.Controls.OBC.CDL.Integers.Sources.TimeTable",
        "Buildings.Controls.OBC.CDL.Logical.Sources.TimeTable",
    ):
        from .compose import _parse_table

        table = _parse_table(parameters.get("table", [[0.0, 0.0]]))
        nout = max(1, len(table[0]) - 1) if table else 1
        outputs = {f"y{i}": (out_id, f"y{i}") for i in range(1, nout + 1)}
        outputs["y"] = outputs["y1"]
        outputs["out"] = outputs["y1"]
        return _PortMap(
            out_id,
            output_names=tuple(["y", "out", *outputs]),
            outputs=outputs,
        )
    if cdl_class in (
        "Buildings.Controls.OBC.CDL.Reals.MultiSum",
        "Buildings.Controls.OBC.CDL.Integers.MultiSum",
    ):
        nin = int(parameters.get("nin", 1))
        inputs = {f"u{i + 1}": (f"{block_id}__mul{i}", "inA") for i in range(nin)}
        return _PortMap(out_id, inputs=inputs)
    if cdl_class == "Buildings.Controls.OBC.CDL.Psychrometrics.WetBulb_TDryBulPhi":
        return _PortMap(
            out_id,
            output_slot="outWetBulbTemp",
            inputs={"TDryBul": (out_id, "inTemp"), "phi": (out_id, "inHumidity")},
            output_names=("y", "out", "TWetBul", "outWetBulbTemp"),
        )
    if cdl_class == "Buildings.Controls.OBC.CDL.Psychrometrics.DewPoint_TDryBulPhi":
        return _PortMap(
            out_id,
            output_slot="outDewPoint",
            inputs={"TDryBul": (out_id, "inTemp"), "phi": (out_id, "inHumidity")},
            output_names=("y", "out", "TDewPoi", "outDewPoint"),
        )
    if cdl_class == "Buildings.Controls.OBC.CDL.Psychrometrics.SpecificEnthalpy_TDryBulPhi":
        return _PortMap(
            out_id,
            output_slot="outEnthalpy",
            inputs={"TDryBul": (out_id, "inTemp"), "phi": (out_id, "inHumidity")},
            output_names=("y", "out", "h", "outEnthalpy"),
        )
    if cdl_class == "Buildings.Controls.OBC.ASHRAE.G36.Generic.TimeSuppression":
        return _PortMap(
            out_id,
            inputs={"TSet": (out_id, "inA"), "TZon": (out_id, "inB")},
            output_names=("y", "out", "yAftSup"),
        )
    return _PortMap(out_id, inputs={"u": (block_id, "inA")})


def _compare_hysteresis_port_map(
    block_id: str, out_id: str, ports: tuple[str, ...]
) -> _PortMap:
    """Ports of an ``install_compare_hysteresis`` loop (``u1``/``u2`` or ``u``)."""
    inputs: InputMap = {ports[0]: [(block_id, "inA"), (f"{block_id}__band", "inA")]}
    if len(ports) > 1:
        inputs[ports[1]] = [(block_id, "inB"), (f"{block_id}__shift", "inA")]
    return _PortMap(out_id, inputs=inputs)


def _default_port_map(cdl_class: str, kit_type: str, block_id: str) -> _PortMap:
    if kit_type in ("kitControl:NumericSwitch", "kitControl:BooleanSwitch"):
        return _PortMap(
            block_id,
            inputs={
                "u1": (block_id, "inTrue"),
                "u2": (block_id, "inSwitch"),
                "u3": (block_id, "inFalse"),
            },
        )
    if kit_type == "kitControl:Reset":
        # CDL Line points (x1, f1) and (x2, f2) are inputs in Buildings v14.
        return _PortMap(
            block_id,
            inputs={
                "u": (block_id, "inA"),
                "x1": (block_id, "inputLowLimit"),
                "f1": (block_id, "outputLowLimit"),
                "x2": (block_id, "inputHighLimit"),
                "f2": (block_id, "outputHighLimit"),
            },
        )
    if kit_type == "kitControl:LoopPoint":
        return _PortMap(
            block_id,
            inputs={
                "u_s": (block_id, "setpoint"),
                "u_m": (block_id, "controlledVariable"),
                "u": (block_id, "controlledVariable"),
                "yMea": (block_id, "controlledVariable"),
                "ySet": (block_id, "setpoint"),
                "sp": (block_id, "setpoint"),
                "enable": (block_id, "loopEnable"),
            },
        )
    if kit_type == "kitControl:BooleanLatch":
        return _PortMap(
            block_id,
            inputs={"u": (block_id, "in"), "clock": (block_id, "clock")},
        )
    if kit_type in ("kitControl:NumericDelay", "kitControl:OneShot", "kitControl:BooleanDelay"):
        return _PortMap(block_id, inputs={"u": (block_id, "in")})
    if kit_type in ("kitControl:And", "kitControl:Or", "kitControl:Xor"):
        return _PortMap(
            block_id,
            inputs={
                "u1": (block_id, "inA"),
                "u2": (block_id, "inB"),
                "u3": (block_id, "inC"),
                "u4": (block_id, "inD"),
            },
        )
    if kit_type == "kitControl:Not":
        return _PortMap(block_id, inputs={"u": (block_id, "in")})
    return _PortMap(
        block_id,
        inputs={
            "u": (block_id, "inA"),
            "u1": (block_id, "inA"),
            "u2": (block_id, "inB"),
            "u3": (block_id, "inC"),
        },
    )


def _add_interface_point(builder: BogFolderBuilder, entry: dict, *, writable: bool) -> None:
    io_type = entry.get("type", "real")
    io_name = entry["name"]
    if io_type == "real":
        if writable:
            builder.add_numeric_writable(io_name, default_value=float(entry.get("default", 0.0)))
        else:
            builder.add_numeric_writable(io_name)
    elif io_type == "boolean":
        if writable:
            default = entry.get("default", False)
            if isinstance(default, str):
                try:
                    default = truthy_param(default)
                except ValueError as exc:
                    raise ValueError(f"Input {io_name!r} default: {exc}") from None
            default = bool(default)
            builder.add_boolean_writable(io_name, default_value=default)
        else:
            builder.add_boolean_writable(io_name)
    elif io_type == "integer":
        if writable:
            builder.add_numeric_writable(io_name, default_value=float(entry.get("default", 0.0)))
        else:
            builder.add_numeric_writable(io_name)
    else:
        raise ValueError(f"Unsupported interface type {io_type!r}")


def _parse_target_endpoints(
    endpoint: str,
    const_ids: set[str],
    port_maps: dict[str, _PortMap],
) -> list[SlotRef]:
    if "." not in endpoint:
        return [(endpoint, "in16")]
    comp, slot = endpoint.split(".", 1)
    slot = _normalize_cdl_slot(slot)
    pm = port_maps.get(comp)
    if pm and pm.inputs and slot in pm.inputs:
        target = pm.inputs[slot]
        if isinstance(target, list):
            return target
        return [target]
    if comp in const_ids:
        return [(comp, "out")]
    return [(comp, _cdl_slot_to_kit(slot, comp in const_ids, as_target=True))]


def _parse_endpoint(
    endpoint: str,
    const_ids: set[str],
    port_maps: dict[str, _PortMap],
    *,
    is_source: bool,
) -> tuple[str, str]:
    if "." in endpoint:
        comp, slot = endpoint.split(".", 1)
        slot = _normalize_cdl_slot(slot)
        if is_source:
            pm = port_maps.get(comp)
            if pm and pm.unsupported_outputs and slot in pm.unsupported_outputs:
                raise ValueError(f"{endpoint}: {pm.unsupported_outputs[slot]}")
            if pm and pm.outputs is not None:
                if slot in pm.outputs:
                    return pm.outputs[slot]
                if slot.startswith("y") and slot[1:].isdigit():
                    nout = max(
                        (
                            int(name[1:])
                            for name in pm.outputs
                            if name.startswith("y") and name[1:].isdigit()
                        ),
                        default=0,
                    )
                    raise ValueError(
                        f"{endpoint}: {comp} has outputs y1..y{nout}, not {slot}"
                    )
            if pm and slot in pm.output_names:
                return pm.output_component, pm.output_slot
            if comp in const_ids:
                return comp, "out"
            return comp, _cdl_slot_to_kit(slot, comp in const_ids)
        targets = _parse_target_endpoints(endpoint, const_ids, port_maps)
        return targets[0]
    if is_source:
        pm = port_maps.get(endpoint)
        if pm:
            return pm.output_component, pm.output_slot
        return endpoint, "out"
    return endpoint, "in16"


def _normalize_cdl_slot(slot: str) -> str:
    """Map Modelica-style ``y[2]`` / ``u[1]`` to flattened ``y2`` / ``u1``."""
    if "[" in slot and slot.endswith("]"):
        head, _, rest = slot.partition("[")
        index = rest[:-1]
        if head and index.isdigit():
            return f"{head}{int(index)}"
    return slot


def _cdl_slot_to_kit(slot: str, is_const: bool, *, as_target: bool = False) -> str:
    if is_const:
        return "out"
    slot = _normalize_cdl_slot(slot)
    mapping = {
        "u": "inA",
        "u1": "inA",
        "u2": "inB",
        "u3": "inC",
        "u4": "inD",
        "y": "out",
        "in": "in",
        "yMea": "controlledVariable",
        "ySet": "setpoint",
        "u_s": "setpoint",
        "u_m": "controlledVariable",
        "sp": "setpoint",
        "enable": "loopEnable",
        "uNumReq": "inA",
        "uTim": "clock",
        "trigger": "inB",
        "y_reset_in": "inC",
    }
    if as_target and slot == "y":
        return "in16"
    return mapping.get(slot, slot)