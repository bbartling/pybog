"""Deterministic normalized CDL graph export for cross-tool parity (PyBog, obc)."""

from __future__ import annotations

import json
from typing import Any


def _sorted_parameters(params: dict[str, Any]) -> dict[str, Any]:
    return {k: params[k] for k in sorted(params)}


_TIMER = "Buildings.Controls.OBC.CDL.Logical.Timer"


def _timer_ids(document: dict[str, Any]) -> frozenset[str]:
    return frozenset(
        str(block["id"])
        for block in document.get("blocks") or []
        if block.get("class") == _TIMER
    )


def _canonical_endpoint(
    endpoint: str,
    block_ids: set[str],
    *,
    as_source: bool,
    timer_ids: frozenset[str],
) -> str:
    if "." in endpoint:
        block, port = endpoint.split(".", 1)
        if block in block_ids and port == "y" and not as_source:
            return block
        return endpoint
    if endpoint in block_ids and as_source:
        if endpoint in timer_ids:
            return endpoint
        return f"{endpoint}.y"
    return endpoint


def normalize_cdl_graph(document: dict[str, Any]) -> dict[str, Any]:
    """Return a sorted, JSON-serializable CDL graph for parity diffs.

    Schema fields (see ``docs/CXF.md``):

    - ``name``: sequence name
    - ``blocks``: ``path``, ``class``, ``parameters`` (resolved literals only)
    - ``connections``: ``from`` and ``to`` instance.port strings
  """
    blocks = []
    for block in document.get("blocks") or []:
        blocks.append(
            {
                "path": str(block["id"]),
                "class": str(block["class"]),
                "parameters": _sorted_parameters(dict(block.get("parameters") or {})),
            }
        )
    blocks.sort(key=lambda b: (b["path"], b["class"]))

    block_ids = {b["path"] for b in blocks}
    timer_ids = _timer_ids(document)
    output_names = {str(o["name"]) for o in (document.get("outputs") or [])}
    connections = []
    for c in document.get("connections") or []:
        src = _canonical_endpoint(str(c["from"]), block_ids, as_source=True, timer_ids=timer_ids)
        dst = str(c["to"])
        if "." not in dst and dst in output_names:
            tgt = dst
        else:
            tgt = _canonical_endpoint(dst, block_ids, as_source=False, timer_ids=timer_ids)
            if tgt.endswith(".y") and tgt[:-2] in output_names:
                tgt = tgt[:-2]
        connections.append({"from": src, "to": tgt})
    connections.sort(key=lambda c: (c["from"], c["to"]))

    result: dict[str, Any] = {
        "name": str(document.get("name", "")),
        "blocks": blocks,
        "connections": connections,
    }
    doc_inputs = document.get("inputs") or []
    if doc_inputs:
        inputs_norm = []
        for entry in doc_inputs:
            item: dict[str, Any] = {
                "name": str(entry["name"]),
                "type": str(entry.get("type", "real")),
            }
            if "default" in entry:
                item["default"] = entry["default"]
            inputs_norm.append(item)
        inputs_norm.sort(key=lambda x: x["name"])
        result["inputs"] = inputs_norm
    return result


def dump_normalized_cdl_graph(document: dict[str, Any], *, indent: int = 2) -> str:
    """Serialize :func:`normalize_cdl_graph` as JSON."""
    return json.dumps(normalize_cdl_graph(document), indent=indent) + "\n"


def graphs_equal(a: dict[str, Any], b: dict[str, Any]) -> bool:
    return normalize_cdl_graph(a) == normalize_cdl_graph(b)