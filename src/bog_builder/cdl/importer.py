"""Minimal CDL-JSON importer that builds a :class:`BogFolderBuilder` graph."""

from __future__ import annotations

from typing import Any

from bog_builder import BogFolderBuilder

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
}


def import_cdl_json(document: dict[str, Any]) -> BogFolderBuilder:
    """Import a simplified CDL-JSON sequence document.

    Schema (minimal)::

        {
          "name": "SequenceRoot",
          "inputs": [{"name": "u", "type": "real"}, ...],
          "outputs": [{"name": "y", "type": "boolean"}, ...],
          "blocks": [
            {"id": "gt1", "class": "Buildings....CDL.Reals.Greater"},
            {"id": "k", "class": "...Constant", "parameters": {"k": 0.0}}
          ],
          "connections": [
            {"from": "u", "to": "gt1.u1"},
            {"from": "k", "to": "gt1.u2"}
          ]
        }

    Only blocks with **exact** CDL mappings are supported.
    """
    name = document.get("name", "CDL_Sequence")
    builder = BogFolderBuilder(name, debug=False)

    for entry in document.get("inputs", []):
        _add_interface_point(builder, entry, writable=True)
    for entry in document.get("outputs", []):
        _add_interface_point(builder, entry, writable=False)

    const_ids: set[str] = set()
    for block in document.get("blocks", []):
        block_id = block["id"]
        mapping = lookup_cdl_mapping(block["class"])
        if mapping is None or not mapping.supported:
            raise ValueError(f"No mapping for CDL class {block['class']!r}")
        if mapping.kind != MappingKind.EXACT:
            raise ValueError(
                f"CDL class {block['class']!r} is {mapping.kind.value}; "
                "importer accepts exact mappings only."
            )
        kit_type = mapping.kitcontrol_type
        assert kit_type is not None
        if kit_type == "kitControl:NumericConst":
            value = float(block.get("parameters", {}).get("k", 0.0))
            builder.add_numeric_const(block_id, value=value)
            const_ids.add(block_id)
        elif kit_type == "kitControl:BooleanConst":
            value = bool(block.get("parameters", {}).get("value", False))
            builder.add_boolean_const(block_id, value=value)
            const_ids.add(block_id)
        else:
            hook = _BUILDER_HOOKS.get(kit_type)
            if hook is None:
                raise ValueError(f"No builder hook for {kit_type}")
            getattr(builder, hook)(block_id)

    for conn in document.get("connections", []):
        src, src_slot = _parse_endpoint(conn["from"], const_ids, is_source=True)
        tgt, tgt_slot = _parse_endpoint(conn["to"], const_ids, is_source=False)
        builder.add_link(src, src_slot, tgt, tgt_slot)

    return builder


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
    endpoint: str, const_ids: set[str], *, is_source: bool
) -> tuple[str, str]:
    if "." in endpoint:
        comp, slot = endpoint.split(".", 1)
        return comp, _cdl_slot_to_kit(slot, comp in const_ids)
    if is_source:
        return endpoint, "out"
    return endpoint, "in16"


def _cdl_slot_to_kit(slot: str, is_const: bool) -> str:
    if is_const:
        return "out"
    mapping = {
        "u": "inA",
        "u1": "inA",
        "u2": "inB",
        "u3": "inC",
        "y": "out",
        "in": "in",
    }
    return mapping.get(slot, slot)