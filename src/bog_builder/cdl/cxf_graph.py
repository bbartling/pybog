"""Normalize CXF JSON-LD (modelica-json / obc) to a deterministic CDL graph dict.

Schema: ``docs/CXF.md``. This module is the pybog-side graph exporter; the CXF
importer should call :func:`cxf_jsonld_to_graph` and apply the same rules.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

_ELEMENTARY_PREFIX = "Buildings.Controls.OBC.CDL."


def _parse_identifier(node_id: str) -> str:
    return node_id.split(".")[-1]


def _normalize_class_uri(raw: str | None) -> str:
    if not raw:
        return ""
    return (
        raw.replace("https://data.ashrae.org/S231P#", "")
        .replace("http://example.org#", "")
        .split("#")[-1]
        .removeprefix("S231P:")
    )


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


def _link_ids(links: Any) -> list[str]:
    if links is None:
        return []
    if isinstance(links, list):
        return [_parse_identifier(item["@id"]) for item in links]
    return [_parse_identifier(links["@id"])]


def _make_file_path(block_id: str) -> str:
    tail = block_id.split("#")[-1]
    return str(Path(*tail.split(".")))


def _resolve_import(current_file: Path, import_path: str) -> Path | None:
    directory = current_file.parent
    while True:
        candidate = directory / import_path
        if candidate.is_file():
            return candidate
        parent = directory.parent
        if parent == directory:
            break
        directory = parent
    return None


def _read_graph_file(path: Path) -> list[dict[str, Any]] | None:
    data = json.loads(path.read_text(encoding="utf-8"))
    graph = data.get("@graph")
    if not graph:
        return None
    return graph


def _index_nodes(nodes: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {node["@id"]: node for node in nodes if "@id" in node}


def _type_definition_path(type_uri: str, current_file: Path) -> Path | None:
    cls = _normalize_class_uri(type_uri)
    if not cls:
        return None
    rel = _make_file_path(cls) + ".jsonld"
    return _resolve_import(current_file, rel)


def _instance_roles(
    block_node: dict[str, Any], type_node: dict[str, Any] | None
) -> tuple[set[str], set[str], set[str]]:
    if type_node:
        inputs = set(_link_ids(type_node.get("S231P:hasInput")))
        outputs = set(_link_ids(type_node.get("S231P:hasOutput")))
        parameters = set(_link_ids(type_node.get("S231P:hasParameter")))
        return inputs, outputs, parameters
    inputs: set[str] = set()
    outputs: set[str] = set()
    parameters: set[str] = set()
    for link in block_node.get("S231P:hasInstance") or []:
        ident = _parse_identifier(link["@id"])
        if ident in {"u", "u1", "u2", "u3", "y"} or ident.startswith("u"):
            if ident == "y":
                outputs.add(ident)
            else:
                inputs.add(ident)
        else:
            parameters.add(ident)
    return inputs, outputs, parameters


def _collect_parameters(
    block_node: dict[str, Any],
    nodes: dict[str, dict[str, Any]],
    current_file: Path,
) -> dict[str, Any]:
    type_uri = block_node.get("@type")
    type_path = _type_definition_path(str(type_uri), current_file) if type_uri else None
    type_node: dict[str, Any] | None = None
    if type_path and type_path.is_file():
        type_graph = _read_graph_file(type_path)
        if type_graph:
            type_index = _index_nodes(type_graph)
            type_id = next(
                (
                    n["@id"]
                    for n in type_graph
                    if n.get("@type", "").endswith("ElementaryBlock")
                    or n.get("@type") == "S231P:ElementaryBlock"
                ),
                None,
            )
            if type_id:
                type_node = type_index.get(type_id)

    inputs, outputs, param_names = _instance_roles(block_node, type_node)
    params: dict[str, Any] = {}
    for link in block_node.get("S231P:hasInstance") or []:
        iid = link["@id"]
        name = _parse_identifier(iid)
        if name in inputs or name in outputs:
            continue
        child = nodes.get(iid)
        if not child:
            continue
        if "S231P:value" in child:
            params[name] = _literal_value(child["S231P:value"])
        elif child.get("S231P:isFinal"):
            # Match obc execution-graph export for unset final parameters.
            params[name] = ""
    return params


def _child_block_ids(main: dict[str, Any]) -> list[str]:
    ids: list[str] = []
    for link in main.get("S231P:containsBlock") or []:
        ids.append(link["@id"])
    return ids


def _connections_from_graph(nodes: dict[str, dict[str, Any]]) -> list[dict[str, str]]:
    conns: list[dict[str, str]] = []
    for node in nodes.values():
        nid = node.get("@id")
        if not nid:
            continue
        targets = node.get("S231P:isConnectedTo")
        if not targets:
            continue
        if isinstance(targets, list):
            target_ids = [t["@id"] for t in targets]
        else:
            target_ids = [targets["@id"]]
        src = _endpoint_from_id(nid)
        for tid in target_ids:
            conns.append({"from": src, "to": _endpoint_from_id(tid)})
    conns.sort(key=lambda c: (c["from"], c["to"]))
    return conns


def cxf_jsonld_to_graph(
    path: str | Path,
    *,
    cxf_root: str | Path | None = None,
) -> dict[str, Any]:
    """Return normalized graph JSON for a CXF ``.jsonld`` file."""
    file_path = Path(path).resolve()
    nodes_list = _read_graph_file(file_path)
    if nodes_list is None:
        raise ValueError(f"invalid jsonld (no @graph): {file_path}")

    nodes = _index_nodes(nodes_list)
    main = next(
        (
            n
            for n in nodes_list
            if n.get("@type") in {"S231P:Block", "S231P:ElementaryBlock"}
        ),
        None,
    )
    if main is None:
        raise ValueError(f"no main block in {file_path}")

    blocks_out: list[dict[str, Any]] = []
    for child_id in _child_block_ids(main):
        block = nodes.get(child_id)
        if not block:
            continue
        cls = _normalize_class_uri(block.get("@type"))
        if not cls.startswith(_ELEMENTARY_PREFIX):
            continue
        instance_path = _parse_identifier(child_id)
        blocks_out.append(
            {
                "path": instance_path,
                "class": cls,
                "parameters": _collect_parameters(block, nodes, file_path),
            }
        )

    blocks_out.sort(key=lambda b: b["path"])
    return {
        "schema_version": 1,
        "source": str(file_path),
        "blocks": blocks_out,
        "connections": _connections_from_graph(nodes),
    }