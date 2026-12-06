"""Import modelica-json CXF (JSON-LD) into PyBog CDL-JSON documents."""

from __future__ import annotations

import re
from typing import Any

from .importer import import_cdl_json

_ASSERT_SUFFIX = ".Utilities.Assert"
_CDL_PREFIX = "Buildings.Controls.OBC."
_RESERVED_IDS = frozenset(
    {
        "switch",
        "case",
        "default",
        "break",
        "return",
        "const",
        "var",
        "let",
        "if",
        "else",
        "for",
        "while",
        "do",
        "function",
        "class",
        "extends",
        "super",
        "new",
        "this",
        "null",
        "true",
        "false",
        "typeof",
        "instanceof",
        "void",
        "delete",
        "in",
        "of",
        "try",
        "catch",
        "finally",
        "throw",
        "async",
        "await",
        "import",
        "from",
        "export",
        "as",
        "with",
        "yield",
        "static",
        "get",
        "set",
        "constructor",
        "arguments",
        "eval",
    }
)


class CxfImportError(ValueError):
    """CXF graph cannot be converted to CDL-JSON."""


def _prop(node: dict[str, Any], name: str) -> Any:
    for key in (f"S231:{name}", f"S231P:{name}"):
        if key in node:
            return node[key]
    return None


def _ref_ids(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        out: list[str] = []
        for item in value:
            out.extend(_ref_ids(item))
        return out
    if isinstance(value, dict) and "@id" in value:
        return [str(value["@id"])]
    return []


def _parse_identifier(node_id: str) -> str:
    label = node_id.rsplit(".", 1)[-1]
    if label in _RESERVED_IDS:
        return f"_{label}"
    return label


def _cdl_class_from_type(type_name: str | None) -> str | None:
    if not type_name:
        return None
    if type_name in ("S231:Block", "S231:ElementaryBlock", "S231P:Block", "S231P:ElementaryBlock"):
        return None
    for prefix in (
        "ex:",
        "http://example.org#",
        "http://data.ashrae.org/S231#",
    ):
        if type_name.startswith(prefix):
            return type_name[len(prefix) :]
    if ":" in type_name and not type_name.startswith("S231"):
        return type_name.split(":", 1)[1]
    return None


def _coerce_scalar(raw: Any, *, dtype: str | None) -> Any:
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, int) and not isinstance(raw, bool):
        return int(raw)
    if isinstance(raw, float):
        return float(raw)
    if raw is None:
        return None
    text = str(raw).strip()
    if dtype and "Boolean" in dtype:
        return text.lower() in ("true", "1")
    if dtype and "Integer" in dtype:
        try:
            return int(float(text))
        except ValueError:
            return text
    if dtype and "Real" in dtype:
        try:
            return float(text)
        except ValueError:
            return text
    if text.lower() in ("true", "false"):
        return text.lower() == "true"
    try:
        if "." in text or "e" in text.lower():
            return float(text)
        return int(text)
    except ValueError:
        return text


def _try_parse_modelica_array(text: str) -> tuple[bool, Any]:
    s = text.strip()
    if not s:
        return False, []

    def coerce(v: str) -> Any:
        t = v.strip()
        if not t:
            return t
        try:
            if "." in t or "e" in t.lower():
                return float(t)
            return int(t)
        except ValueError:
            return t

    if s.startswith("{") and s.endswith("}"):
        inner = s[1:-1].strip()
        if not inner:
            return True, []
        return True, [coerce(x) for x in inner.split(",")]

    if s.startswith("[") and s.endswith("]"):
        inner = s[1:-1].strip()
        if not inner:
            return True, []
        rows = [r.strip() for r in inner.split(";") if r.strip()]
        if len(rows) <= 1:
            row = rows[0] if rows else inner
            return True, [coerce(x) for x in row.split(",") if x.strip()]
        matrix = []
        for row in rows:
            cols = [coerce(x) for x in row.split(",") if x.strip()]
            if not cols:
                raise ValueError("empty matrix row")
            matrix.append(cols)
        return True, matrix
    return False, []


def _param_value(node: dict[str, Any]) -> Any:
    raw = _prop(node, "value")
    if isinstance(raw, dict):
        raw = raw.get("@value", raw)
    dtype_ref = _prop(node, "isOfDataType")
    dtype = None
    if isinstance(dtype_ref, dict):
        dtype = str(dtype_ref.get("@id", ""))
    if isinstance(raw, str):
        ok, parsed = _try_parse_modelica_array(raw)
        if ok:
            return parsed
        return _coerce_scalar(raw, dtype=dtype)
    return _coerce_scalar(raw, dtype=dtype)


