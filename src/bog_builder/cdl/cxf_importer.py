"""Import modelica-json CXF (JSON-LD) into PyBog CDL-JSON documents.

modelica-json writes a block's parameter values as they appear in the Modelica
source, so an instance value can be a number, a reference to a parameter of the
enclosing block (``damPosHys``), or arithmetic over those (``0.5*damPosHys``,
``273.15 +20``). :func:`cxf_to_cdl_document` evaluates such values against the
enclosing block's parameters; a value it cannot evaluate (an enumeration
literal, or a parameter that has no default) is left as text, and the importer
then refuses the block instead of exporting a made-up number. Pass
``parameters`` to supply or override those values.
"""

from __future__ import annotations

import ast
import operator
import re
from typing import Any
from urllib.parse import unquote

from .importer import import_cdl_json
from .mapping import lookup_cdl_mapping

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


def _local_name(text: str) -> str:
    """Name as CDL-JSON writes it: ``u[2]`` (``u%5B2%5D`` in an IRI) is ``u2``."""
    name = re.sub(r"\[(\d+)\]", r"\1", unquote(text))
    return re.sub(r"\[.*\]", "", name)


def _parse_identifier(node_id: str) -> str:
    label = _local_name(node_id.rsplit(".", 1)[-1])
    if label in _RESERVED_IDS:
        return f"_{label}"
    return label


#: Spellings of the ASHRAE 231 vocabulary namespace: compact prefixes and the
#: IRIs modelica-json has written (``S231P`` with https in current output).
_S231_NAMESPACES = (
    "S231:",
    "S231P:",
    "http://data.ashrae.org/S231#",
    "https://data.ashrae.org/S231#",
    "http://data.ashrae.org/S231P#",
    "https://data.ashrae.org/S231P#",
)
_BLOCK_TERMS = frozenset({"Block", "ElementaryBlock"})


def _s231_local(type_name: str) -> str | None:
    """Name within the ASHRAE 231 namespace, or ``None`` for any other type."""
    for namespace in _S231_NAMESPACES:
        if type_name.startswith(namespace):
            return type_name[len(namespace) :]
    return None


def _cdl_class_from_type(type_name: str | None) -> str | None:
    """Modelica class of a block instance, or ``None`` for a vocabulary term.

    An instance is typed with its class name in whichever namespace the
    translator used (``ex:``, ``http://example.org#`` or the 231 namespace
    itself). Vocabulary terms such as ``Block`` and ``RealInput`` have no
    package path, which is what tells the two apart inside the 231 namespace.
    """
    if not type_name:
        return None
    local = _s231_local(type_name)
    if local is not None:
        return local if "." in local else None
    if "#" in type_name:
        return type_name.rsplit("#", 1)[1] or None
    if ":" in type_name:
        return type_name.split(":", 1)[1] or None
    return None


_BOOLEAN_LITERALS = {"true": True, "1": True, "false": False, "0": False}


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
        # Anything but a literal is a reference or an expression; keep the
        # text so _resolve_value can look it up.
        return _BOOLEAN_LITERALS.get(text.lower(), text)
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


def _qualify_class(cdl_class: str, root_id: str) -> str:
    """Full name of a class written relative to an enclosing package.

    Modelica looks a name up in the enclosing packages, innermost first, so
    ``Reals.Sources.Constant`` inside ``Buildings.Controls.OBC.CDL.Reals.Validation``
    is ``Buildings.Controls.OBC.CDL.Reals.Sources.Constant``.
    """
    if lookup_cdl_mapping(cdl_class) is not None:
        return cdl_class
    enclosing = (_cdl_class_from_type(root_id) or "").split(".")
    for depth in range(len(enclosing) - 1, 0, -1):
        candidate = ".".join(enclosing[:depth]) + "." + cdl_class
        if lookup_cdl_mapping(candidate) is not None:
            return candidate
    return cdl_class


class _NotArithmetic(Exception):
    """The text is not arithmetic over known numbers."""


_BINARY_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
}


