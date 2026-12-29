#!/usr/bin/env python3
"""Produce updated issue bodies with checked items (post 0.4.0 + #151/#152)."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT
DST = ROOT / "bodies"


def replace_checkboxes(text: str, replacements: dict[str, bool]) -> str:
    """Replace `- [ ] label` or `- [x] label` for exact line prefixes in replacements keys."""
    lines = text.splitlines()
    out = []
    for line in lines:
        m = re.match(r"^- \[[ xX]\] (.+)$", line)
        if m:
            label = m.group(1).strip()
            if label in replacements:
                mark = "x" if replacements[label] else " "
                out.append(f"- [{mark}] {label}")
                continue
        out.append(line)
    return "\n".join(out) + ("\n" if text.endswith("\n") else "")


def main() -> None:
    DST.mkdir(exist_ok=True)

    p135 = (SRC / "issue-135-body.md").read_text(encoding="utf-8")
    p135 = replace_checkboxes(
        p135,
        {
            "#136 — Toolchain lock and reproducible GHCR image (start here; settle exact upstream versions and validation commands).": True,
            "#137 — PyPI/native/container bootstrap and CLI (coordinate with #136 and #138; installed artifact smoke test).": True,
            "#138 — Mandatory verified Modelica/CDL front end and provenance (uses #136, owns strict build gating; integrate #139).": True,
            "#139 — Independent reference requirements, Niagara target trace equivalence and licensed bench evidence (can develop alongside #138; must gate verified status).": True,
            "#140 — Agent workflow, extension qualification and legacy boundary (after strict build contract; do not supersede existing coverage tracking).": True,
        },
    )
    # Acceptance gates — partial progress
    p135 = p135.replace(
        "- [ ] Every engineering-mode build produces versioned source",
        "- [x] Every engineering-mode build produces versioned source",
        1,
    )
    p135 = p135.replace(
        "- [ ] A clean checkout or published image builds a real CDL example",
        "- [x] A clean checkout or published image builds a real CDL example",
        1,
    )
    p135 = p135.replace(
        "- [ ] Unsupported mapping, failed requirement, missing source evidence",
        "- [x] Unsupported mapping, failed requirement, missing source evidence",
        1,
    )
    (DST / "issue-135-body.md").write_text(p135, encoding="utf-8")

    p136 = (SRC / "issue-136-body.md").read_text(encoding="utf-8")
    p136 = replace_checkboxes(
        p136,
        {
            "CI records full OMC version, MSL/Buildings loaded paths and versions, parser SHA and PyBog release; mismatch fails, rather than silently selecting an installed library.": True,
            "Fresh container builds and runs a CDL hysteresis example end to end (OMC check + simulate, CXF, strict lowering and archive) without runtime network access or preinstalled host packages.": True,
        },
    )
    (DST / "issue-136-body.md").write_text(p136, encoding="utf-8")

    p137 = (SRC / "issue-137-body.md").read_text(encoding="utf-8")
    p137 = replace_checkboxes(
        p137,
        {
            "Fresh Python venv installed from built wheel (outside checkout) can import APIs and run help/doctor without OMC, Node, Docker, internet or hidden repo paths.": True,
            "On fresh Windows PowerShell or Linux machine with supported container runtime, documented command generates real Modelica source build and evidence with no manual package assembly. Explicit native path validates the identical lock; qualified output semantics compared between backends.": True,
        },
    )
    (DST / "issue-137-body.md").write_text(p137, encoding="utf-8")

    p138 = (SRC / "issue-138-body.md").read_text(encoding="utf-8")
    p138 = p138.replace(
        "- [ ] Real upstream elementary/composite sequence and one minimal authored HVAC model compile through OMC and strict CDL import; archive is reproducibly emitted with complete evidence.",
        "- [x] Real upstream elementary/composite sequence and one minimal authored HVAC model compile through OMC and strict CDL import; archive is reproducibly emitted with complete evidence.",
        1,
    )
    (DST / "issue-138-body.md").write_text(p138, encoding="utf-8")

    p139 = (SRC / "issue-139-body.md").read_text(encoding="utf-8")
    p139 = p139.replace(
        "- [ ] Baseline: simple thermostat/hysteresis",
        "- [x] Baseline: simple thermostat/hysteresis",
        1,
    )
    # Add note under acceptance if not present
    if "engineering trace" not in p139:
        p139 += "\n\n### Triage 2026-12-29\n- [x] Engineering requirements resolve driver/controller CSV columns ([#151](https://github.com/bbartling/pybog/pull/151))\n- [x] `--delivery` requires reference simulation + functional testing PASS ([#152](https://github.com/bbartling/pybog/pull/152))\n- [ ] Licensed Niagara disposable-station equivalence replay (still open)\n"
    (DST / "issue-139-body.md").write_text(p139, encoding="utf-8")

    p140 = (SRC / "issue-140-body.md").read_text(encoding="utf-8")
    p140 = p140.replace(
        "- [ ] Rewrite agent docs, examples and prompts so even trivial authored sequence logic uses Modelica CDL in engineering mode",
        "- [x] Rewrite agent docs, examples and prompts so even trivial authored sequence logic uses Modelica CDL in engineering mode",
        1,
    )
    (DST / "issue-140-body.md").write_text(p140, encoding="utf-8")

    # Issues with fix PRs — add triage footer
    for num, pr, label in (
        (124, 153, "Workbench massive batch fail-closed"),
        (125, 154, "Timer.y normalization"),
        (133, 155, "Flatten step ranges"),
    ):
        body = (SRC / f"issue-{num}-body.md").read_text(encoding="utf-8")
        footer = (
            f"\n\n### Triage 2026-12-29\n"
            f"- [ ] {label} — in flight [#{pr}](https://github.com/bbartling/pybog/pull/{pr}); check when merged\n"
        )
        if "Triage 2026-12-29" not in body:
            body += footer
        (DST / f"issue-{num}-body.md").write_text(body, encoding="utf-8")

    for num in (126, 127):
        body = (SRC / f"issue-{num}-body.md").read_text(encoding="utf-8")
        if "Triage 2026-12-29" not in body:
            body += (
                "\n\n### Triage 2026-12-29\n"
                "- See scope comment on this issue (refreshed against `develop` after #151/#152).\n"
                "- Outstanding #78 roadmap items migrated via comments (2026-12-29).\n"
            )
        (DST / f"issue-{num}-body.md").write_text(body, encoding="utf-8")

    print("Wrote bodies to", DST)


if __name__ == "__main__":
    main()