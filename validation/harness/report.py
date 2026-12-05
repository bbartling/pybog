"""Render validation RESULTS.md parity tables."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from .runners import ImplResult

IMPL_HEADERS = ("pybog", "open_control_engine", "obc_nf_compiler")


def _cell(result: ImplResult | None) -> str:
    if result is None:
        return "—"
    parts = [result.status]
    if result.max_error is not None:
        parts.append(f"max_err={result.max_error:g}")
    if result.matched is not None and result.points is not None:
        parts.append(f"{result.matched}/{result.points}")
    if result.detail and result.status in {"unsupported", "skip", "error", "fail"}:
        parts.append(result.detail.replace("|", "/"))
    return "; ".join(parts)


def render_markdown(
    *,
    case_rows: list[tuple[str, str, dict[str, ImplResult]]],
    pins_path: Path,
) -> str:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# CDL cross-engine parity",
        "",
        f"_Generated {now}. Pinned dependencies: `{pins_path.name}`._",
        "",
        "| Case | PyBog | Open Control Engine | obc (NF CDL compiler JS) |",
        "| --- | --- | --- | --- |",
    ]
    for case_id, name, results in case_rows:
        lines.append(
            "| "
            + " | ".join(
                [
                    f"`{case_id}` — {name}",
                    _cell(results.get("pybog")),
                    _cell(results.get("open_control_engine")),
                    _cell(results.get("obc_nf_compiler")),
                ]
            )
            + " |"
        )
    lines.extend(
        [
            "",
            "## Status legend",
            "",
            "- **pass** — all checked instants within tolerance vs ground truth",
            "- **fail** — at least one instant out of tolerance",
            "- **unsupported** — engine cannot run this case yet (see detail)",
            "- **skip** — dependency not available in this run",
            "- **error** — harness or toolchain failure",
            "",
        ]
    )
    return "\n".join(lines)


def write_results(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")