def _dotted_name(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return f"{_dotted_name(node.value)}.{node.attr}"
    raise _NotArithmetic


def _number(node: ast.AST, scope: dict[str, Any]) -> int | float:
    if isinstance(node, ast.Constant):
        value = node.value
    elif isinstance(node, ast.Name | ast.Attribute):
        value = scope.get(_dotted_name(node))
    elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub | ast.UAdd):
        operand = _number(node.operand, scope)
        return -operand if isinstance(node.op, ast.USub) else operand
    elif isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPS:
        try:
            return _BINARY_OPS[type(node.op)](_number(node.left, scope), _number(node.right, scope))
        except (ArithmeticError, ValueError) as exc:
            raise _NotArithmetic from exc
    else:
        raise _NotArithmetic
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise _NotArithmetic
    return value


def _resolve_value(value: Any, scope: dict[str, Any]) -> Any:
    """Evaluate a parameter value written as a reference or arithmetic.

    Only names in ``scope``, numbers, ``+ - * / ^`` and parentheses are
    evaluated. Anything else is returned unchanged.
    """
    if isinstance(value, list):
        return [_resolve_value(item, scope) for item in value]
    if not isinstance(value, str):
        return value
    text = value.strip()
    if text in scope:
        return scope[text]
    try:
        tree = ast.parse(text.replace("^", "**"), mode="eval")
        return _number(tree.body, scope)
    except (SyntaxError, ValueError, _NotArithmetic):
        return value


def _parameter_scope(
    root: dict[str, Any],
    by_id: dict[str, dict[str, Any]],
    overrides: dict[str, Any] | None,
) -> dict[str, Any]:
    """Values of the enclosing block's parameters, by name."""
    scope: dict[str, Any] = {}
    for pid in _ref_ids(_prop(root, "hasParameter")):
        node = by_id.get(pid)
        if node is None:
            continue
        name = _port_name(str(_prop(node, "label") or ""), pid)
        if _prop(node, "value") is not None:
            scope[name] = _param_value(node)
        else:
            scope.setdefault(name, None)
    declared = set(scope)
    for name, value in (overrides or {}).items():
        # A dotted name is a constant from another class, such as an enumeration literal.
        if name not in declared and "." not in name:
            known = ", ".join(sorted(declared)) or "none"
            raise CxfImportError(
                f"parameters: {name!r} is not a parameter of this block (parameters: {known})"
            )
        scope[name] = value
    scope = {name: value for name, value in scope.items() if value is not None}
    # A default can refer to another parameter; each pass resolves one more level.
    for _ in range(len(scope)):
        resolved = {name: _resolve_value(value, scope) for name, value in scope.items()}
        if resolved == scope:
            break
        scope = resolved
    return scope


def _port_name(label: str | None, fallback_id: str) -> str:
    return _local_name((label or _parse_identifier(fallback_id)).strip())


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
    scope: dict[str, Any],
) -> dict[str, Any]:
    params: dict[str, Any] = {}
    for pid in _ref_ids(_prop(node, "hasParameter")):
        pnode = by_id.get(pid)
        if not pnode:
            continue
        pname = _port_name(str(_prop(pnode, "label") or ""), pid)
        params[pname] = _resolve_value(_param_value(pnode), scope)
    # modelica-json lists a block's connectors and its parameter assignments
    # together under hasInstance; only an assignment carries a value.
    for inst_id in _ref_ids(_prop(node, "hasInstance")):
        inst = by_id.get(inst_id)
        if inst is None or _prop(inst, "value") is None:
            continue
        params[_parse_identifier(inst_id)] = _resolve_value(_param_value(inst), scope)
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
        labels[connector_id] = rel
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
    src_role: str | None,
    src_ep: str,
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


def _is_assert(node: dict[str, Any]) -> bool:
    cdl_class = _cdl_class_from_type(str(node.get("@type", ""))) or ""
    return cdl_class.endswith(_ASSERT_SUFFIX) or cdl_class.endswith(".Assert")


