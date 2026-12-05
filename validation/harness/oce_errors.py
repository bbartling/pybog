"""Stable summaries of Open Control Engine verify CLI output for RESULTS.md."""

from __future__ import annotations

import json
import re


def format_oce_error(stdout: str, stderr: str, *, limit: int = 400) -> str:
    text = (stdout or stderr).strip()
    if not text:
        return "unknown OCE error"
    try:
        report = json.loads(text)
    except json.JSONDecodeError:
        return _strip_tmp_paths(text[:limit])
    errors = report.get("errors") or []
    if not errors:
        return _strip_tmp_paths(text[:limit])
    parts: list[str] = []
    for err in errors:
        code = str(err.get("code", "error"))
        diags = err.get("diagnostic_codes")
        if diags:
            parts.append(f"{code} [{', '.join(diags)}]")
            continue
        detail = _strip_tmp_paths(str(err.get("detail", ""))[:200])
        parts.append(f"{code}: {detail}" if detail else code)
    return "; ".join(parts)[:limit]


def _strip_tmp_paths(text: str) -> str:
    return re.sub(r"/tmp/[^\s\"]+", "<tmpdir>", text)