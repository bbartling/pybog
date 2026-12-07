"""Import modelica-json CXF (JSON-LD) into PyBog CDL-JSON documents."""

from __future__ import annotations

import re
from typing import Any

from .importer import import_cdl_json

_ASSERT_SUFFIX = ".Utilities.Assert"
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
_PARAM_IDENT = re.compile(
    r"^(k(_\d+)?|nin|nIn|nOut|nSta|n|duration|delay|sampleTime|period|offset|startTime|"
    r"integerTrue|integerFalse|p|t|uMin|uMax|h|table|x1|x2|f1|f2)$"
)
_KNOWN_OUTPUT_IDENTS = frozenset(
    {
        "y",
        "yAftSup",
        "TWetBul",
        "TDewPoi",
        "h",
        "passed",
        "y1",
        "clock",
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
    return re.sub(r"\[.*\]", "", name)


def _io_kind(node: dict[str, Any]) -> str:
    type_name = str(node.get("@type", ""))
    if "Boolean" in type_name:
        return "boolean"
    if "Integer" in type_name:
        return "integer"
    return "real"


def _default_value(node: dict[str, Any], *, kind: str) -> Any:
    raw = _prop(node, "defaultValue")
    if raw is None:
        return None
    return _coerce_scalar(raw, dtype=f"S231:{kind.capitalize()}")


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
    alt = root_id + "."
    if node_id.startswith(alt):
        return node_id[len(alt) :]
    return _parse_identifier(node_id)


def _infer_port_role(ident: str) -> str | None:
    if _PARAM_IDENT.match(ident):
        return "parameter"
    if ident in _KNOWN_OUTPUT_IDENTS:
        return "output"
    if ident == "u" or re.fullmatch(r"u\d+", ident):
        return "input"
    if ident in {"TSet", "TZon", "TDryBul", "phi", "message", "trigger", "clock"}:
        return "input"
    return None


def _regroup_parameters(params: dict[str, Any]) -> dict[str, Any]:
    grouped: dict[str, list[tuple[int, Any]]] = {}
    out: dict[str, Any] = {}
    for key, val in params.items():
        match = re.fullmatch(r"(.+)_(\d+)", key)
        if match:
            grouped.setdefault(match.group(1), []).append((int(match.group(2)), val))
        else:
            out[key] = val
    for base, items in grouped.items():
        items.sort(key=lambda pair: pair[0])
        if items and all(i == idx for idx, (i, _) in enumerate(items, start=1)):
            out[base] = [v for _, v in items]
        else:
            for i, v in items:
                out[f"{base}_{i}"] = v
    return out


def _block_parameters(
    node: dict[str, Any],
    by_id: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    params: dict[str, Any] = {}
    for pid in _ref_ids(_prop(node, "hasParameter")):
        pnode = by_id.get(pid)
        if not pnode:
            continue
        pname = _port_name(str(_prop(pnode, "label") or ""), pid)
        params[pname] = _param_value(pnode)
    for inst_id in _ref_ids(_prop(node, "hasInstance")):
        ident = _parse_identifier(inst_id)
        if _infer_port_role(ident) != "parameter" and ident != "k":
            continue
        inst = by_id.get(inst_id)
        if inst is None or _prop(inst, "value") is None:
            continue
        params[ident] = _param_value(inst)
    return _regroup_parameters(params)


def _register_connector_endpoint(
    connector_id: str,
    root_id: str,
    labels: dict[str, str],
    *,
    block_id: str | None = None,
    port_label: str | None = None,
) -> None:
    if block_id is not None:
        port = _port_name(port_label, connector_id)
        labels[connector_id] = f"{block_id}.{port}"
        return
    rel = _relative_path(connector_id, root_id)
    if rel:
        labels[connector_id] = rel.replace(".", ".") if "." in rel else rel
    else:
        labels[connector_id] = _port_name(port_label, connector_id)


def _endpoint_path(connector_id: str, root_id: str, labels: dict[str, str]) -> str:
    if connector_id in labels:
        return labels[connector_id]
    rel = _relative_path(connector_id, root_id)
    if not rel:
        return _parse_identifier(connector_id)
    if "." in rel:
        block, port = rel.rsplit(".", 1)
        port = _port_name(str(port), port)
        return f"{block}.{port}"
    return _port_name(None, rel)


def _orient_and_connect(
    *,
    src_id: str,
    src_role: str | None,
    src_ep: str,
    tgt_id: str,
    tgt_role: str | None,
    tgt_ep: str,
    add_connection: Any,
) -> None:
    if src_role == "interface_in" and tgt_role == "input":
        add_connection(src_ep, tgt_ep)
    elif src_role == "input" and tgt_role == "interface_in":
        add_connection(tgt_ep, src_ep)
    elif src_role == "interface_in" and tgt_role == "interface_out":
        add_connection(src_ep, tgt_ep)
    elif src_role == "interface_out" and tgt_role == "interface_in":
        add_connection(tgt_ep, src_ep)
    elif src_role == "output" and tgt_role in ("input", "interface_out", None):
        add_connection(src_ep, tgt_ep)
    elif tgt_role == "output" and src_role in ("input", "interface_in", None):
        add_connection(tgt_ep, src_ep)
    elif src_role == "input" and tgt_role == "output":
        add_connection(tgt_ep, src_ep)
    elif src_ep.endswith(".y") or src_ep == "y":
        add_connection(src_ep, tgt_ep)
    elif tgt_ep.endswith(".y"):
        add_connection(tgt_ep, src_ep)
    elif src_role == "interface_in":
        add_connection(src_ep, tgt_ep)
    elif tgt_role == "interface_in":
        add_connection(tgt_ep, src_ep)
    else:
        add_connection(tgt_ep, src_ep)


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
    if len(roots) > 1:
        roots.sort(key=lambda n: len(_ref_ids(_prop(n, "containsBlock"))), reverse=True)
    root = roots[0]

    root_id = str(root["@id"])
    name = str(_prop(root, "label") or _parse_identifier(root_id))

    connection_role: dict[str, str] = {}
    connector_labels: dict[str, str] = {}
    dropped_connectors: set[str] = set()
    block_nodes: list[tuple[str, dict[str, Any]]] = []

    def _collect_dropped_connectors(node: dict[str, Any], block_link_id: str) -> None:
        dropped_connectors.add(block_link_id)
        for key in ("hasInstance", "hasInput", "hasOutput", "hasParameter"):
            for cid in _ref_ids(_prop(node, key)):
                dropped_connectors.add(cid)

    def register_block(link_id: str, node: dict[str, Any]) -> None:
        cdl_class = _cdl_class_from_type(str(node.get("@type", "")))
        if not cdl_class:
            return
        if cdl_class.endswith(_ASSERT_SUFFIX) or cdl_class.endswith(".Assert"):
            _collect_dropped_connectors(node, link_id)
            return
        block_nodes.append((link_id, node))
        block_id = _relative_path(link_id, root_id) or _parse_identifier(link_id)

        schema_inputs = {_parse_identifier(pid) for pid in _ref_ids(_prop(node, "hasInput"))}
        schema_outputs = {_parse_identifier(pid) for pid in _ref_ids(_prop(node, "hasOutput"))}
        schema_params = {_parse_identifier(pid) for pid in _ref_ids(_prop(node, "hasParameter"))}

        for inst_id in _ref_ids(_prop(node, "hasInstance")):
            ident = _parse_identifier(inst_id)
            label = _prop(by_id.get(inst_id, {}), "label")
            _register_connector_endpoint(
                inst_id, root_id, connector_labels, block_id=block_id, port_label=str(label or ident)
            )
            if ident in schema_inputs:
                connection_role[inst_id] = "input"
            elif ident in schema_outputs:
                connection_role[inst_id] = "output"
            elif ident in schema_params:
                connection_role[inst_id] = "parameter"
            else:
                role = _infer_port_role(ident)
                if role in ("input", "output"):
                    connection_role[inst_id] = role

        for inst_id in _ref_ids(_prop(node, "hasInput")):
            connection_role[inst_id] = "input"
            ident = _parse_identifier(inst_id)
            label = str(_prop(by_id.get(inst_id, {}), "label") or ident)
            _register_connector_endpoint(
                inst_id, root_id, connector_labels, block_id=block_id, port_label=label
            )
        for inst_id in _ref_ids(_prop(node, "hasOutput")):
            connection_role[inst_id] = "output"
            ident = _parse_identifier(inst_id)
            label = str(_prop(by_id.get(inst_id, {}), "label") or ident)
            _register_connector_endpoint(
                inst_id, root_id, connector_labels, block_id=block_id, port_label=label
            )
        for inst_id in _ref_ids(_prop(node, "hasParameter")):
            connection_role[inst_id] = "parameter"

    for link_id in _ref_ids(_prop(root, "containsBlock")):
        node = by_id.get(link_id)
        if not node:
            continue
        cdl_class = _cdl_class_from_type(str(node.get("@type", "")))
        if cdl_class and ("Buildings.Controls.OBC" in cdl_class or cdl_class.startswith("CDL.")):
            register_block(link_id, node)

    inputs: list[dict[str, Any]] = []
    outputs: list[dict[str, Any]] = []
    for link_id in _ref_ids(_prop(root, "hasInput")):
        node = by_id.get(link_id, {})
        iname = _port_name(str(_prop(node, "label") or ""), link_id)
        kind = _io_kind(node)
        connection_role[link_id] = "interface_in"
        connector_labels[link_id] = iname
        entry: dict[str, Any] = {"name": iname, "type": kind}
        default = _default_value(node, kind=kind)
        if default is not None:
            entry["default"] = default
        inputs.append(entry)
    for link_id in _ref_ids(_prop(root, "hasOutput")):
        node = by_id.get(link_id, {})
        oname = _port_name(str(_prop(node, "label") or ""), link_id)
        connection_role[link_id] = "interface_out"
        connector_labels[link_id] = oname
        outputs.append({"name": oname, "type": _io_kind(node)})

    blocks_out: list[dict[str, Any]] = []
    for link_id, node in block_nodes:
        cdl_class = _cdl_class_from_type(str(node.get("@type", "")))
        assert cdl_class is not None
        block_id = _relative_path(link_id, root_id) or _parse_identifier(link_id)
        blocks_out.append(
            {
                "id": block_id,
                "class": cdl_class,
                "parameters": _block_parameters(node, by_id),
            }
        )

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
        node_id_str = str(node_id)
        if node_id_str in dropped_connectors:
            continue
        targets = _ref_ids(_prop(node, "isConnectedTo"))
        if not targets:
            continue
        src_role = connection_role.get(node_id_str)
        if src_role == "parameter":
            continue
        src_ep = _endpoint_path(node_id_str, root_id, connector_labels)
        for tgt_id in targets:
            if tgt_id in dropped_connectors:
                continue
            tgt_role = connection_role.get(tgt_id)
            if tgt_role == "parameter":
                continue
            tgt_ep = _endpoint_path(tgt_id, root_id, connector_labels)
            _orient_and_connect(
                src_id=node_id_str,
                src_role=src_role,
                src_ep=src_ep,
                tgt_id=tgt_id,
                tgt_role=tgt_role,
                tgt_ep=tgt_ep,
                add_connection=add_connection,
            )

    normalized_conns: list[dict[str, str]] = []
    for conn in connections:
        fr, to = conn["from"], conn["to"]
        if "." not in fr and fr not in block_ids and any(i["name"] == fr for i in inputs):
            normalized_conns.append(conn)
        elif "." not in to and to not in block_ids and any(o["name"] == to for o in outputs):
            normalized_conns.append(conn)
        else:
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