def _port_name(label: str | None, fallback_id: str) -> str:
    name = (label or _parse_identifier(fallback_id)).strip()
    name = re.sub(r"\[.*\]", "", name)
    # Array connectors: u[nin] -> u; instance arrays u1..un stay as u1
    return name


def _io_kind(node: dict[str, Any]) -> str:
    type_name = str(node.get("@type", ""))
    if "Boolean" in type_name:
        return "boolean"
    if "Integer" in type_name:
        return "integer"
    return "real"


def _root_prefix(root_id: str) -> str:
    if root_id.endswith(".root"):
        return root_id.rsplit(".", 1)[0] + "."
    return root_id + "."


def _relative_path(node_id: str, root_id: str) -> str:
    prefix = _root_prefix(root_id)
    if node_id.startswith(prefix):
        return node_id[len(prefix) :]
    if node_id == root_id:
        return ""
    # modelica-json ex:Package.Block.inst.port
    alt = root_id + "."
    if node_id.startswith(alt):
        return node_id[len(alt) :]
    return _parse_identifier(node_id)


def _endpoint_path(connector_id: str, root_id: str) -> str:
    rel = _relative_path(connector_id, root_id)
    if not rel:
        return _parse_identifier(connector_id)
    if "." in rel:
        block, port = rel.rsplit(".", 1)
        port = _port_name(str(port), port)
        return f"{block}.{port}"
    return _port_name(None, rel)


