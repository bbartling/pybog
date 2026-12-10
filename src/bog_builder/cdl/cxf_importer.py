"""Import modelica-json CXF (JSON-LD) into PyBog CDL-JSON documents.

:func:`read_cxf` is the one reader of a CXF file: it finds the block the file
describes and the class of each block inside it. :func:`cxf_to_cdl_document`
builds the importer's document on it, and
:func:`bog_builder.cdl.cxf_graph.cxf_jsonld_to_graph` the parity listing.

modelica-json writes a block's parameter values as they appear in the Modelica
source, so an instance value can be a number, a reference to a parameter of the
enclosing block (``damPosHys``), or arithmetic over those (``0.5*damPosHys``,
``273.15 +20``). :func:`cxf_to_cdl_document` evaluates such values against the
enclosing block's parameters; a value it cannot evaluate (a parameter that has
no default) is left as text, and the importer then refuses the block instead of
exporting a made-up number. Pass ``parameters`` to supply or override those
values.

modelica-json writes one file for each class, at the path of the class name.
Given that directory (``cxf_dir``, or a file path to read), the importer also
reads the neighbouring files: an instance of another sequence is replaced by
that sequence's blocks, a constant of another class
(``...Types.OperationModes.occupied``) takes its value from the package file,
and port directions come from the class definitions. A component declared with
``if`` is kept or left out by evaluating its condition.
"""

from __future__ import annotations

import ast
import json
import operator
import os
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import unquote

from .importer import import_cdl_json
from .mapping import lookup_cdl_mapping

_ASSERT_SUFFIX = ".Utilities.Assert"
_CDL_PACKAGE = "Buildings.Controls.OBC.CDL."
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


def _enclosing_candidates(name: str, within: str) -> list[str]:
    """``name`` as written, then prefixed by each enclosing package, innermost first."""
    enclosing = within.split(".") if within else []
    return [name] + [
        ".".join(enclosing[:depth]) + "." + name for depth in range(len(enclosing) - 1, 0, -1)
    ]


def _qualify_class(cdl_class: str, root_id: str) -> str:
    """Full name of a class written relative to an enclosing package.

    Modelica looks a name up in the enclosing packages, innermost first, so
    ``Reals.Sources.Constant`` inside ``Buildings.Controls.OBC.CDL.Reals.Validation``
    is ``Buildings.Controls.OBC.CDL.Reals.Sources.Constant``.
    """
    for candidate in _enclosing_candidates(cdl_class, _cdl_class_from_type(root_id) or ""):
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


class _Unresolved(str):
    """Text the enclosing sequence gave an instance without evaluating it.

    The names in it belong to the enclosing sequence (``scope``), and a
    parameter of the inner class may have the same name, so the inner sequence
    does not look them up among its own.
    """

    scope: _Scope


def _unresolved(value: Any, scope: _Scope) -> Any:
    if isinstance(value, list):
        return [_unresolved(item, scope) for item in value]
    if not isinstance(value, str):
        return value
    text = _Unresolved(value)
    text.scope = scope
    return text


def _plain(value: Any) -> Any:
    if isinstance(value, list):
        return [_plain(item) for item in value]
    return str(value) if isinstance(value, _Unresolved) else value


_DOTTED_NAME = re.compile(r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+")


class _Scope(dict):
    """Parameter values of one block, by name.

    A dotted name that is not set here is a constant of another class; ``constant``
    reads it from the CXF directory when there is one, and ``literal`` gives
    the full name of an enumeration literal. ``path`` is the instance path to
    the block (``inner.`` for an instance named ``inner``), for messages.
    """

    def __init__(
        self,
        values: dict[str, Any],
        *,
        declared: frozenset[str] = frozenset(),
        constant: Callable[[str], Any] | None = None,
        literal: Callable[[str], str] | None = None,
    ) -> None:
        super().__init__(values)
        self.declared = declared
        self._constant = constant
        self._literal = literal
        self.path = ""

    def literal(self, name: str) -> _EnumerationLiteral:
        return _EnumerationLiteral(self._literal(name) if self._literal else name)

    def _lookup(self, name: Any) -> Any:
        if dict.__contains__(self, name):
            return dict.__getitem__(self, name)
        if self._constant is not None and isinstance(name, str) and _DOTTED_NAME.fullmatch(name):
            return self._constant(name)
        return None

    def __contains__(self, name: object) -> bool:
        return self._lookup(name) is not None

    def __getitem__(self, name: str) -> Any:
        value = self._lookup(name)
        if value is None:
            raise KeyError(name)
        return value

    def get(self, name: str, default: Any = None) -> Any:
        value = self._lookup(name)
        return default if value is None else value

    def with_values(self, values: dict[str, Any]) -> _Scope:
        return _Scope(
            values, declared=self.declared, constant=self._constant, literal=self._literal
        )


def _resolve_value(value: Any, scope: dict[str, Any]) -> Any:
    """Evaluate a parameter value written as a reference or arithmetic.

    Names in ``scope``, numbers, ``+ - * / ^`` and parentheses are evaluated,
    and so is a Boolean expression over those (``have_x and not have_y``,
    ``typ == Types.Kind.a``). Anything else is returned unchanged.
    """
    if isinstance(value, list):
        return [_resolve_value(item, scope) for item in value]
    if not isinstance(value, str) or isinstance(value, _Unresolved):
        return value
    text = value.strip()
    if text in scope:
        return scope[text]
    try:
        tree = ast.parse(text.replace("^", "**"), mode="eval")
        return _number(tree.body, scope)
    except (SyntaxError, ValueError, _NotArithmetic):
        pass
    if isinstance(scope, _Scope) and not re.fullmatch(r"[\w.]+", text):
        try:
            result = _condition_value(_condition_tree(text), scope)
        except _Unevaluable:
            return value
        if isinstance(result, bool):
            return result
    return value


def _parameter_scope(
    root: dict[str, Any],
    by_id: dict[str, dict[str, Any]],
    overrides: dict[str, Any] | None,
    *,
    constant: Callable[[str], Any] | None = None,
    literal: Callable[[str], str] | None = None,
    check_names: bool = True,
) -> _Scope:
    """Values of the enclosing block's parameters and constants, by name.

    ``check_names`` refuses an override that is not a parameter of the block;
    it is off for the assignments an enclosing sequence makes on an instance.
    """
    values: dict[str, Any] = {}
    for cid in _ref_ids(_prop(root, "hasConstant")):
        node = by_id.get(cid)
        if node is not None and _prop(node, "value") is not None:
            values[_port_name(str(_prop(node, "label") or ""), cid)] = _param_value(node)
    constants = frozenset(values)
    for pid in _ref_ids(_prop(root, "hasParameter")):
        node = by_id.get(pid)
        if node is None:
            continue
        name = _port_name(str(_prop(node, "label") or ""), pid)
        if _prop(node, "value") is not None:
            values[name] = _param_value(node)
        else:
            values.setdefault(name, None)
    declared = frozenset(values) - constants
    for name, value in (overrides or {}).items():
        # A dotted name is a constant from another class, such as an enumeration literal.
        if check_names and name not in declared and "." not in name:
            known = ", ".join(sorted(declared)) or "none"
            raise CxfImportError(
                f"parameters: {name!r} is not a parameter of this block (parameters: {known})"
            )
        values[name] = value
    scope = _Scope(
        {name: value for name, value in values.items() if value is not None},
        declared=declared,
        constant=constant,
        literal=literal,
    )
    # A default can refer to another parameter; each pass resolves one more level.
    for _ in range(len(scope)):
        resolved = {name: _resolve_value(value, scope) for name, value in scope.items()}
        if resolved == scope:
            break
        scope = scope.with_values(resolved)
    return scope


class _Unevaluable(Exception):
    """A condition cannot be evaluated; ``missing`` names the values it needs."""

    def __init__(self, missing: tuple[str, ...] = ()) -> None:
        super().__init__(", ".join(missing))
        self.missing = missing


class _EnumerationLiteral:
    """An enumeration literal, by name.

    Two are the same literal when one name is the other written in full
    (``Types.HeatingCoil.None`` and ``Buildings...Types.HeatingCoil.None``).
    """

    def __init__(self, name: str) -> None:
        self.name = name

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, _EnumerationLiteral):
            return NotImplemented
        short, full = sorted((self.name, other.name), key=len)
        return full == short or full.endswith("." + short)

    __hash__ = None  # type: ignore[assignment]


