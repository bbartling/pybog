"""CDL-JSON importer that builds a :class:`BogFolderBuilder` graph."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from bog_builder import BogFolderBuilder

from .compose import install_gain, install_limiter, install_line_reset, install_pid_loop
from .mapping import MappingKind, lookup_cdl_mapping

_BUILDER_HOOKS = {
    "kitControl:Add": "add_add",
    "kitControl:Subtract": "add_subtract",
    "kitControl:Multiply": "add_multiply",
    "kitControl:Divide": "add_divide",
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
    "kitControl:NumericConst": "add_numeric_const",
    "kitControl:BooleanConst": "add_boolean_const",
    "kitControl:AbsValue": "add_abs_value",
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
    "Buildings.Controls.OBC.CDL.Reals.Limiter": install_limiter,
    "Buildings.Controls.OBC.CDL.Reals.Line": install_line_reset,
    "Buildings.Controls.OBC.CDL.Reals.PID": install_pid_loop,
    "Buildings.Controls.OBC.CDL.Reals.PIDWithReset": install_pid_loop,
}


@dataclass
class _PortMap:
    """Maps CDL block ports to kitControl component slots."""

    output_component: str
    output_slot: str = "out"
    inputs: dict[str, tuple[str, str]] | None = None


def import_cdl_json(
    document: dict[str, Any],
    *,
    allow_approximate: bool = True,
) -> BogFolderBuilder:
    """Import a CDL-JSON sequence document into a wire-sheet builder.

    Only blocks with a known CDL→kitControl mapping are supported. Blocks marked
    *unsupported* in :mod:`mapping` raise :class:`ValueError`. Approximate mappings
    are accepted when *allow_approximate* is true (default).
    """
    name = document.get("name", "CDL_Sequence")
    builder = BogFolderBuilder(name, debug=False)

    for entry in document.get("inputs", []):
        _add_interface_point(builder, entry, writable=True)
    for entry in document.get("outputs", []):
        _add_interface_point(builder, entry, writable=False)

    const_ids: set[str] = set()
    port_maps: dict[str, _PortMap] = {}

    for block in document.get("blocks", []):
        block_id = block["id"]
        cdl_class = block["class"]
        mapping = lookup_cdl_mapping(cdl_class)
        if mapping is None or not mapping.supported:
            raise ValueError(f"No mapping for CDL class {cdl_class!r}")
        if mapping.kind == MappingKind.UNSUPPORTED:
            raise ValueError(f"CDL class {cdl_class!r} is unsupported in kitControl.")
        if mapping.kind != MappingKind.EXACT and not allow_approximate:
            raise ValueError(
                f"CDL class {cdl_class!r} is {mapping.kind.value}; "
                "set allow_approximate=True to import."
            )

        params = block.get("parameters", {})
        if cdl_class in _COMPOSITE_BY_CLASS:
            out_id = _COMPOSITE_BY_CLASS[cdl_class](builder, block_id, params)
            if cdl_class == "Buildings.Controls.OBC.CDL.Reals.Limiter":
                port_maps[block_id] = _PortMap(
                    output_component=out_id,
                    inputs={"u": (f"{block_id}__max", "inA")},
                )
            elif cdl_class == "Buildings.Controls.OBC.CDL.Reals.Gain":
                port_maps[block_id] = _PortMap(
                    output_component=out_id,
                    inputs={"u": (block_id, "inA"), "u1": (block_id, "inA")},
                )
            else:
                port_maps[block_id] = _PortMap(
                    output_component=out_id,
                    inputs={"u": (block_id, "inA"), "yMea": (block_id, "controlledVariable")},
                )
            continue

        kit_type = mapping.kitcontrol_type
        assert kit_type is not None

        if kit_type == "kitControl:NumericConst":
            value = float(params.get("k", params.get("value", 0.0)))
            builder.add_numeric_const(block_id, value=value)
            const_ids.add(block_id)
        elif kit_type == "kitControl:BooleanConst":
            value = bool(params.get("value", False))
            builder.add_boolean_const(block_id, value=value)
            const_ids.add(block_id)
        elif kit_type == "kitControl:BooleanDelay":
            delay = params.get("duration", params.get("delay", "60000"))
            builder.add_boolean_delay(block_id, on_delay=delay)
        elif kit_type == "kitControl:Reset":
            install_line_reset(builder, block_id, params)
        elif kit_type == "kitControl:LoopPoint":
            install_pid_loop(builder, block_id, params)
        else:
            hook = _BUILDER_HOOKS.get(kit_type)
            if hook is None:
                raise ValueError(f"No builder hook for {kit_type}")
            getattr(builder, hook)(block_id)

        port_maps[block_id] = _default_port_map(cdl_class, kit_type, block_id)

    for conn in document.get("connections", []):
        src, src_slot = _parse_endpoint(
            conn["from"], const_ids, port_maps, is_source=True
        )
        tgt, tgt_slot = _parse_endpoint(
            conn["to"], const_ids, port_maps, is_source=False
        )
        builder.add_link(src, src_slot, tgt, tgt_slot)

    return builder


def _default_port_map(cdl_class: str, kit_type: str, block_id: str) -> _PortMap:
    if kit_type == "kitControl:NumericSwitch":
        return _PortMap(
            output_component=block_id,
            inputs={
                "u1": (block_id, "inTrue"),
                "u2": (block_id, "inSwitch"),
                "u3": (block_id, "inFalse"),
            },
        )
    if kit_type == "kitControl:BooleanSwitch":
        return _PortMap(
            output_component=block_id,
            inputs={
                "u1": (block_id, "inTrue"),
                "u2": (block_id, "inSwitch"),
                "u3": (block_id, "inFalse"),
            },
        )
    if kit_type == "kitControl:LoopPoint":
        return _PortMap(
            output_component=block_id,
            inputs={
                "u": (block_id, "controlledVariable"),
                "yMea": (block_id, "controlledVariable"),
                "ySet": (block_id, "setpoint"),
                "sp": (block_id, "setpoint"),
                "enable": (block_id, "loopEnable"),
            },
        )
    if kit_type == "kitControl:BooleanLatch":
        return _PortMap(
            output_component=block_id,
            inputs={"u": (block_id, "in"), "clock": (block_id, "clock")},
        )
    if kit_type == "kitControl:NumericDelay":
        return _PortMap(
            output_component=block_id,
            inputs={"u": (block_id, "in")},
        )
    return _PortMap(output_component=block_id, inputs={"u": (block_id, "inA")})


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
            builder.add_boolean_writable(io_name, default_value=bool(entry.get("default", False)))
        else:
            builder.add_boolean_writable(io_name)
    else:
        raise ValueError(f"Unsupported interface type {io_type!r}")


def _parse_endpoint(
    endpoint: str,
    const_ids: set[str],
    port_maps: dict[str, _PortMap],
    *,
    is_source: bool,
) -> tuple[str, str]:
    if "." in endpoint:
        comp, slot = endpoint.split(".", 1)
        if is_source:
            pm = port_maps.get(comp)
            if pm and slot in ("y", "out"):
                return pm.output_component, pm.output_slot
            if comp in const_ids:
                return comp, "out"
            return comp, _cdl_slot_to_kit(slot, comp in const_ids)
        pm = port_maps.get(comp)
        if pm and pm.inputs and slot in pm.inputs:
            target_comp, target_slot = pm.inputs[slot]
            return target_comp, target_slot
        if comp in const_ids:
            return comp, "out"
        return comp, _cdl_slot_to_kit(slot, comp in const_ids, as_target=True)
    if is_source:
        pm = port_maps.get(endpoint)
        if pm:
            return pm.output_component, pm.output_slot
        return endpoint, "out"
    return endpoint, "in16"


def _cdl_slot_to_kit(slot: str, is_const: bool, *, as_target: bool = False) -> str:
    if is_const:
        return "out"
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
        "sp": "setpoint",
        "enable": "loopEnable",
    }
    if as_target and slot == "y":
        return "in16"
    return mapping.get(slot, slot)