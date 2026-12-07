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


def _block_map(doc: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {b["path"]: b for b in doc.get("blocks") or []}


def _conn_set(doc: dict[str, Any]) -> set[tuple[str, str]]:
    return {
        (c["from"], c["to"])
        for c in (doc.get("connections") or [])
        if c.get("from") and c.get("to")
    }


def _norm_scalar(value: Any) -> Any:
    if isinstance(value, str) and len(value) >= 2 and value[0] == value[-1] == '"':
        return value[1:-1]
    return value


def _values_equal(a: Any, b: Any) -> bool:
    a, b = _norm_scalar(a), _norm_scalar(b)
    return a == b


def compare_cxf_graphs(left: dict[str, Any], right: dict[str, Any]) -> GraphCompareResult:
    """Classify differences between two normalized graphs."""
    mismatches: list[GraphMismatch] = []
    left_blocks = _block_map(left)
    right_blocks = _block_map(right)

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
                mismatches.append(
                    GraphMismatch(
                        kind="parameter_mismatch",
                        message=(
                            f"block {path!r}: {key}={lparams[key]!r} vs {rparams[key]!r}"
                        ),
                    )
                )

    left_c = _conn_set(left)
    right_c = _conn_set(right)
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