_COMPARISONS = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
}


def _is_number(value: Any) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool)


def _condition_tree(text: str) -> ast.AST:
    text = text.replace("<>", "!=").replace("^", "**")
    text = re.sub(r"\btrue\b", "True", re.sub(r"\bfalse\b", "False", text))
    try:
        return ast.parse(text.strip(), mode="eval").body
    except (SyntaxError, ValueError):
        raise _Unevaluable from None


def _condition_value(node: ast.AST, scope: _Scope, depth: int = 0) -> Any:
    """Value of one node of a condition: a Boolean, a number or an enumeration literal."""
    if isinstance(node, ast.Constant) and isinstance(node.value, bool | int | float):
        return node.value
    if isinstance(node, ast.Name | ast.Attribute):
        try:
            name = _dotted_name(node)
        except _NotArithmetic:
            raise _Unevaluable from None
        value = scope.get(name)
        if value is None:
            if "." in name:
                return scope.literal(name)
            # A parameter with no value can be supplied; any other name cannot.
            raise _Unevaluable((scope.path + name,) if name in scope.declared else ())
        if isinstance(value, str):
            # The value is itself an expression, over the names of the sequence that wrote it.
            if isinstance(value, _Unresolved):
                scope = value.scope
            if _DOTTED_NAME.fullmatch(value.strip()) and value.strip() not in scope:
                return scope.literal(value.strip())
            if depth > 20:
                raise _Unevaluable
            return _condition_value(_condition_tree(value), scope, depth + 1)
        return value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        operand = _condition_value(node.operand, scope, depth)
        if not isinstance(operand, bool):
            raise _Unevaluable
        return not operand
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub | ast.UAdd):
        operand = _condition_value(node.operand, scope, depth)
        if not _is_number(operand):
            raise _Unevaluable
        return -operand if isinstance(node.op, ast.USub) else operand
    if isinstance(node, ast.BoolOp):
        # ``false and x`` is false and ``true or x`` is true whatever ``x`` is,
        # so a value that is missing only matters when the others do not decide.
        decides = isinstance(node.op, ast.Or)
        missing: list[str] = []
        unevaluable = False
        for operand in node.values:
            try:
                value = _condition_value(operand, scope, depth)
            except _Unevaluable as exc:
                unevaluable = True
                missing.extend(exc.missing)
                continue
            if not isinstance(value, bool):
                raise _Unevaluable
            if value is decides:
                return decides
        if unevaluable:
            raise _Unevaluable(tuple(dict.fromkeys(missing)))
        return not decides
    if isinstance(node, ast.Compare) and len(node.ops) == 1 and type(node.ops[0]) in _COMPARISONS:
        left = _condition_value(node.left, scope, depth)
        right = _condition_value(node.comparators[0], scope, depth)
        same_kind = (
            (_is_number(left) and _is_number(right))
            or (isinstance(left, bool) and isinstance(right, bool))
            or (isinstance(left, _EnumerationLiteral) and isinstance(right, _EnumerationLiteral))
        )
        ordered = not isinstance(node.ops[0], ast.Eq | ast.NotEq)
        if not same_kind or (ordered and not _is_number(left)):
            raise _Unevaluable
        return _COMPARISONS[type(node.ops[0])](left, right)
    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPS:
        left = _condition_value(node.left, scope, depth)
        right = _condition_value(node.right, scope, depth)
        if not (_is_number(left) and _is_number(right)):
            raise _Unevaluable
        try:
            return _BINARY_OPS[type(node.op)](left, right)
        except (ArithmeticError, ValueError):
            raise _Unevaluable from None
    raise _Unevaluable