def _reject_conditional_instances(root: dict[str, Any], by_id: dict[str, dict[str, Any]]) -> None:
    """Refuse a block whose instances or connectors are declared with ``if``.

    CXF lists a conditional component whether or not its condition holds, and
    this importer does not evaluate the condition, so importing it would add
    blocks and connections that the sequence may not have.
    """
    conditional: list[str] = []
    for key in ("containsBlock", "hasInput", "hasOutput"):
        for link_id in _ref_ids(_prop(root, key)):
            node = by_id.get(link_id)
            if node is None or _is_assert(node):
                continue
            flag = _prop(node, "isConditionalComponent")
            if isinstance(flag, dict):
                flag = flag.get("@value")
            if flag is True or str(flag).strip().lower() == "true":
                label = _port_name(str(_prop(node, "label") or ""), link_id)
                condition = _prop(node, "conditionalExpression")
                conditional.append(f"{label} (if {condition})" if condition else label)
    if conditional:
        shown = ", ".join(conditional[:5]) + (", ..." if len(conditional) > 5 else "")
        raise CxfImportError(
            f"{len(conditional)} conditional component(s) are not evaluated from CXF: {shown}. "
            "Flatten the sequence first (python -m bog_builder.cdl.flatten on "
            "modelica-json -o json output, see docs/making-cdl.md) and import the "
            "flattened CDL-JSON."
        )


def cxf_to_cdl_document(
    cxf: dict[str, Any], *, parameters: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Convert a CXF JSON-LD document to PyBog CDL-JSON.

    ``parameters`` gives values for parameters of the enclosing block, by name,
    replacing their defaults. Use it for a parameter that has no default, and
    with a dotted name for a constant defined in another class, for example
    ``{"Buildings.Controls.OBC.ASHRAE.G36.Types.FreezeProtectionStages.stage0": 0}``.
    """
    graph = cxf.get("@graph")
    if not isinstance(graph, list):
        raise CxfImportError(
            "CXF document has no @graph array (modelica-json writes one for each block; "
            "a package file has none)"
        )
    graph = [node for node in graph if isinstance(node, dict)]

    by_id: dict[str, dict[str, Any]] = {}
    for node in graph:
        if "@id" in node:
            by_id[str(node["@id"])] = node

    candidates = [n for n in graph if _s231_local(str(n.get("@type", ""))) in _BLOCK_TERMS]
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
    _reject_conditional_instances(root, by_id)
    scope = _parameter_scope(root, by_id, parameters)

    connection_role: dict[str, str] = {}
    connector_labels: dict[str, str] = {}
    dropped_connectors: set[str] = set()
    block_nodes: list[tuple[str, dict[str, Any], str]] = []

    def _collect_dropped_connectors(node: dict[str, Any], block_link_id: str) -> None:
        dropped_connectors.add(block_link_id)
        for key in ("hasInstance", "hasInput", "hasOutput", "hasParameter"):
            for cid in _ref_ids(_prop(node, key)):
                dropped_connectors.add(cid)

    def register_block(link_id: str, node: dict[str, Any], cdl_class: str) -> None:
        if _is_assert(node):
            _collect_dropped_connectors(node, link_id)
            return
        block_nodes.append((link_id, node, cdl_class))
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
        if cdl_class is None:
            raise CxfImportError(
                f"Block {_parse_identifier(link_id)!r} has no class: "
                f"@type is {node.get('@type')!r}"
            )
        register_block(link_id, node, _qualify_class(cdl_class, root_id))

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
    for link_id, node, cdl_class in block_nodes:
        block_id = _relative_path(link_id, root_id) or _parse_identifier(link_id)
        blocks_out.append(
            {
                "id": block_id,
                "class": cdl_class,
                "parameters": _block_parameters(node, by_id, scope),
            }
        )

    blocks_out.sort(key=lambda b: b["id"])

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
                src_role=src_role,
                src_ep=src_ep,
                tgt_role=tgt_role,
                tgt_ep=tgt_ep,
                add_connection=add_connection,
            )

    inputs.sort(key=lambda x: x["name"])
    outputs.sort(key=lambda x: x["name"])
    connections.sort(key=lambda c: (c["from"], c["to"]))

    return {
        "name": name,
        "inputs": inputs,
        "outputs": outputs,
        "blocks": blocks_out,
        "connections": connections,
    }


def import_cxf(
    cxf: dict[str, Any],
    *,
    parameters: dict[str, Any] | None = None,
    **import_kwargs: Any,
):
    """Build a :class:`BogFolderBuilder` from CXF JSON-LD (via CDL-JSON).

    ``parameters`` is passed to :func:`cxf_to_cdl_document`; the other keyword
    arguments go to :func:`bog_builder.cdl.import_cdl_json`.
    """
    document = cxf_to_cdl_document(cxf, parameters=parameters)
    return import_cdl_json(document, **import_kwargs)