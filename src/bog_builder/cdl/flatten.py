"""Flatten official CDL classes (modelica-json output) into PyBog CDL-JSON.

`modelica-json <https://github.com/lbl-srg/modelica-json>`_ translates
Modelica/CDL packages to JSON (``-o json``). :class:`Flattener` loads that
output and turns one composite class into the flat document that
:func:`bog_builder.cdl.import_cdl_json` reads::

    {"name", "inputs", "outputs", "blocks": [{"id", "class", "parameters"}],
     "connections": [{"from", "to"}]}

It evaluates parameters (from the instantiating modification, else the
declared default), removes conditional instances whose condition is false,
expands array instances and array ports, descends into composite blocks, and
resolves connector nets down to elementary CDL blocks. ``Utilities.Assert``
instances are dropped (they have no outputs).

Expressions are evaluated with a restricted ``eval`` (no builtins beyond
``range``/``int``/``len``, no dunder names) over a small table of Modelica
functions. Only feed it modelica-json output of a library you trust, such as
the Modelica Buildings Library.

Command line::

    python -m bog_builder.cdl.flatten MODELICA_JSON_DIR CLASS [-o OUT.json]
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

CDL = "Buildings.Controls.OBC.CDL."
_PRIMITIVES = ("Real", "Integer", "Boolean", "String")
_CONSTS = {
    "Buildings.Controls.OBC.CDL.Constants.eps": 1e-15,
    "Buildings.Controls.OBC.CDL.Constants.small": 1e-60,
    "Buildings.Controls.OBC.CDL.Constants.inf": 1e60,
    "CDL.Constants.eps": 1e-15,
    "CDL.Constants.small": 1e-60,
    "CDL.Constants.inf": 1e60,
    "Constants.eps": 1e-15,
    "Constants.small": 1e-60,
    "Constants.inf": 1e60,
}
#: Value used for a parameter that has no binding anywhere (recorded in ``placeholders``).
PLACEHOLDER = {"Real": 1.0, "Integer": 1, "Boolean": False, "String": ""}
IO_IN = {
    CDL + "Interfaces.RealInput": "real",
    CDL + "Interfaces.BooleanInput": "boolean",
    CDL + "Interfaces.IntegerInput": "integer",
}
IO_OUT = {
    CDL + "Interfaces.RealOutput": "real",
    CDL + "Interfaces.BooleanOutput": "boolean",
    CDL + "Interfaces.IntegerOutput": "integer",
}
# Include ``:`` so a second pass does not rematch inside ``'ENUM:Type.Value'``
# (array-instance modifiers re-render bindings; see GitHub #89).
_DOTTED = re.compile(r"(?<![\w.:'\"])((?:[A-Za-z_]\w*\.)+[A-Za-z_]\w*)(?![\w(])")
_SAFE_BUILTINS = {"range": range, "int": int, "len": len}


class Unresolved(Exception):
    """The class cannot be flattened (missing class, unevaluable expression, ...)."""


class ModelicaArray(list):
    """1-based Modelica array."""

    def __getitem__(self, k):
        if isinstance(k, tuple):
            if isinstance(k[0], slice):
                rest = k[1:] if len(k) > 2 else k[1]
                return ModelicaArray(x[rest] for x in self)
            row = self[k[0]]
            return row[k[1:] if len(k) > 2 else k[1]]
        if isinstance(k, slice):
            return ModelicaArray(list.__getitem__(self, slice(None)))
        return list.__getitem__(self, int(k) - 1)

    # Modelica arithmetic: element-wise for arrays of the same size, scalars
    # scale every element. (A Python list would concatenate or repeat instead.)
    def _zip(self, other, op):
        if isinstance(other, list):
            if len(other) != len(self):
                raise TypeError(f"array sizes differ: {len(self)} and {len(other)}")
            return ModelicaArray(op(a, b) for a, b in zip(self, other, strict=True))
        raise TypeError("array plus scalar is not Modelica (use .+)")

    def __add__(self, other):
        return self._zip(other, lambda a, b: a + b)

    def __radd__(self, other):
        return self._zip(other, lambda a, b: b + a)

    def __sub__(self, other):
        return self._zip(other, lambda a, b: a - b)

    def __rsub__(self, other):
        return self._zip(other, lambda a, b: b - a)

    def __mul__(self, other):
        if isinstance(other, list):
            raise TypeError("array product is not supported")
        return ModelicaArray(a * other for a in self)

    def __rmul__(self, other):
        return self.__mul__(other)

    def __truediv__(self, other):
        if isinstance(other, list):
            raise TypeError("array division is not supported")
        return ModelicaArray(a / other for a in self)

    def __neg__(self):
        return ModelicaArray(-a for a in self)


def _arr(*xs):
    return ModelicaArray(xs)


def _step_range(lo: int, step: int, hi: int) -> ModelicaArray:
    if step == 0:
        raise ValueError("zero step in for-loop range")
    out: list[int] = []
    if step > 0:
        value = lo
        while value <= hi:
            out.append(value)
            value += step
    else:
        value = lo
        while value >= hi:
            out.append(value)
            value += step
    return ModelicaArray(out)


def _fill(v, *dims):
    if not dims:
        return v
    return ModelicaArray(_fill(v, *dims[1:]) for _ in range(int(dims[0])))


def _size(a, d=None):
    if d is None:
        return ModelicaArray([len(a)])
    x = a
    for _ in range(int(d) - 1):
        x = x[1]
    return len(x)


def _sum(a):
    return sum(_sum(x) if isinstance(x, list) else x for x in a)


FUNCS: dict[str, Any] = {
    "fill": _fill,
    "zeros": lambda *d: _fill(0, *d),
    "ones": lambda *d: _fill(1, *d),
    "size": _size,
    "max": lambda *a: max(a[0]) if len(a) == 1 else max(a),
    "min": lambda *a: min(a[0]) if len(a) == 1 else min(a),
    "sum": _sum,
    "abs": abs,
    "integer": lambda x: int(math.floor(x)),
    "floor": math.floor,
    "ceil": math.ceil,
    "mod": lambda a, b: a - math.floor(a / b) * b,
    "rem": math.fmod,
    "sqrt": math.sqrt,
    "exp": math.exp,
    "log": math.log,
    "sign": lambda x: (x > 0) - (x < 0),
    "product": math.prod,
    "Integer": int,
    "String": str,
    "div": lambda a, b: int(a / b),
    "cat": lambda _d, *xs: ModelicaArray(y for x in xs for y in x),
    "vector": ModelicaArray,
    "transpose": lambda m: ModelicaArray(ModelicaArray(r) for r in zip(*m, strict=True)),
    "_arr": _arr,
    "_step_range": _step_range,
    "_pick": lambda v, j: v[j] if isinstance(v, list) else v,
}


def _wrap(v):
    if isinstance(v, list) and not isinstance(v, ModelicaArray):
        return ModelicaArray(_wrap(x) for x in v)
    return v


def _id(path: str) -> str:
    return path.replace("[", "_").replace("]", "").replace(".", "__")


def _each_names(mod: dict | None) -> set[str]:
    """Sub-modifications marked ``each`` (one value for every array element)."""
    names = set()
    for cm in (mod or {}).get("class_modification") or []:
        emr = cm.get("element_modification_or_replaceable") or {}
        em = emr.get("element_modification")
        if emr.get("each") and em and "name" in em:
            names.add(em["name"])
    return names


def _em_name(cm: dict) -> str | None:
    em = (cm.get("element_modification_or_replaceable") or {}).get("element_modification")
    return em.get("name") if em else None


def _merge_mod(base: dict | None, override: dict) -> dict:
    """``override`` (from an ``extends`` clause) applied on top of ``base``.

    Sub-modifications are merged by name, recursively: an override that only
    changes attributes keeps the inherited binding, and ``each`` belongs to
    whichever modification supplies the binding that wins.
    """
    merged = dict(base or {})
    if override.get("equal"):
        merged["equal"] = True
        merged["expression"] = override.get("expression")
    subs = list(merged.get("class_modification") or [])
    index = {n: i for i, cm in enumerate(subs) if (n := _em_name(cm))}
    for cm in override.get("class_modification") or []:
        name = _em_name(cm)
        if name is None or name not in index:
            subs.append(cm)
            if name:
                index[name] = len(subs) - 1
            continue
        old = subs[index[name]]["element_modification_or_replaceable"]
        new = cm["element_modification_or_replaceable"]
        old_em, new_em = old["element_modification"], new["element_modification"]
        new_mod = new_em.get("modification") or {}
        emr = {
            **old,
            **new,
            "element_modification": {
                **old_em,
                **new_em,
                "modification": _merge_mod(old_em.get("modification"), new_mod),
            },
        }
        if new_mod.get("equal"):
            each = new.get("each")
        elif (old_em.get("modification") or {}).get("equal"):
            each = old.get("each")  # an attribute-only override leaves the binding's prefix
        else:
            each = new.get("each") or old.get("each")
        if each:
            emr["each"] = each
        else:
            emr.pop("each", None)
        subs[index[name]] = {**subs[index[name]], **cm, "element_modification_or_replaceable": emr}
    if subs:
        merged["class_modification"] = subs
    return merged


def _jsonable(p: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in p.items():
        if isinstance(v, str) and v.startswith("ENUM:"):
            out[k] = v[5:]
        elif isinstance(v, list):
            out[k] = json.loads(json.dumps(v, default=str))
        else:
            out[k] = v
    return out


def mod_bindings(mod: dict | None) -> tuple[Any, dict[str, Any]]:
    """Modification -> (binding expression or None, {sub-element: modification})."""
    if not mod:
        return None, {}
    binding = mod.get("expression") if mod.get("equal") else None
    subs = {}
    for cm in mod.get("class_modification") or []:
        em = (cm.get("element_modification_or_replaceable") or {}).get("element_modification")
        if em and "name" in em:
            subs[em["name"]] = em.get("modification")
    return binding, subs


@dataclass
class Flat:
    """Intermediate flattening result."""

    blocks: list[dict[str, Any]] = field(default_factory=list)  # {id, class, parameters}
    #: elementary block id -> {"in": {port: size}, "out": {port: size}}; size 0 = scalar
    ports: dict[str, dict[str, dict[str, int]]] = field(default_factory=dict)
    edges: list[tuple[str, str]] = field(default_factory=list)
    inputs: list[dict[str, str]] = field(default_factory=list)
    outputs: list[dict[str, str]] = field(default_factory=list)
    placeholders: list[str] = field(default_factory=list)
    dropped: list[str] = field(default_factory=list)
    #: connector (interface) path at any level -> size; 0 = scalar
    connectors: dict[str, int] = field(default_factory=dict)
    #: conditional connectors whose condition is false (their connections are removed)
    disabled: set[str] = field(default_factory=set)


class Flattener:
    """Flatten classes from a directory of modelica-json ``-o json`` output."""

    def __init__(self, root: str | Path):
        self.classes: dict[str, dict[str, Any]] = {}
        files = sorted(Path(root).rglob("*.json"))
        if not files:
            raise FileNotFoundError(f"no modelica-json output under {root}")
        for f in files:
            doc = json.loads(f.read_text(encoding="utf-8"))
            self._collect(
                doc.get("stored_class_definitions") or doc.get("class_definition"),
                doc.get("within", ""),
            )
        self.package_constants = self._package_constants()

    # ---------------- class store ----------------
    def _collect(self, defs, within: str) -> None:
        for d in defs or []:
            spec = d.get("class_specifier", {})
            lcs = spec.get("long_class_specifier") or spec.get("short_class_specifier") or {}
            ident = lcs.get("identifier")
            if ident:
                full = f"{within}.{ident}" if within else ident
                self.classes[full] = {
                    "prefix": d.get("class_prefixes", ""),
                    "spec": spec,
                    "within": within,
                }

    def _package_constants(self) -> dict[str, int | float]:
        """``Package.name`` -> value for Integer/Real constants (G36 ``Types`` enumerations)."""
        out: dict[str, int | float] = {}
        for name, c in self.classes.items():
            if c["prefix"].strip() != "package":
                continue
            lcs = c["spec"].get("long_class_specifier") or {}
            for el in (lcs.get("composition") or {}).get("element_list") or []:
                cc = el.get("component_clause") or {}
                kind = cc.get("type_specifier")
                if cc.get("type_prefix") != "constant" or kind not in ("Integer", "Real"):
                    continue
                for item in cc.get("component_list", []):
                    decl = item["declaration"]
                    value = ((decl.get("modification") or {}).get("expression") or {}).get(
                        "simple_expression"
                    )
                    if isinstance(value, str):
                        try:
                            num = int(value) if kind == "Integer" else float(value)
                        except ValueError:
                            continue
                        out[name.split(".")[-1] + "." + decl["identifier"]] = num
        return out

    def resolve(self, name: str, ctx: str) -> str:
        """Resolve a class name the way Modelica lookup walks enclosing packages."""
        if name in self.classes:
            return name
        parts = ctx.split(".")
        for i in range(len(parts), 0, -1):
            cand = ".".join(parts[:i]) + "." + name
            if cand in self.classes:
                return cand
        return name

    def elements(self, full: str) -> tuple[list, list]:
        c = self.classes.get(full)
        if not c:
            raise Unresolved(f"class not found: {full}")
        lcs = c["spec"].get("long_class_specifier") or {}
        comp = lcs.get("composition") or {}
        els = list(comp.get("element_list") or [])
        eqs: list = []
        for sec in comp.get("element_sections") or []:
            els += (sec.get("public_element_list") or []) + (sec.get("protected_element_list") or [])
            eq = sec.get("equation_section")
            if eq and not eq.get("initial"):
                eqs += eq.get("equation") or []
        return els, eqs

    # ---------------- expressions ----------------
    def render(self, e) -> str:
        """modelica-json expression object -> Python source."""
        if e is None:
            raise Unresolved("empty expression")
        if isinstance(e, str):
            return self._text(e)
        if isinstance(e, bool | int | float):
            return repr(e)
        if isinstance(e, list):
            if len(e) == 1:
                return self.render(e[0])
            return "_arr(" + ",".join(self.render(x) for x in e) + ")"
        if "simple_expression" in e:
            return self.render(e["simple_expression"])
        if "if_expression" in e:
            ie = e["if_expression"]
            out = self.render(ie["else_expression"])
            for br in reversed(ie["if_elseif"]):
                out = f"(({self.render(br['then'])}) if ({self.render(br['condition'])}) else ({out}))"
            return out
        if "logical_expression" in e:
            ors = []
            for la in e["logical_expression"]["logical_or"]:
                ands = []
                for item in la["logical_and"]:
                    ar = item["arithmetic_expressions"]
                    if len(ar) == 2:
                        op = {"<>": "!="}.get(item.get("relation_operator"), item.get("relation_operator"))
                        s = f"({self._arith(ar[0])} {op} {self._arith(ar[1])})"
                    else:
                        s = f"({self._arith(ar[0])})"
                    if item.get("not"):
                        s = f"(not {s})"
                    ands.append(s)
                ors.append("(" + " and ".join(ands) + ")")
            return "(" + " or ".join(ors) + ")"
        if "function_call" in e:
            fc = e["function_call"]
            args = []
            for a in fc.get("arguments") or []:
                if "name" in a:
                    args.append(self._text(a["name"]) if isinstance(a["name"], str) else self.render(a["name"]))
                else:
                    args.append(self.render(a))
            return f"{fc['name']}({','.join(args)})"
        if "for_loop" in e:
            # {e for i in A, j in B} == {{e for i in A} for j in B}: the last
            # iterator is the outermost dimension (Modelica 3.5, 10.4.1).
            fl = e["for_loop"]
            out = self.render(fl["expression"])
            for idx in fl["for_loop"]:
                rng = idx.get("range")
                if not isinstance(rng, str):
                    raise Unresolved(f"unsupported for-loop range {rng!r}")
                parts = rng.split(":")
                if len(parts) == 2:
                    lo, hi = parts
                    iterator = f"range(int({self._text(lo)}), int({self._text(hi)})+1)"
                elif len(parts) == 3:
                    lo, step, hi = parts
                    iterator = (
                        f"_step_range(int({self._text(lo)}), int({self._text(step)}), "
                        f"int({self._text(hi)}))"
                    )
                else:
                    raise Unresolved(f"unsupported for-loop range {rng!r}")
                out = f"_arr(*[{out} for {idx['name']} in {iterator}])"
            return out
        raise Unresolved("unknown expression node " + ",".join(e.keys()))

    def _arith(self, a) -> str:
        if isinstance(a, str):
            return self._text(a)
        if "terms" in a:
            ops = a.get("operators") or []
            parts = [self._term(t) for t in a["terms"]]
            if len(ops) == len(parts) - 1:
                out = parts[0] + "".join(f" {op} {p}" for op, p in zip(ops, parts[1:], strict=True))
            elif len(ops) == len(parts):  # leading unary sign
                out = "".join(f" {op} {p}" for op, p in zip(ops, parts, strict=True))
            else:
                raise Unresolved(f"operator/term mismatch in {a}")
            return "(" + out + ")"
        return self.render(a)

    def _term(self, t) -> str:
        if isinstance(t, str):
            return self._text(t)
        fs = [self._factor(f) for f in t.get("factors", [])]
        ops = t.get("operators") or []
        out = fs[0]
        for op, f in zip(ops, fs[1:], strict=True):
            out += f" {'**' if op == '^' else op} {f}"
        return "(" + out + ")"

    def _factor(self, f) -> str:
        if isinstance(f, str):
            return self._text(f)
        if "primary1" in f:
            p = f["primary1"]
            if isinstance(p, str):
                return self._text(p)
            return "(" + self.render(p if len(p) != 1 else p[0]) + ")"
        return self.render(f)

    def _text(self, s: str) -> str:
        s = s.strip()
        if s.startswith('"') and s.endswith('"'):
            return repr(s[1:-1])
        for k, v in _CONSTS.items():
            s = s.replace(k, repr(v))

        def dotted(m: re.Match) -> str:
            txt = m.group(1)
            if re.fullmatch(r"\d+\.\d+", txt):
                return txt
            key = ".".join(txt.split(".")[-2:])
            if key in self.package_constants:
                return repr(self.package_constants[key])
            return repr("ENUM:" + key)

        s = _DOTTED.sub(dotted, s)
        s = s.replace("<>", "!=").replace("^", "**").replace("{", "_arr(").replace("}", ")")
        s = re.sub(r"\btrue\b", "True", s)
        s = re.sub(r"\bfalse\b", "False", s)
        return re.sub(r"(\d)\.(?!\d)", r"\1.0", s)

    def evaluate(self, expr, scope: dict[str, Any], what: str = ""):
        src = self.render(expr)
        if "__" in src:
            raise Unresolved(f"refusing to evaluate {what}: {src[:160]}")
        try:
            # Names go in globals: before Python 3.12 a comprehension cannot see eval locals.
            value = eval(src, {**FUNCS, **scope, "__builtins__": _SAFE_BUILTINS})  # noqa: S307
        except Exception as ex:  # any evaluation failure means the class is not flattenable
            raise Unresolved(f"cannot evaluate {what}: {src[:160]} ({type(ex).__name__}: {ex})") from ex
        return _wrap(value)

    # ---------------- declarations ----------------
    def decls(self, full: str) -> tuple[list[dict[str, Any]], list]:
        """Component declarations, inherited ones first, and the equations."""
        els, eqs = self.elements(full)
        out: list[dict[str, Any]] = []
        all_eqs: list = []
        ctx = self.classes[full]["within"]
        for el in els:
            ex = el.get("extends_clause")
            if ex:
                base = self.resolve(ex["name"], ctx)
                if base.startswith(CDL + "Interfaces") or base not in self.classes:
                    continue
                bo, be = self.decls(base)
                _, ext_mods = mod_bindings({"class_modification": ex.get("class_modification")})
                out += [
                    {**d, "mod": _merge_mod(d["mod"], ext_mods[d["name"]])}
                    if d["name"] in ext_mods and ext_mods[d["name"]]
                    else d
                    for d in bo
                ]
                all_eqs += be
        for el in els:
            cc = el.get("component_clause")
            if not cc:
                continue
            spec = cc["type_specifier"]
            for c in cc.get("component_list", []):
                d = c["declaration"]
                out.append(
                    {
                        "type": spec if spec in _PRIMITIVES else self.resolve(spec, ctx),
                        "prefix": cc.get("type_prefix") or "",
                        "name": d["identifier"],
                        "mod": d.get("modification"),
                        "dims": (cc.get("array_subscripts") or []) + (d.get("array_subscripts") or []),
                        "cond": (c.get("condition_attribute") or {}).get("expression"),
                    }
                )
        return out, all_eqs + eqs

    def instantiate_params(
        self, full: str, given: dict, placeholders: list[str], path: str
    ) -> dict[str, Any]:
        """Evaluate the parameters of ``full``.

        ``given`` maps a parameter name to ``(expression, scope)`` from the
        instantiating modification; other parameters use their declared binding.
        """
        ds, _ = self.decls(full)
        scope: dict[str, Any] = {}
        pending = [d for d in ds if "parameter" in d["prefix"] or "constant" in d["prefix"]]
        errors: dict[str, str] = {}
        while pending:
            progress = False
            for d in list(pending):
                name = d["name"]
                try:
                    if name in given:
                        expr, sc = given[name]
                        v = self.evaluate(expr, sc if sc is not None else scope, f"{path}.{name}")
                    else:
                        b, subs = mod_bindings(d["mod"])
                        if b is not None:
                            v = self.evaluate(b, scope, f"{path}.{name}")
                        elif self._computed_at_init(subs, scope, f"{path}.{name}"):
                            # ``fixed=false`` without a binding: set by an initial
                            # equation inside the block, not a user parameter.
                            pending.remove(d)
                            progress = True
                            continue
                        elif d["type"] in PLACEHOLDER and not d["dims"]:
                            v = PLACEHOLDER[d["type"]]
                            placeholders.append(f"{path}.{name}")
                        elif d["type"] in PLACEHOLDER:
                            raise Unresolved(f"array parameter {path}.{name} has no value")
                        else:
                            v = "ENUM:unset"
                            placeholders.append(f"{path}.{name}")
                    scope[name] = v
                    pending.remove(d)
                    progress = True
                except Unresolved as ex:
                    errors[name] = str(ex)
            if not progress:
                first = pending[0]["name"]
                raise Unresolved("unresolved parameter: " + errors.get(first, first))
        return scope

    def _computed_at_init(self, subs: dict, scope: dict[str, Any], path: str) -> bool:
        fixed, _ = mod_bindings(subs.get("fixed"))
        return fixed is not None and self.evaluate(fixed, scope, f"{path}.fixed") is False

    def _dims(self, d: dict[str, Any], scope: dict[str, Any], path: str) -> list[int]:
        return [
            int(self.evaluate(s["expression"], scope, f"dim {path}")) if s.get("expression") else 1
            for s in d["dims"]
        ]

    # ---------------- flatten ----------------
    def flatten(self, full: str, given: dict | None = None) -> Flat:
        """Flatten class ``full``; ``given`` overrides top-level parameters."""
        flat = Flat()
        self._flatten(full, given or {}, "", flat, top=True)
        return flat

    def _flatten(self, full: str, given: dict, prefix: str, flat: Flat, top: bool) -> None:
        scope = self.instantiate_params(full, given, flat.placeholders, prefix or full.split(".")[-1])
        ds, eqs = self.decls(full)
        present: dict[str, tuple[str, list[int]]] = {}
        for d in ds:
            if "parameter" in d["prefix"] or "constant" in d["prefix"] or d["type"] in _PRIMITIVES:
                continue
            if d["cond"] is not None and not self.evaluate(d["cond"], scope, f"condition {prefix}{d['name']}"):
                if d["type"].startswith(CDL + "Interfaces."):
                    flat.disabled.add(prefix + d["name"])
                continue
            dims = self._dims(d, scope, prefix + d["name"])
            if len(dims) > 1:
                raise Unresolved(f"multi-dim instance {prefix}{d['name']}")
            t = d["type"]
            if t.startswith(CDL + "Interfaces."):
                present[d["name"]] = ("io", dims)
                flat.connectors[prefix + d["name"]] = dims[0] if dims else 0
                if top:
                    kind = IO_IN.get(t) or IO_OUT.get(t)
                    if kind is None:
                        raise Unresolved(f"unknown interface {t}")
                    names = [d["name"]] if not dims else [f"{d['name']}[{i}]" for i in range(1, dims[0] + 1)]
                    target = flat.inputs if t in IO_IN else flat.outputs
                    target.extend({"name": n, "type": kind} for n in names)
                continue
            if ".Types." in t:
                continue
            _, subs = mod_bindings(d["mod"])
            each = _each_names(d["mod"])
            for i in [None] if not dims else range(1, dims[0] + 1):
                inst = d["name"] + (f"[{i}]" if i else "")
                sub_given = {}
                for k, m in subs.items():
                    bexp, _ = mod_bindings(m)
                    if bexp is None:
                        continue
                    if i and k not in each:  # element i of an array modification on an array instance
                        sub_given[k] = ({"simple_expression": f"_pick({self.render(bexp)},{i})"}, scope)
                    else:
                        sub_given[k] = (bexp, scope)
                if t.startswith(CDL + "Utilities.Assert"):
                    flat.dropped.append(prefix + inst)
                    present[inst] = ("dropped", [])
                elif t.startswith(CDL):
                    self._add_elementary(t, sub_given, prefix + inst, flat)
                    present[inst] = ("blk", dims)
                elif t in self.classes:
                    self._flatten(t, sub_given, prefix + inst + ".", flat, top=False)
                    present[inst] = ("comp", dims)
                else:
                    raise Unresolved(f"class not found {t}")
            if dims:
                # ``connect(x.y, arr.u)`` names the whole array instance
                present[d["name"]] = present[f"{d['name']}[1]"] if dims[0] else ("absent", [])
        for eq in eqs:
            cc = eq.get("connect_clause")
            if not cc:
                if "for_equation" in eq:
                    raise Unresolved(f"for-loop equation in {full}")
                continue
            a, b = self._ref(cc["from"], scope, prefix), self._ref(cc["to"], scope, prefix)
            heads = [r[len(prefix):].split(".")[0].split("[")[0] for r in (a, b)]
            states = [present.get(h, ("absent",))[0] for h in heads]
            if "absent" in states or "dropped" in states:
                continue  # conditional instance removed, or an Assert
            if any(re.sub(r"\[[^\]]*\]$", "", r) in flat.disabled for r in (a, b)):
                continue  # conditional connector removed
            flat.edges.append((a, b))

    def _add_elementary(self, t: str, given: dict, bid: str, flat: Flat) -> None:
        p = self.instantiate_params(t, given, flat.placeholders, bid)
        flat.blocks.append({"id": bid, "class": t, "parameters": dict(p)})
        pin: dict[str, int] = {}
        pout: dict[str, int] = {}
        cds, _ = self.decls(t)
        for cd in cds:
            if cd["type"] not in IO_IN and cd["type"] not in IO_OUT:
                continue
            if cd["cond"] is not None and not self.evaluate(cd["cond"], p, f"cond {bid}.{cd['name']}"):
                continue
            sz = self._dims(cd, p, bid + "." + cd["name"])
            (pin if cd["type"] in IO_IN else pout)[cd["name"]] = sz[0] if sz else 0
        flat.ports[bid] = {"in": pin, "out": pout}

    def _ref(self, parts: list[dict], scope: dict[str, Any], prefix: str) -> str:
        out = []
        for p in parts:
            if p.get("dot_op"):
                continue
            s = p["identifier"]
            if p.get("array_subscripts"):
                idx = [
                    str(int(self.evaluate(x["expression"], scope, "subscript"))) if x.get("expression") else ":"
                    for x in p["array_subscripts"]
                ]
                s += "[" + ",".join(idx) + "]"
            out.append(s)
        return prefix + ".".join(out)

    def validation_context(self, full: str) -> tuple[str | None, dict]:
        """Parameters from the first LBNL ``Validation`` model that instantiates ``full``.

        Returns ``(instance path, given)``; ``(None, {})`` when no validation model
        uses the class (declared defaults then apply).
        """
        for vn in sorted(self.classes):
            if ".Validation." not in vn:
                continue
            try:
                ds, _ = self.decls(vn)
            except Unresolved:
                continue
            for d in ds:
                if d["type"] != full or d["dims"]:
                    continue
                try:
                    vscope = self.instantiate_params(vn, {}, [], vn)
                except Unresolved:
                    vscope = {}
                _, subs = mod_bindings(d["mod"])
                given = {}
                for k, m in subs.items():
                    b, _ = mod_bindings(m)
                    if b is not None:
                        given[k] = (b, vscope)
                return vn + "." + d["name"], given
        return None, {}


def to_document(name: str, flat: Flat) -> tuple[dict[str, Any], list[str]]:
    """Resolve connector nets of ``flat`` into a PyBog CDL-JSON document.

    Returns ``(document, problems)``; a problem is a net with a sink but not
    exactly one driver (such a net is left unconnected).
    """

    def size_of(ref: str) -> int | None:
        base, _, port = ref.rpartition(".")
        if base in flat.ports:
            pr = flat.ports[base]
            return pr["in"].get(port, pr["out"].get(port)) or 0
        return None

    arr_sizes: dict[str, int] = defaultdict(int)
    for io in flat.inputs + flat.outputs:
        m = re.fullmatch(r"(.+)\[(\d+)\]", io["name"])
        if m:
            arr_sizes[m.group(1)] = max(arr_sizes[m.group(1)], int(m.group(2)))

    # Every instance path and its prefixes, and the element count of each array
    # instance, so ``arr.u`` can be expanded to ``arr[1].u``, ``arr[2].u``, ...
    known: set[str] = set()
    for path in list(flat.ports) + list(flat.connectors):
        parts = path.split(".")
        known.update(".".join(parts[:k]) for k in range(1, len(parts) + 1))
    arr_count: dict[str, int] = defaultdict(int)
    for path in known:
        m = re.fullmatch(r"(.+)\[(\d+)\]", path)
        if m:
            arr_count[m.group(1)] = max(arr_count[m.group(1)], int(m.group(2)))

    def port_size(ref: str) -> int:
        n = size_of(ref)
        if n is not None:
            return n
        if ref in flat.connectors:
            return flat.connectors[ref]
        return arr_sizes.get(ref, 0) if "." not in ref else 0

    def expand(ref: str) -> list[str]:
        """Scalar endpoints of ``ref``, element by element (Modelica order)."""
        segs = ref.replace("[:]", "").split(".")
        cands = [""]
        for j, seg in enumerate(segs):
            nxt = []
            for c in cands:
                full = c + seg
                if j < len(segs) - 1 and "[" not in seg and full not in known and arr_count.get(full):
                    nxt.extend(f"{full}[{i}]" for i in range(1, arr_count[full] + 1))
                else:
                    nxt.append(full)
            cands = [c + "." for c in nxt] if j < len(segs) - 1 else nxt
        out = []
        for c in cands:
            n = 0 if "[" in c.rsplit(".", 1)[-1] else port_size(c)
            out.extend(f"{c}[{i}]" for i in range(1, n + 1)) if n else out.append(c)
        return out

    edges = []
    problems = []
    for a, b in flat.edges:
        ea, eb = expand(a), expand(b)
        if len(ea) == len(eb):
            edges.extend(zip(ea, eb, strict=True))
        elif len(ea) == 1:  # connector of unknown size: take the other side's
            edges.extend((f"{a}[{i}]", y) for i, y in enumerate(eb, 1))
        elif len(eb) == 1:
            edges.extend((x, f"{b}[{i}]") for i, x in enumerate(ea, 1))
        else:
            problems.append(f"size mismatch {a} ({len(ea)}) -> {b} ({len(eb)})")

    parent: dict[str, str] = {}

    def find(x: str) -> str:
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in edges:
        parent[find(a)] = find(b)
    in_names = {i["name"] for i in flat.inputs}
    out_names = {o["name"] for o in flat.outputs}

    def classify(ref: str) -> str:
        if ref in in_names:
            return "src"
        if ref in out_names:
            return "sink"
        base, _, port = ref.rpartition(".")
        pname = port.split("[")[0]
        if base in flat.ports:
            if pname in flat.ports[base]["out"]:
                return "src"
            if pname in flat.ports[base]["in"]:
                return "sink"
        return "alias"

    def endpoint(ref: str) -> str:
        if "." not in ref:
            return ref.replace("[", "_").replace("]", "")
        base, _, port = ref.rpartition(".")
        m = re.fullmatch(r"(\w+)\[(\d+)\]", port)
        if m:
            port = f"{m.group(1)}{m.group(2)}"
        return f"{_id(base)}.{port}"

    nets: dict[str, list[str]] = defaultdict(list)
    for x in sorted(parent):
        nets[find(x)].append(x)
    conns = []
    for members in nets.values():
        srcs = [m for m in members if classify(m) == "src"]
        sinks = [m for m in members if classify(m) == "sink"]
        if len(srcs) != 1:
            if sinks:
                problems.append(f"net with {len(srcs)} drivers: {sorted(members)[:4]}")
            continue
        conns.extend({"from": endpoint(srcs[0]), "to": endpoint(s)} for s in sinks)
    conns.sort(key=lambda c: (c["to"], c["from"]))
    # CDL requires every input of every block to be connected.
    wired = {c["to"] for c in conns}
    for bid, pr in flat.ports.items():
        for port, n in pr["in"].items():
            for ref in [f"{bid}.{port}[{i}]" for i in range(1, n + 1)] if n else [f"{bid}.{port}"]:
                if endpoint(ref) not in wired:
                    problems.append(f"unconnected input {ref}")

    def io(points):
        return [
            {"name": endpoint(p["name"]), "type": "real" if p["type"] == "integer" else p["type"]}
            for p in points
        ]

    owner: dict[str, str] = {}
    for path in [b["id"] for b in flat.blocks] + [p["name"] for p in flat.inputs + flat.outputs]:
        exported = _id(path) if path in flat.ports else endpoint(path)
        if owner.setdefault(exported, path) != path:
            raise Unresolved(f"{owner[exported]} and {path} would both be exported as {exported}")
    blocks = [
        {"id": _id(b["id"]), "class": b["class"], "parameters": _jsonable(b["parameters"])}
        for b in flat.blocks
    ]
    doc = {"name": name, "inputs": io(flat.inputs), "outputs": io(flat.outputs), "blocks": blocks, "connections": conns}
    return doc, problems


def flatten_class(
    flattener: Flattener, full: str, *, name: str | None = None, use_validation_parameters: bool = True
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Flatten ``full`` into a CDL-JSON document plus a provenance record."""
    ctx, given = flattener.validation_context(full) if use_validation_parameters else (None, {})
    flat = flattener.flatten(full, given)
    doc, problems = to_document(name or full.split(".")[-1], flat)
    doc["cdl_class"] = full
    info = {
        "class": full,
        "parameter_source": ctx or "declared defaults",
        "placeholders": flat.placeholders,
        "dropped_asserts": flat.dropped,
        "net_problems": problems,
    }
    return doc, info


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Flatten an official CDL class to PyBog CDL-JSON.")
    ap.add_argument("modelica_json", help="directory of modelica-json -o json output")
    ap.add_argument("cdl_class", help="fully qualified class, e.g. Buildings.Controls.OBC.ASHRAE.G36.Generic.TimeSuppression")
    ap.add_argument("-o", "--output", help="write the document here (default: stdout)")
    ap.add_argument("--defaults", action="store_true", help="ignore Validation-model parameters")
    args = ap.parse_args(argv)
    try:
        doc, info = flatten_class(
            Flattener(args.modelica_json), args.cdl_class, use_validation_parameters=not args.defaults
        )
    except Unresolved as ex:
        ap.exit(1, f"cannot flatten {args.cdl_class}: {ex}\n")
    doc["provenance"] = {
        "parameters": info["parameter_source"],
        "placeholders": info["placeholders"],
        "dropped_asserts": info["dropped_asserts"],
        "net_problems": info["net_problems"],
    }
    text = json.dumps(doc, indent=1) + "\n"
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
    else:
        print(text, end="")
    for p in info["net_problems"]:
        print(f"warning: {p}", file=sys.stderr)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())