def _condition_holds(condition: Any, scope: _Scope) -> bool:
    """Evaluate the condition of an ``if`` declaration from the block's parameters.

    The condition is Modelica text: parameter names, enumeration literals,
    numbers, ``true``/``false``, ``not``/``and``/``or``, comparisons and
    arithmetic. Anything else raises :class:`_Unevaluable`.
    """
    if isinstance(condition, dict):
        condition = condition.get("@value")
    if isinstance(condition, bool):
        return condition
    if not isinstance(condition, str):
        raise _Unevaluable
    value = _condition_value(_condition_tree(condition), scope)
    if not isinstance(value, bool):
        raise _Unevaluable
    return value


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
    *,
    regroup: bool = True,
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
    return _regroup_parameters(params) if regroup else params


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


def _flag(node: dict[str, Any], name: str) -> bool:
    value = _prop(node, name)
    if isinstance(value, dict):
        value = value.get("@value")
    return value is True or str(value).strip().lower() == "true"


_FLATTEN_HINT = (
    "Flatten the sequence first (python -m bog_builder.cdl.flatten on "
    "modelica-json -o json output, see docs/making-cdl.md) and import the "
    "flattened CDL-JSON."
)


def _shown(names: list[str]) -> str:
    return ", ".join(names[:5]) + (", ..." if len(names) > 5 else "")


