"""Compare two normalized CXF CDL graph JSON documents."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

MismatchKind = Literal[
    "missing_block",
    "extra_block",
    "type_mismatch",
    "parameter_mismatch",
    "missing_connection",
    "extra_connection",
    "malformed_connection",
    "duplicate_path",
    "duplicate_connection",
]


@dataclass
class GraphMismatch:
    kind: MismatchKind
    message: str


@dataclass
class GraphCompareResult:
    match: bool
    mismatches: list[GraphMismatch] = field(default_factory=list)

    def summary(self) -> str:
        if self.match:
            return "match"
        by_kind: dict[str, int] = {}
        for m in self.mismatches:
            by_kind[m.kind] = by_kind.get(m.kind, 0) + 1
        parts = ", ".join(f"{k}={v}" for k, v in sorted(by_kind.items()))
        return f"diff ({parts})"

    def format_report(self, *, left: str = "pybog", right: str = "obc") -> str:
        if self.match:
            return f"{left} and {right}: exact match"
        lines = [f"{left} vs {right}: {self.summary()}", ""]
        for m in self.mismatches:
            lines.append(f"- [{m.kind}] {m.message}")
        return "\n".join(lines)


def _norm_scalar(value: Any) -> Any:
    if isinstance(value, str) and len(value) >= 2 and value[0] == value[-1] == '"':
        return value[1:-1]
    return value


def _values_equal(a: Any, b: Any) -> bool:
    """Compare parameter values with explicit type rules.

    Booleans match only booleans. Integers and floats match when numerically
    equal (``1`` and ``1.0``). Strings never match numbers or booleans.
    Dicts and lists compare recursively with the same rules; list order is
    significant (vector elements).
    """
    a, b = _norm_scalar(a), _norm_scalar(b)
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool) and a is b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        # Keep exact int equality for large integers; float(2**53) loses +1.
        if isinstance(a, int) and isinstance(b, int) and not isinstance(a, bool) and not isinstance(b, bool):
            return a == b
        if isinstance(a, int) and not isinstance(a, bool) and abs(a) > 2**53:
            return False
        if isinstance(b, int) and not isinstance(b, bool) and abs(b) > 2**53:
            return False
        return float(a) == float(b)
    if isinstance(a, dict) and isinstance(b, dict):
        if set(a) != set(b):
            return False
        return all(_values_equal(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return False
        return all(_values_equal(x, y) for x, y in zip(a, b, strict=True))
    if type(a) is not type(b):
        return False
    return a == b


def _param_diff_path(a: Any, b: Any, prefix: str = "") -> str | None:
    """Return a dotted path to the first typed mismatch, or None if equal."""
    a, b = _norm_scalar(a), _norm_scalar(b)
    if _values_equal(a, b):
        return None
    if isinstance(a, dict) and isinstance(b, dict):
        for key in sorted(set(a) | set(b)):
            sub = f"{prefix}.{key}" if prefix else key
            if key not in a or key not in b:
                return sub
            found = _param_diff_path(a[key], b[key], sub)
            if found is not None:
                return found
        return prefix or None
    if isinstance(a, list) and isinstance(b, list):
        n = max(len(a), len(b))
        for i in range(n):
            sub = f"{prefix}[{i}]"
            if i >= len(a) or i >= len(b):
                return sub
            found = _param_diff_path(a[i], b[i], sub)
            if found is not None:
                return found
        return prefix or None
    return prefix or None


def _collect_blocks(
    doc: dict[str, Any], side: str, mismatches: list[GraphMismatch]
) -> dict[str, dict[str, Any]] | None:
    """Map path -> block. Emit duplicate_path mismatches; return None if any."""
    blocks = doc.get("blocks") or []
    seen: dict[str, dict[str, Any]] = {}
    dup = False
    for b in blocks:
        path = b.get("path")
        if not isinstance(path, str) or not path:
            mismatches.append(
                GraphMismatch(
                    kind="duplicate_path",
                    message=f"{side}: block missing nonempty path {b!r}",
                )
            )
            dup = True
            continue
        if path in seen:
            mismatches.append(
                GraphMismatch(
                    kind="duplicate_path",
                    message=(
                        f"{side}: duplicate instance path {path!r} "
                        f"({seen[path].get('class')!r} and {b.get('class')!r})"
                    ),
                )
            )
            dup = True
            continue
        seen[path] = b
    if dup:
        return None
    return seen


def _collect_connections(
    doc: dict[str, Any], side: str, mismatches: list[GraphMismatch]
) -> set[tuple[str, str]] | None:
    """Return unique (from, to) edges. Malformed and duplicate edges are mismatches."""
    edges: set[tuple[str, str]] = set()
    ok = True
    for i, c in enumerate(doc.get("connections") or []):
        fr = c.get("from")
        to = c.get("to")
        if not isinstance(fr, str) or not fr.strip():
            mismatches.append(
                GraphMismatch(
                    kind="malformed_connection",
                    message=(
                        f"{side}: connection[{i}] missing nonempty 'from' "
                        f"(to={to!r})"
                    ),
                )
            )
            ok = False
            continue
        if not isinstance(to, str) or not to.strip():
            mismatches.append(
                GraphMismatch(
                    kind="malformed_connection",
                    message=(
                        f"{side}: connection[{i}] missing nonempty destination 'to' "
                        f"(from={fr!r})"
                    ),
                )
            )
            ok = False
            continue
        edge = (fr, to)
        if edge in edges:
            mismatches.append(
                GraphMismatch(
                    kind="duplicate_connection",
                    message=f"{side}: duplicate connection {fr} -> {to}",
                )
            )
            ok = False
            continue
        edges.add(edge)
    if not ok:
        return None
    return edges


def compare_cxf_graphs(left: dict[str, Any], right: dict[str, Any]) -> GraphCompareResult:
    """Classify differences between two normalized graphs."""
    mismatches: list[GraphMismatch] = []

    left_blocks = _collect_blocks(left, "left", mismatches)
    right_blocks = _collect_blocks(right, "right", mismatches)
    if left_blocks is None or right_blocks is None:
        return GraphCompareResult(match=False, mismatches=mismatches)

    for path in sorted(set(left_blocks) - set(right_blocks)):
        mismatches.append(
            GraphMismatch(
                kind="missing_block",
                message=f"right missing block {path!r} ({left_blocks[path]['class']})",
            )
        )
    for path in sorted(set(right_blocks) - set(left_blocks)):
        mismatches.append(
            GraphMismatch(
                kind="extra_block",
                message=f"right has extra block {path!r} ({right_blocks[path]['class']})",
            )
        )

    for path in sorted(set(left_blocks) & set(right_blocks)):
        lb, rb = left_blocks[path], right_blocks[path]
        if lb.get("class") != rb.get("class"):
            mismatches.append(
                GraphMismatch(
                    kind="type_mismatch",
                    message=(
                        f"block {path!r}: class {lb.get('class')!r} vs {rb.get('class')!r}"
                    ),
                )
            )
        lparams = lb.get("parameters") or {}
        rparams = rb.get("parameters") or {}
        for key in sorted(set(lparams) | set(rparams)):
            if key not in lparams:
                mismatches.append(
                    GraphMismatch(
                        kind="parameter_mismatch",
                        message=f"block {path!r}: missing parameter {key!r} on left",
                    )
                )
            elif key not in rparams:
                mismatches.append(
                    GraphMismatch(
                        kind="parameter_mismatch",
                        message=f"block {path!r}: missing parameter {key!r} on right",
                    )
                )
            elif not _values_equal(lparams[key], rparams[key]):
                sub = _param_diff_path(lparams[key], rparams[key], key) or key
                mismatches.append(
                    GraphMismatch(
                        kind="parameter_mismatch",
                        message=(
                            f"block {path!r}: {sub}={lparams[key]!r} vs {rparams[key]!r}"
                        ),
                    )
                )

    left_c = _collect_connections(left, "left", mismatches)
    right_c = _collect_connections(right, "right", mismatches)
    if left_c is not None and right_c is not None:
        for fr, to in sorted(left_c - right_c):
            mismatches.append(
                GraphMismatch(
                    kind="missing_connection",
                    message=f"right missing connection {fr} -> {to}",
                )
            )
        for fr, to in sorted(right_c - left_c):
            mismatches.append(
                GraphMismatch(
                    kind="extra_connection",
                    message=f"right has extra connection {fr} -> {to}",
                )
            )

    return GraphCompareResult(match=not mismatches, mismatches=mismatches)