def cxf_to_cdl_document(cxf: dict[str, Any]) -> dict[str, Any]:
    """Convert a CXF JSON-LD document to PyBog CDL-JSON."""
    graph = cxf.get("@graph")
    if not isinstance(graph, list):
        raise CxfImportError("CXF document has no @graph array")

    by_id: dict[str, dict[str, Any]] = {}
    for node in graph:
        if isinstance(node, dict) and "@id" in node:
            by_id[str(node["@id"])] = node

    block_types = frozenset({"S231:Block", "S231P:Block", "S231:ElementaryBlock", "S231P:ElementaryBlock"})
    candidates = [n for n in graph if str(n.get("@type", "")) in block_types]
    if not candidates:
        raise CxfImportError("No S231:Block node in CXF @graph")

    child_of: set[str] = set()
    for node in candidates:
        for cid in _ref_ids(_prop(node, "containsBlock")):
            child_of.add(cid)

    roots = [n for n in candidates if str(n["@id"]) not in child_of]
    if not roots:
        roots = candidates
    root = roots[0]
    if len(roots) > 1:
        roots.sort(key=lambda n: len(_ref_ids(_prop(n, "containsBlock"))), reverse=True)
        root = roots[0]

    root_id = str(root["@id"])
    name = str(_prop(root, "label") or _parse_identifier(root_id))

    connection_role: dict[str, str] = {}
    block_nodes: list[tuple[str, dict[str, Any]]] = []

    def register_block(link_id: str, node: dict[str, Any], block_def: dict[str, Any] | None) -> None:
        cdl_class = _cdl_class_from_type(str(node.get("@type", "")))
        if not cdl_class:
            return
        if cdl_class.endswith(_ASSERT_SUFFIX) or cdl_class.endswith(".Assert"):
            return
        block_nodes.append((link_id, node))

        inputs = _parse_block_ports(block_def, "hasInput")
        outputs = _parse_block_ports(block_def, "hasOutput")
        parameters = _parse_block_ports(block_def, "hasParameter")

        for inst_id in _ref_ids(_prop(node, "hasInstance")):
            ident = _parse_identifier(inst_id)
            if ident in inputs:
                connection_role[inst_id] = "input"
            elif ident in outputs:
                connection_role[inst_id] = "output"
            elif ident in parameters:
                connection_role[inst_id] = "parameter"

        for inst_id in _ref_ids(_prop(node, "hasInput")):
            connection_role[inst_id] = "input"
        for inst_id in _ref_ids(_prop(node, "hasOutput")):
            connection_role[inst_id] = "output"
        for inst_id in _ref_ids(_prop(node, "hasParameter")):
            connection_role[inst_id] = "parameter"

    def _parse_block_ports(block_def: dict[str, Any] | None, key: str) -> set[str]:
        if not block_def:
            return set()
        return {_parse_identifier(pid) for pid in _ref_ids(_prop(block_def, key))}

    for link_id in _ref_ids(_prop(root, "containsBlock")):
        node = by_id.get(link_id)
        if not node:
            continue
        block_def = node
        cdl_class = _cdl_class_from_type(str(node.get("@type", "")))
        if cdl_class and ("Buildings.Controls.OBC" in cdl_class or cdl_class.startswith("CDL.")):
            register_block(link_id, node, block_def)

    for inst_id in _ref_ids(_prop(root, "hasInput")):
        connection_role[inst_id] = "interface_in"
    for out_id in _ref_ids(_prop(root, "hasOutput")):
        connection_role[out_id] = "interface_out"

    blocks_out: list[dict[str, Any]] = []
    for link_id, node in block_nodes:
        cdl_class = _cdl_class_from_type(str(node.get("@type", "")))
        assert cdl_class is not None
        block_id = _relative_path(link_id, root_id) or _parse_identifier(link_id)
        params: dict[str, Any] = {}
        for pid in _ref_ids(_prop(node, "hasParameter")):
            pnode = by_id.get(pid)
            if not pnode:
                continue
            pname = _port_name(str(_prop(pnode, "label") or ""), pid)
            params[pname] = _param_value(pnode)
        blocks_out.append({"id": block_id, "class": cdl_class, "parameters": params})

    blocks_out.sort(key=lambda b: b["id"])
    block_ids = {b["id"] for b in blocks_out}

    connections: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()

    def add_connection(src: str, dst: str) -> None:
        key = (src, dst)
        if key in seen:
            return
        seen.add(key)
        connections.append({"from": src, "to": dst})

    for node in graph:
        node_id = node.get("@id")
        if not node_id:
            continue
        targets = _ref_ids(_prop(node, "isConnectedTo"))
        if not targets:
            continue
        src_role = connection_role.get(str(node_id))
        src_ep = _endpoint_path(str(node_id), root_id)
        for tgt_id in targets:
            tgt_role = connection_role.get(tgt_id)
            tgt_ep = _endpoint_path(tgt_id, root_id)

            if src_role == "output" and tgt_role in ("input", "interface_out", None):
                add_connection(src_ep, tgt_ep)
            elif tgt_role == "output" and src_role in ("input", "interface_in", None):
                add_connection(tgt_ep, src_ep)
            elif src_role == "interface_in" and tgt_role == "input":
                add_connection(src_ep, tgt_ep)
            elif src_role == "output" and tgt_role == "interface_out":
                add_connection(src_ep, tgt_ep)
            elif src_role == "input" and tgt_role == "output":
                add_connection(tgt_ep, src_ep)
            elif src_ep.endswith(".y") or src_ep == "y":
                add_connection(src_ep, tgt_ep)
            else:
                add_connection(tgt_ep, src_ep)

    # Document-level I/O from connections touching root interface ports
    inputs: list[dict[str, Any]] = []
    outputs: list[dict[str, Any]] = []
    for link_id in _ref_ids(_prop(root, "hasInput")):
        node = by_id.get(link_id, {})
        iname = _port_name(str(_prop(node, "label") or ""), link_id)
        inputs.append({"name": iname, "type": _io_kind(node)})
    for link_id in _ref_ids(_prop(root, "hasOutput")):
        node = by_id.get(link_id, {})
        oname = _port_name(str(_prop(node, "label") or ""), link_id)
        outputs.append({"name": oname, "type": _io_kind(node)})

    normalized_conns: list[dict[str, str]] = []
    for conn in connections:
        fr, to = conn["from"], conn["to"]
        if "." not in fr and fr not in block_ids and any(i["name"] == fr for i in inputs):
            pass
        elif "." not in to and to not in block_ids and any(o["name"] == to for o in outputs):
            if "." in fr:
                normalized_conns.append({"from": fr, "to": to})
            else:
                normalized_conns.append(conn)
            continue
        normalized_conns.append(conn)

    inputs.sort(key=lambda x: x["name"])
    outputs.sort(key=lambda x: x["name"])
    normalized_conns.sort(key=lambda c: (c["from"], c["to"]))

    return {
        "name": name,
        "inputs": inputs,
        "outputs": outputs,
        "blocks": blocks_out,
        "connections": normalized_conns,
    }


def import_cxf(
    cxf: dict[str, Any],
    **import_kwargs: Any,
):
    """Build a :class:`BogFolderBuilder` from CXF JSON-LD (via CDL-JSON)."""
    document = cxf_to_cdl_document(cxf)
    return import_cdl_json(document, **import_kwargs)