def _root_block(cxf: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """The block a CXF document describes, and the nodes of its graph."""
    graph = cxf.get("@graph")
    if not isinstance(graph, list):
        raise CxfImportError(
            "CXF document has no @graph array (modelica-json writes one for each block; "
            "a package file has none)"
        )
    graph = [node for node in graph if isinstance(node, dict)]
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
    return roots[0], graph


class _CxfDirectory:
    """The directory modelica-json wrote: one ``.jsonld`` for each class.

    A class is at the path of its name (``A.B.C`` in ``A/B/C.jsonld``) and the
    constants of a package in ``A/B/C/package.jsonld``.
    """

    def __init__(self, root: Path) -> None:
        self.root = root
        self._documents: dict[Path, dict[str, Any] | None] = {}
        self._constants: dict[str, dict[str, Any] | None] = {}

    def path_of(self, name: str, *, package: bool = False) -> Path | None:
        """File of class ``name`` (or of the constants of package ``name``).

        ``None`` when ``name`` is not a dotted name: it becomes a path, so it
        must be made of identifiers only.
        """
        if not re.fullmatch(r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*", name):
            return None
        path = self.root.joinpath(*name.split("."))
        return path / "package.jsonld" if package else path.with_name(path.name + ".jsonld")

    def _document(self, name: str, *, package: bool = False) -> dict[str, Any] | None:
        path = self.path_of(name, package=package)
        if path is None:
            return None
        if path not in self._documents:
            document = None
            if path.is_file():
                try:
                    document = json.loads(path.read_text(encoding="utf-8"))
                except (OSError, ValueError) as exc:
                    raise CxfImportError(f"cannot read {path}: {exc}") from exc
            self._documents[path] = document if isinstance(document, dict) else None
        return self._documents[path]

    def qualify(self, cdl_class: str, within: str) -> str:
        """Full name of a class written relative to a package enclosing ``within``."""
        for candidate in _enclosing_candidates(cdl_class, within):
            if self._document(candidate) is not None:
                return candidate
        return cdl_class

    def composite(self, cdl_class: str) -> CxfSequence | None:
        """The sequence ``cdl_class`` is made of, or ``None`` for any other class."""
        document = self._document(cdl_class)
        if document is None or not isinstance(document.get("@graph"), list):
            return None
        try:
            root, _ = _root_block(document)
        except CxfImportError:
            return None
        if _s231_local(str(root.get("@type", ""))) != "Block":
            return None
        return _sequence(document, self)

    def interface(self, cdl_class: str) -> tuple[frozenset[str], frozenset[str]] | None:
        """Input and output names of ``cdl_class``, from its definition file."""
        document = self._document(cdl_class)
        if document is None or not isinstance(document.get("@graph"), list):
            return None
        try:
            root, graph = _root_block(document)
        except CxfImportError:
            return None
        by_id = {str(node["@id"]): node for node in graph if "@id" in node}

        def names(key: str) -> frozenset[str]:
            return frozenset(
                _port_name(str(_prop(by_id.get(pid, {}), "label") or ""), pid)
                for pid in _ref_ids(_prop(root, key))
            )

        return names("hasInput"), names("hasOutput")

    def _package_constants(self, package: str) -> dict[str, Any] | None:
        if package not in self._constants:
            found: dict[str, Any] | None = None
            for document in (self._document(package, package=True), self._document(package)):
                graph = document.get("@graph") if document else None
                if not isinstance(graph, list):
                    continue
                by_id = {str(n["@id"]): n for n in graph if isinstance(n, dict) and "@id" in n}
                listed = [
                    cid
                    for node in by_id.values()
                    for cid in _ref_ids(_prop(node, "hasConstant"))
                    if cid in by_id
                ]
                if listed:
                    found = {
                        _port_name(str(_prop(by_id[cid], "label") or ""), cid): _param_value(
                            by_id[cid]
                        )
                        for cid in listed
                    }
                    break
            self._constants[package] = found
        return self._constants[package]

    def constant(self, name: str, within: str) -> Any:
        """Value of constant ``name`` (``Package.constant``), or ``None``."""
        package, _, constant = name.rpartition(".")
        for candidate in _enclosing_candidates(package, within):
            constants = self._package_constants(candidate)
            if constants is not None and constants.get(constant) is not None:
                return constants[constant]
        return None

    def literal(self, name: str, within: str) -> str:
        """Full name of enumeration literal ``name``; ``name`` when its type is not here."""
        enumeration, _, literal = name.rpartition(".")
        for candidate in _enclosing_candidates(enumeration, within):
            graph = (self._document(candidate) or {}).get("@graph")
            if isinstance(graph, list) and any(
                isinstance(node, dict)
                and _s231_local(str(node.get("@type", ""))) == "EnumerationType"
                for node in graph
            ):
                return f"{candidate}.{literal}"
        return name


def _directory_of(path: Path, cdl_class: str) -> Path | None:
    """The directory ``path`` was written under, when it is at the path of its class."""
    parts = cdl_class.split(".") if cdl_class else []
    resolved = path.resolve()
    if (
        not parts
        or resolved.stem != parts[-1]
        or len(resolved.parents) < len(parts)
        or [p.name for p in reversed(resolved.parents[: len(parts) - 1])] != parts[:-1]
    ):
        return None
    return resolved.parents[len(parts) - 1]


@dataclass(frozen=True)
class CxfBlock:
    """One block instance of a CXF sequence (a ``containsBlock`` entry)."""

    node_id: str
    cdl_class: str
    node: dict[str, Any]

    @property
    def name(self) -> str:
        """Instance name as written in the file (the last part of ``node_id``)."""
        return self.node_id.rsplit(".", 1)[-1]


@dataclass(frozen=True)
class CxfSequence:
    """One CXF file as read: the block it describes and the blocks inside it."""

    root: dict[str, Any]
    graph: list[dict[str, Any]]
    by_id: dict[str, dict[str, Any]]
    blocks: tuple[CxfBlock, ...]
    directory: _CxfDirectory | None = None

    @property
    def root_id(self) -> str:
        return str(self.root["@id"])

    @property
    def name(self) -> str:
        return str(_prop(self.root, "label") or _parse_identifier(self.root_id))

    @property
    def cdl_class(self) -> str:
        """Modelica class of the block the file describes ('' when the id is not a class)."""
        return _cdl_class_from_type(self.root_id) or ""

    def members(self, block: CxfBlock) -> list[tuple[str, dict[str, Any] | None]]:
        """Ports and parameter assignments of ``block``: ``(node id, node or None)``."""
        return [(mid, self.by_id.get(mid)) for mid in _ref_ids(_prop(block.node, "hasInstance"))]

    def interface(self, block: CxfBlock) -> tuple[frozenset[str], frozenset[str]] | None:
        """Input and output names of the class of ``block``, from its definition file.

        ``None`` when the file was read without its directory, or the directory
        has no file for the class.
        """
        return self.directory.interface(block.cdl_class) if self.directory else None

    def connections(self) -> list[tuple[str, str]]:
        """Every ``isConnectedTo`` pair as written: ``(node id, connected node id)``."""
        return [
            (str(node["@id"]), target)
            for node in self.graph
            if node.get("@id")
            for target in _ref_ids(_prop(node, "isConnectedTo"))
        ]


def _sequence(document: dict[str, Any], directory: _CxfDirectory | None) -> CxfSequence:
    root, graph = _root_block(document)
    by_id = {str(node["@id"]): node for node in graph if "@id" in node}
    root_id = str(root["@id"])
    blocks: list[CxfBlock] = []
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
        cdl_class = _qualify_class(cdl_class, root_id)
        if directory is not None and not cdl_class.startswith(_CDL_PACKAGE):
            cdl_class = directory.qualify(cdl_class, _cdl_class_from_type(root_id) or "")
        blocks.append(CxfBlock(link_id, cdl_class, node))
    return CxfSequence(
        root=root, graph=graph, by_id=by_id, blocks=tuple(blocks), directory=directory
    )


def read_cxf(
    cxf: dict[str, Any] | str | os.PathLike[str],
    *,
    cxf_dir: str | os.PathLike[str] | None = None,
) -> CxfSequence:
    """Read one CXF JSON-LD document, or the ``.jsonld`` file at a path.

    This is the only place the importer and the parity listing
    (:mod:`bog_builder.cdl.cxf_graph`) find the block a file describes, the
    blocks inside it and the class of each one.

    ``cxf_dir`` is the directory modelica-json wrote the file to (the one that
    holds ``Buildings/...``). For a file path it defaults to the directory the
    file is in, when the file is at the path of its class.
    """
    path: Path | None = None
    if not isinstance(cxf, dict):
        path = Path(cxf)
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise CxfImportError(f"cannot read {path}: {exc}") from exc
        if not isinstance(payload, dict):
            raise CxfImportError(f"{path} is not a JSON object")
        cxf = payload
    root, _ = _root_block(cxf)
    directory = Path(cxf_dir) if cxf_dir is not None else None
    if directory is None and path is not None:
        directory = _directory_of(path, _cdl_class_from_type(str(root["@id"])) or "")
    if directory is not None and not directory.is_dir():
        raise CxfImportError(f"cxf_dir {directory} is not a directory")
    return _sequence(cxf, _CxfDirectory(directory) if directory is not None else None)


def _conditional_components(sequence: CxfSequence, scope: _Scope, path: str) -> set[str]:
    """Blocks and connectors declared with ``if`` whose condition is false.

    CXF lists a conditional component whether or not its condition holds, so
    the condition is evaluated from the block's parameters. A condition that
    cannot be evaluated stops the import: importing both branches would add
    blocks and connections that the sequence may not have.
    """
    absent: set[str] = set()
    unevaluated: list[str] = []
    missing: list[str] = []
    for key in ("containsBlock", "hasInput", "hasOutput"):
        for link_id in _ref_ids(_prop(sequence.root, key)):
            node = sequence.by_id.get(link_id)
            if node is None or _is_assert(node) or not _flag(node, "isConditionalComponent"):
                continue
            condition = _prop(node, "conditionalExpression")
            try:
                if not _condition_holds(condition, scope):
                    absent.add(link_id)
            except _Unevaluable as exc:
                label = path + _port_name(str(_prop(node, "label") or ""), link_id)
                unevaluated.append(f"{label} (if {condition})" if condition else label)
                missing.extend(name for name in exc.missing if name not in missing)
    if unevaluated:
        message = (
            f"{len(unevaluated)} conditional component(s) cannot be evaluated from CXF: "
            f"{_shown(unevaluated)}. "
        )
        if missing:
            message += (
                f"No value for: {', '.join(missing)}. Give each one a value with "
                "parameters={...} (pybog convert --param NAME=VALUE)."
            )
        else:
            message += (
                "The condition is not an expression over the block's parameters. "
                + _FLATTEN_HINT
            )
        raise CxfImportError(message)
    return absent


def _array_element_name(base: str, index: int) -> str:
    """CDL-JSON name for one element of an array (``gai[1]`` → ``gai1``)."""
    return _local_name(f"{base}[{index}]")


def _evaluate_array_extent(
    node: dict[str, Any],
    scope: dict[str, Any],
    *,
    path: str,
    link_id: str,
) -> int:
    """Positive length of a one-dimensional array from CXF ``sizeOfDimensions``."""
    label = str(_prop(node, "label") or _parse_identifier(link_id))
    raw = _prop(node, "sizeOfDimensions")
    if raw is None:
        bracket = re.search(r"\[([^\]]+)\]", label)
        if not bracket:
            raise CxfImportError(
                f"{path}{label}: array has no S231P:sizeOfDimensions and no bound in the label."
            )
        raw = f"({bracket.group(1)})"
    text = str(raw).strip()
    if text.startswith("(") and text.endswith(")"):
        text = text[1:-1].strip()
    parts = [part.strip() for part in text.split(",") if part.strip()]
    if len(parts) != 1:
        raise CxfImportError(
            f"{path}{_local_name(label)}: only one-dimensional arrays are expanded from CXF "
            f"(sizeOfDimensions={raw!r})."
        )
    size = _resolve_value(parts[0], scope)
    if isinstance(size, str):
        try:
            size = _number(ast.parse(size, mode="eval").body, scope)
        except (SyntaxError, ValueError, _NotArithmetic, KeyError):
            raise CxfImportError(
                f"{path}{_local_name(label)}: array size {parts[0]!r} is not a known positive integer."
            ) from None
    if not isinstance(size, int) or isinstance(size, bool) or size < 1:
        raise CxfImportError(
            f"{path}{_local_name(label)}: array size must be a positive integer, not {size!r}."
        )
    return size


def _array_sizes(
    sequence: CxfSequence, absent: set[str], scope: _Scope, path: str
) -> dict[str, int]:
    """Map each array component's base name to its expanded element count."""
    sizes: dict[str, int] = {}
    root_id = sequence.root_id
    for key in ("containsBlock", "hasInput", "hasOutput"):
        for link_id in _ref_ids(_prop(sequence.root, key)):
            node = sequence.by_id.get(link_id)
            if node is None or link_id in absent or _is_assert(node):
                continue
            if not _flag(node, "isArray"):
                continue
            rel = _relative_path(link_id, root_id) or _parse_identifier(link_id)
            base = _local_name(str(_prop(node, "label") or rel))
            try:
                size = _evaluate_array_extent(node, scope, path=path, link_id=link_id)
            except CxfImportError as exc:
                raise CxfImportError(f"{exc} {_FLATTEN_HINT}") from None
            if base in sizes and sizes[base] != size:
                raise CxfImportError(
                    f"{path}{base}: conflicting array sizes in CXF ({sizes[base]} and {size})."
                )
            sizes[base] = size
    return sizes


def _block_parameters_for_element(
    node: dict[str, Any],
    by_id: dict[str, dict[str, Any]],
    scope: dict[str, Any],
    element: int | None,
    *,
    regroup: bool,
) -> dict[str, Any]:
    params = _block_parameters(node, by_id, scope, regroup=regroup)
    if element is None:
        return params
    out: dict[str, Any] = {}
    for key, val in params.items():
        if isinstance(val, list):
            if len(val) == 1:
                out[key] = val[0]
            elif len(val) >= element:
                out[key] = val[element - 1]
            else:
                raise CxfImportError(
                    f"array element {element} needs a value for {key!r}, "
                    f"but CXF gives {len(val)} value(s)."
                )
        else:
            out[key] = val
    return out


def _expand_endpoint(endpoint: str, arr_sizes: dict[str, int], known: set[str]) -> list[str]:
    """Scalar endpoints of ``endpoint``, mirroring :mod:`flatten` array expansion."""
    segs = endpoint.split(".")
    cands = [""]
    for j, seg in enumerate(segs):
        nxt: list[str] = []
        for prefix in cands:
            full = prefix + seg
            head = seg.split("[", 1)[0]
            base = _local_name(head)
            if j < len(segs) - 1 and "[" not in seg and full not in known and arr_sizes.get(base):
                nxt.extend(_array_element_name(base, i) for i in range(1, arr_sizes[base] + 1))
            else:
                nxt.append(full)
        cands = [c + "." for c in nxt] if j < len(segs) - 1 else nxt
    out: list[str] = []
    for cand in cands:
        leaf = cand.rsplit(".", 1)[-1]
        leaf_base = _local_name(leaf.split("[", 1)[0])
        if "[" not in leaf and leaf_base in arr_sizes and "." not in cand:
            out.extend(_array_element_name(leaf_base, i) for i in range(1, arr_sizes[leaf_base] + 1))
        else:
            out.append(cand)
    return out or [endpoint]


def _expand_connection_pairs(
    a: str, b: str, arr_sizes: dict[str, int], known: set[str]
) -> list[tuple[str, str]]:
    ea = _expand_endpoint(a, arr_sizes, known)
    eb = _expand_endpoint(b, arr_sizes, known)
    if len(ea) == len(eb):
        return list(zip(ea, eb, strict=True))
    # Scalar source fans out onto every array sink (``connect(u, gai.u)``).
    if len(ea) == 1:
        return [(ea[0], y) for y in eb]
    # Array → bare interface: only when that connector is a declared array of
    # the same extent. Inventing ``yGai1`` for a scalar ``yGai`` breaks export.
    if len(eb) == 1 and "." not in eb[0]:
        base = _local_name(eb[0])
        if arr_sizes.get(base) == len(ea):
            return [(x, _array_element_name(base, i)) for i, x in enumerate(ea, 1)]
        raise CxfImportError(
            f"array connection size mismatch from CXF: {a} ({len(ea)} endpoint(s)) "
            f"to scalar connector {b!r} (declare {b} as an array of size {len(ea)}, "
            f"or connect element-wise). {_FLATTEN_HINT}"
        )
    if len(eb) == 1:
        raise CxfImportError(
            f"array connection size mismatch from CXF: {a} ({len(ea)} endpoint(s)) "
            f"to scalar endpoint {b!r}."
        )
    raise CxfImportError(
        f"array connection size mismatch from CXF: {a} ({len(ea)} endpoint(s)) "
        f"to {b} ({len(eb)} endpoint(s))."
    )


def _port_role(
    member_id: str, interface: tuple[frozenset[str], frozenset[str]] | None
) -> str | None:
    """Direction of a port from the class definition, when the directory has it."""
    if interface is None:
        return None
    inputs, outputs = interface
    name = unquote(member_id.rsplit(".", 1)[-1])
    for candidate in (_parse_identifier(member_id), re.sub(r"\[.*\]", "", name)):
        if candidate in inputs:
            return "input"
        if candidate in outputs:
            return "output"
    return None


def _sequence_document(
    sequence: CxfSequence,
    parameters: dict[str, Any] | None,
    *,
    enclosing: tuple[str, ...] = (),
    path: str = "",
) -> tuple[dict[str, Any], set[str]]:
    """CDL-JSON document of one sequence, and the names of its absent connectors.

    ``enclosing`` lists the classes this sequence is being expanded inside of,
    and ``path`` the instance path to it; both are empty for the sequence the
    caller asked for.
    """
    root, root_id, by_id = sequence.root, sequence.root_id, sequence.by_id
    directory, within = sequence.directory, sequence.cdl_class

    def constant(name: str) -> Any:
        return directory.constant(name, within) if directory else None

    def literal(name: str) -> str:
        return directory.literal(name, within) if directory else name

    scope = _parameter_scope(
        root, by_id, parameters, constant=constant, literal=literal, check_names=not enclosing
    )
    scope.path = path
    absent = _conditional_components(sequence, scope, path)
    arr_sizes = _array_sizes(sequence, absent, scope, path)

    connection_role: dict[str, str] = {}
    connector_labels: dict[str, str] = {}
    dropped_connectors: set[str] = set()
    dropped_blocks: list[str] = []
    block_nodes: list[tuple[str, dict[str, Any], str, str, int | None]] = []

    def _collect_dropped_connectors(node: dict[str, Any], block_link_id: str) -> None:
        dropped_connectors.add(block_link_id)
        dropped_blocks.append(block_link_id + ".")
        for key in ("hasInstance", "hasInput", "hasOutput", "hasParameter"):
            for cid in _ref_ids(_prop(node, key)):
                dropped_connectors.add(cid)

    def is_dropped(node_id: str) -> bool:
        return node_id in dropped_connectors or node_id.startswith(tuple(dropped_blocks))

    def register_block(link_id: str, node: dict[str, Any], cdl_class: str) -> None:
        if _is_assert(node) or link_id in absent:
            _collect_dropped_connectors(node, link_id)
            return
        rel = _relative_path(link_id, root_id) or _parse_identifier(link_id)
        exported_id = _local_name(str(_prop(node, "label") or rel))
        interface = directory.interface(cdl_class) if directory else None

        schema_inputs = {_parse_identifier(pid) for pid in _ref_ids(_prop(node, "hasInput"))}
        schema_outputs = {_parse_identifier(pid) for pid in _ref_ids(_prop(node, "hasOutput"))}
        schema_params = {_parse_identifier(pid) for pid in _ref_ids(_prop(node, "hasParameter"))}

        for inst_id in _ref_ids(_prop(node, "hasInstance")):
            ident = _parse_identifier(inst_id)
            label = _prop(by_id.get(inst_id, {}), "label")
            _register_connector_endpoint(
                inst_id, root_id, connector_labels, block_id=exported_id, port_label=str(label or ident)
            )
            if ident in schema_inputs:
                connection_role[inst_id] = "input"
            elif ident in schema_outputs:
                connection_role[inst_id] = "output"
            elif ident in schema_params:
                connection_role[inst_id] = "parameter"
            else:
                role = _port_role(inst_id, interface) or _infer_port_role(ident)
                if role in ("input", "output"):
                    connection_role[inst_id] = role

        for inst_id in _ref_ids(_prop(node, "hasInput")):
            connection_role[inst_id] = "input"
            ident = _parse_identifier(inst_id)
            label = str(_prop(by_id.get(inst_id, {}), "label") or ident)
            _register_connector_endpoint(
                inst_id, root_id, connector_labels, block_id=exported_id, port_label=label
            )
        for inst_id in _ref_ids(_prop(node, "hasOutput")):
            connection_role[inst_id] = "output"
            ident = _parse_identifier(inst_id)
            label = str(_prop(by_id.get(inst_id, {}), "label") or ident)
            _register_connector_endpoint(
                inst_id, root_id, connector_labels, block_id=exported_id, port_label=label
            )
        for inst_id in _ref_ids(_prop(node, "hasParameter")):
            connection_role[inst_id] = "parameter"

    for block in sequence.blocks:
        rel = _relative_path(block.node_id, root_id) or block.name
        base = _local_name(str(_prop(block.node, "label") or rel))
        register_block(block.node_id, block.node, block.cdl_class)
        if _flag(block.node, "isArray") and block.node_id not in absent:
            for index in range(1, arr_sizes[base] + 1):
                block_nodes.append(
                    (block.node_id, block.node, block.cdl_class, _array_element_name(base, index), index)
                )
        elif block.node_id not in absent and not _is_assert(block.node):
            block_nodes.append((block.node_id, block.node, block.cdl_class, base, None))

    inputs: list[dict[str, Any]] = []
    outputs: list[dict[str, Any]] = []
    absent_connectors: set[str] = set()
    for link_id in _ref_ids(_prop(root, "hasInput")):
        node = by_id.get(link_id, {})
        label = str(_prop(node, "label") or "")
        iname = _port_name(label, link_id)
        if link_id in absent:
            dropped_connectors.add(link_id)
            absent_connectors.add(iname)
            continue
        kind = _io_kind(node)
        connection_role[link_id] = "interface_in"
        base = _local_name(iname)
        if _flag(node, "isArray"):
            names = [_array_element_name(base, i) for i in range(1, arr_sizes[base] + 1)]
            connector_labels[link_id] = names[0] if len(names) == 1 else base
            for element_name in names:
                entry: dict[str, Any] = {"name": element_name, "type": kind}
                default = _default_value(node, kind=kind)
                if default is not None:
                    entry["default"] = default
                inputs.append(entry)
        else:
            connector_labels[link_id] = iname
            entry = {"name": iname, "type": kind}
            default = _default_value(node, kind=kind)
            if default is not None:
                entry["default"] = default
            inputs.append(entry)
    for link_id in _ref_ids(_prop(root, "hasOutput")):
        node = by_id.get(link_id, {})
        label = str(_prop(node, "label") or "")
        oname = _port_name(label, link_id)
        if link_id in absent:
            dropped_connectors.add(link_id)
            absent_connectors.add(oname)
            continue
        connection_role[link_id] = "interface_out"
        base = _local_name(oname)
        if _flag(node, "isArray"):
            names = [_array_element_name(base, i) for i in range(1, arr_sizes[base] + 1)]
            connector_labels[link_id] = names[0] if len(names) == 1 else base
            for element_name in names:
                outputs.append({"name": element_name, "type": _io_kind(node)})
        else:
            connector_labels[link_id] = oname
            outputs.append({"name": oname, "type": _io_kind(node)})

    blocks_out: list[dict[str, Any]] = []
    composites: dict[str, CxfSequence] = {}
    for _link_id, node, cdl_class, block_id, element in block_nodes:
        composite = None
        # As in the flattener, every class outside the CDL package is a sequence to expand.
        if directory is not None and not cdl_class.startswith(_CDL_PACKAGE):
            composite = directory.composite(cdl_class)
            if composite is not None:
                if cdl_class in (*enclosing, within):
                    raise CxfImportError(f"Block {path + block_id!r}: {cdl_class} contains itself")
                composites[block_id] = composite
            elif lookup_cdl_mapping(cdl_class) is None:
                where = directory.path_of(cdl_class)
                if where is None or not where.is_file():
                    raise CxfImportError(
                        f"Block {path + block_id!r} is an instance of {cdl_class}, which is "
                        "not an elementary CDL block, and "
                        + (f"{where} does not exist. " if where else "its name is not a class name. ")
                        + "Write the class to the same directory with modelica-json -o cxf, "
                        "or f" + _FLATTEN_HINT[1:]
                    )
        blocks_out.append(
            {
                "id": block_id,
                "class": cdl_class,
                # ``k_1``, ``k_2`` are one vector for an elementary block, but
                # separate parameters of a sequence.
                "parameters": _block_parameters_for_element(
                    node, by_id, scope, element, regroup=composite is None
                ),
            }
        )

    elementary = {b["id"]: b["class"] for b in blocks_out if b["class"].startswith(_CDL_PACKAGE)}
    for name in parameters or {}:
        first, _, rest = name.partition(".")
        if rest and first in elementary:
            raise CxfImportError(
                f"parameters: {path + name!r} names a parameter of {path}{first}, an elementary block "
                f"({elementary[first]}). Its values come from the parameters of the sequence; "
                "set those instead."
            )

    connections: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()

    def add_connection(src: str, dst: str) -> None:
        key = (src, dst)
        if key in seen:
            return
        seen.add(key)
        connections.append({"from": src, "to": dst})

    known_endpoints = {inst_id for _, _, _, inst_id, _ in block_nodes}

    for node_id_str, tgt_id in sequence.connections():
        if is_dropped(node_id_str) or is_dropped(tgt_id):
            continue
        src_role = connection_role.get(node_id_str)
        tgt_role = connection_role.get(tgt_id)
        if src_role == "parameter" or tgt_role == "parameter":
            continue
        src_ep = _endpoint_path(node_id_str, root_id, connector_labels)
        tgt_ep = _endpoint_path(tgt_id, root_id, connector_labels)
        pairs = (
            _expand_connection_pairs(src_ep, tgt_ep, arr_sizes, known_endpoints)
            if arr_sizes
            else [(src_ep, tgt_ep)]
        )
        for left, right in pairs:
            _orient_and_connect(
                src_role=src_role,
                src_ep=left,
                tgt_role=tgt_role,
                tgt_ep=right,
                add_connection=add_connection,
            )

    if composites:
        blocks_out, connections = _expand_composites(
            blocks_out,
            connections,
            composites,
            parameters or {},
            scope,
            enclosing=(*enclosing, within),
            path=path,
        )
    for block in blocks_out:
        block["parameters"] = {k: _plain(v) for k, v in block["parameters"].items()}

    blocks_out.sort(key=lambda b: b["id"])
    inputs.sort(key=lambda x: x["name"])
    outputs.sort(key=lambda x: x["name"])
    connections.sort(key=lambda c: (c["from"], c["to"]))

    document = {
        "name": sequence.name,
        "inputs": inputs,
        "outputs": outputs,
        "blocks": blocks_out,
        "connections": connections,
    }
    return document, absent_connectors


def _check_inner_name(name: str, rest: str, composite: CxfSequence, instance: str) -> None:
    """Refuse ``instance.rest`` when the class of the instance has nothing named so."""
    head, _, deeper = rest.partition(".")
    if deeper:
        known = sorted(block.name for block in composite.blocks)
        kind = "an instance"
    else:
        known = sorted(
            _port_name(str(_prop(composite.by_id.get(pid, {}), "label") or ""), pid)
            for pid in _ref_ids(_prop(composite.root, "hasParameter"))
        )
        kind = "a parameter"
    if head not in known:
        raise CxfImportError(
            f"parameters: {name!r}: {head!r} is not {kind} of {instance} "
            f"({composite.cdl_class}; it has: {', '.join(known) or 'none'})"
        )


def _expand_composites(
    blocks: list[dict[str, Any]],
    connections: list[dict[str, str]],
    composites: dict[str, CxfSequence],
    parameters: dict[str, Any],
    scope: _Scope,
    *,
    enclosing: tuple[str, ...],
    path: str,
) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """Replace each instance of another sequence by that sequence's blocks.

    ``composites`` maps the id of such an instance to the sequence. The blocks
    of instance ``x`` are named ``x__<block>``, as the flattener names them. A
    connector of the instance (``x.u``) is not a block port: what drives it
    outside is connected to what it drives inside.

    ``parameters`` are the caller's values: ``x.name`` sets parameter ``name``
    of instance ``x``, and any other dotted name is a constant of another class.
    ``scope`` is that of the sequence the blocks are in.
    """
    expanded: list[dict[str, Any]] = []
    wires = list(connections)
    connectors: dict[str, str] = {}
    absent: set[str] = set()
    instance_ids = {block["id"] for block in blocks}
    for block in blocks:
        cdl_class, block_id = block["class"], block["id"]
        composite = composites.get(block_id)
        if composite is None:
            expanded.append(block)
            continue
        given = {name: _unresolved(value, scope) for name, value in block["parameters"].items()}
        for name, value in parameters.items():
            first, _, rest = name.partition(".")
            if first == block_id and rest:
                _check_inner_name(name, rest, composite, f"{path}{block_id}")
                given[rest] = value
            elif rest and first not in instance_ids:
                given[name] = value
        inner, inner_absent = _sequence_document(
            composite, given, enclosing=enclosing, path=f"{path}{block_id}."
        )

        def outer(endpoint: str, block_id: str = block_id) -> str:
            # ``u`` is a connector of the instance; ``blk.y`` a port of a block in it.
            return f"{block_id}__{endpoint}" if "." in endpoint else f"{block_id}.{endpoint}"

        expanded.extend({**b, "id": f"{block_id}__{b['id']}"} for b in inner["blocks"])
        wires.extend({"from": outer(c["from"]), "to": outer(c["to"])} for c in inner["connections"])
        for connector in inner["inputs"] + inner["outputs"]:
            connectors[f"{block_id}.{connector['name']}"] = cdl_class
        absent.update(f"{block_id}.{name}" for name in inner_absent)

    drivers: dict[str, str] = {}
    for wire in wires:
        target = wire["to"]
        if target in connectors and drivers.setdefault(target, wire["from"]) != wire["from"]:
            raise CxfImportError(
                f"Multiple drivers for {path}{target}: "
                f"{path}{drivers[target]} and {path}{wire['from']}"
            )
    resolved: dict[tuple[str, str], dict[str, str]] = {}
    for wire in wires:
        source, target = wire["from"], wire["to"]
        if target in connectors or target in absent:
            continue
        passed: list[str] = []
        while source in connectors:
            if source in passed:
                raise CxfImportError(f"{path}{source} is connected to itself")
            passed.append(source)
            if source not in drivers:
                raise CxfImportError(
                    f"{path}{target} is connected to {path}{source}, a connector of "
                    f"{connectors[source]} that nothing drives"
                )
            source = drivers[source]
        if source in absent:
            continue  # a connector whose condition is false takes its connections with it
        resolved.setdefault((source, target), {"from": source, "to": target})
    return expanded, list(resolved.values())


def cxf_to_cdl_document(
    cxf: dict[str, Any] | str | os.PathLike[str],
    *,
    parameters: dict[str, Any] | None = None,
    cxf_dir: str | os.PathLike[str] | None = None,
) -> dict[str, Any]:
    """Convert a CXF JSON-LD document to PyBog CDL-JSON.

    ``cxf`` is the document, or the path of the ``.jsonld`` file to read.

    ``parameters`` gives values for parameters of the enclosing block, by name,
    replacing their defaults. Use it for a parameter that has no default, and
    with a dotted name for a constant defined in another class, for example
    ``{"Buildings.Controls.OBC.ASHRAE.G36.Types.FreezeProtectionStages.stage0": 0}``.

    ``cxf_dir`` is the directory modelica-json wrote the file to (the one that
    holds ``Buildings/...``). With it, an instance of another sequence is
    expanded from that sequence's file and a constant of another class is read
    from its package file. For a file path it defaults to the directory the
    file is in, when the file is at the path of its class.
    """
    sequence = read_cxf(cxf, cxf_dir=cxf_dir)
    document, _ = _sequence_document(sequence, parameters)
    return document


def import_cxf(
    cxf: dict[str, Any] | str | os.PathLike[str],
    *,
    parameters: dict[str, Any] | None = None,
    cxf_dir: str | os.PathLike[str] | None = None,
    **import_kwargs: Any,
):
    """Build a :class:`BogFolderBuilder` from CXF JSON-LD (via CDL-JSON).

    ``parameters`` and ``cxf_dir`` are passed to :func:`cxf_to_cdl_document`;
    the other keyword arguments go to :func:`bog_builder.cdl.import_cdl_json`.
    """
    document = cxf_to_cdl_document(cxf, parameters=parameters, cxf_dir=cxf_dir)
    return import_cdl_json(document, **import_kwargs)
