"""List the elementary blocks and connections of a CXF file, for the obc parity check.

Schema: ``docs/CXF.md``. This is a view over
:func:`bog_builder.cdl.cxf_importer.read_cxf`, which is the one reader of CXF:
the block the file describes, the blocks inside it and their classes come from
there. This module only writes them the way the obc normalizer does (values as
written, endpoints by their last two name parts).
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .cxf_importer import CxfBlock, CxfSequence, _prop, read_cxf

_ELEMENTARY_PREFIX = "Buildings.Controls.OBC.CDL."


def _parse_identifier(node_id: str) -> str:
    return node_id.split(".")[-1]


def _endpoint_from_id(node_id: str) -> str:
    local = node_id.split("#", 1)[-1]
    parts = local.split(".")
    if len(parts) < 2:
        return parts[-1]
    return f"{parts[-2]}.{parts[-1]}"


def _literal_value(raw: Any) -> Any:
    if raw is None:
        return None
    if isinstance(raw, dict) and "@value" in raw:
        return _literal_value(raw["@value"])
    if isinstance(raw, bool | int | float):
        return raw
    if isinstance(raw, list):
        return [_literal_value(v) for v in raw]
    text = str(raw).strip()
    if text == "true":
        return True
    if text == "false":
        return False
    if re.fullmatch(r"-?\d+(\.\d+)?([eE][+-]?\d+)?", text):
        try:
            return int(text) if "." not in text and "e" not in text.lower() else float(text)
        except ValueError:
            pass
    return text


def _is_port(name: str, interface: tuple[frozenset[str], frozenset[str]] | None) -> bool:
    if interface is not None:
        return name in interface[0] or name in interface[1]
    # Without the class definition, go by the names CDL gives its connectors.
    return name == "y" or name.startswith("u")


def _parameters(sequence: CxfSequence, block: CxfBlock) -> dict[str, Any]:
    """Parameter assignments of ``block``, with each value as written in the file."""
    interface = sequence.interface(block)
    params: dict[str, Any] = {}
    for member_id, member in sequence.members(block):
        name = _parse_identifier(member_id)
        if member is None or _is_port(name, interface):
            continue
        value = _prop(member, "value")
        if value is not None:
            params[name] = _literal_value(value)
        elif _prop(member, "isFinal"):
            # Match obc execution-graph export for unset final parameters.
            params[name] = ""
    return params


def cxf_jsonld_to_graph(
    path: str | Path,
    *,
    cxf_root: str | Path | None = None,
) -> dict[str, Any]:
    """Return normalized graph JSON for a CXF ``.jsonld`` file.

    ``cxf_root`` is the directory modelica-json wrote the file to; by default
    it is found from the path of the file.
    """
    file_path = Path(path).resolve()
    sequence = read_cxf(file_path, cxf_dir=cxf_root)
    blocks = [
        {
            "path": _parse_identifier(block.node_id),
            "class": block.cdl_class,
            "parameters": _parameters(sequence, block),
        }
        for block in sequence.blocks
        if block.cdl_class.startswith(_ELEMENTARY_PREFIX)
    ]
    blocks.sort(key=lambda b: b["path"])
    connections = [
        {"from": _endpoint_from_id(source), "to": _endpoint_from_id(target)}
        for source, target in sequence.connections()
    ]
    connections.sort(key=lambda c: (c["from"], c["to"]))
    return {
        "schema_version": 1,
        "source": str(file_path),
        "blocks": blocks,
        "connections": connections,
    }
