"""Generate GitHub Pages kitControl block reference under docs/kitcontrol/."""

from __future__ import annotations

import json
import re
from pathlib import Path

from bog_builder.cdl.mapping import MappingKind

SITE = Path(__file__).resolve().parents[1] / "docs" / "kitcontrol"
BLOCKS = SITE / "blocks"
ELEMENTARY = Path(__file__).resolve().parents[1] / "examples" / "cdl_bogs" / "sources" / "elementary"
LBNL_HELP = "https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help"


def _short(cls: str) -> str:
    return cls.removeprefix("Buildings.Controls.OBC.CDL.").removeprefix("Buildings.Controls.OBC.")


def lbl_doc_url(cdl_class: str) -> str:
    return f"{LBNL_HELP}/{cdl_class.replace('.', '_')}.html"


def _slug(short: str) -> str:
    return short.replace(".", "-")


def _kind_label(row: dict) -> str:
    if any(t.startswith("cdlSim:") for t in row["emitted"]):
        return "simulation-only"
    if row["kind"] == MappingKind.EXACT:
        return "exact"
    if row["kind"] == MappingKind.APPROXIMATE:
        return "approximate"
    return "unsupported"


def _model_name(short: str) -> str:
    safe = re.sub(r"[^A-Za-z0-9_]", "_", short)
    return f"PyBogDocs_{safe}"


def _mo_snippet(row: dict, elementary_docs: dict[str, dict]) -> str:
    cls = row["cls"]
    short = _short(cls)
    pkg = ".".join(cls.split(".")[:-1])
    leaf = cls.split(".")[-1]
    used = [stem for stem, d in elementary_docs.items() if any(b["class"] == cls for b in d["blocks"])]
    binds: list[str] = []
    if used:
        doc = elementary_docs[used[0]]
        consts = [
            b
            for b in doc["blocks"]
            if b["class"].endswith(".Sources.Constant") and b.get("parameters", {}).get("k") is not None
        ]
        if consts:
            k = consts[0]["parameters"]["k"]
            binds.append(f"u2={k}")
        binds.insert(0, "u1=0")
    param = f"({', '.join(binds)})" if binds else ""
    lines = [
        f"within {pkg};",
        f'model {_model_name(short)} "Minimal snippet for docs"',
        f"  {leaf} inst{param};",
        f"end {_model_name(short)};",
    ]
    return "\n".join(lines)


def _front_matter(title: str, *, parent: str, nav_exclude: bool = True) -> str:
    lines = ["---", f"title: {title}", f"parent: {parent}"]
    if nav_exclude:
        lines.append("nav_exclude: true")
    lines.append("---")
    lines.append("")
    return "\n".join(lines)


def render_block_page(row: dict, elementary_docs: dict[str, dict]) -> str:
    short = _short(row["cls"])
    kind = _kind_label(row)
    emitted = row["emitted"]
    stock = [t.split(":", 1)[1] for t in emitted if t.startswith("kitControl:")]
    sim = [t for t in emitted if t.startswith("cdlSim:")]
    parts = [_front_matter(short, parent="kitControl block reference")]
    parts.append(f"# {_short(row['cls'])}")
    parts.append("")
    parts.append(
        f"LBNL Buildings v14.0.0 reference: [{short}]({lbl_doc_url(row['cls'])})."
    )
    parts.append("")
    parts.append(f"Fidelity: {kind}.")
    if row["notes"]:
        parts.append("")
        parts.append(row["notes"])
    parts.append("")
    parts.append("## Niagara lowering")
    parts.append("")
    if stock:
        parts.append("Stock kitControl types: " + ", ".join(stock) + ".")
    elif sim:
        parts.append("No stock block; offline simulation uses " + ", ".join(sim) + ".")
    elif row["kind"] == MappingKind.UNSUPPORTED:
        parts.append("Not mapped; commissioning import stops on this class.")
    else:
        parts.append("Connections are rewired without a dedicated block.")
    if row["bog"]:
        parts.append("")
        parts.append(f"Example archive: `examples/cdl_bogs/{row['bog']}`.")
    if row["cases"]:
        parts.append("")
        parts.append("LBNL replay cases: " + ", ".join(row["cases"]) + ".")
    parts.append("")
    parts.append("## Modelica snippet")
    parts.append("")
    parts.append("```modelica")
    parts.append(_mo_snippet(row, elementary_docs))
    parts.append("```")
    return "\n".join(parts) + "\n"


def render_index(rows: list[dict]) -> str:
    v14 = [r for r in rows if not r["alias"]]
    mapped = [r for r in v14 if r["kind"] != MappingKind.UNSUPPORTED]
    unmapped = [r for r in v14 if r["kind"] == MappingKind.UNSUPPORTED]
    lines = [
        "---",
        "title: kitControl block reference",
        "nav_order: 7",
        "has_children: true",
        "---",
        "",
        "# kitControl block reference",
        "",
        "Each elementary CDL block class in Buildings v14.0.0 maps to stock Niagara "
        "kitControl blocks, an approximate composition, a simulation-only stand-in, or "
        "is refused. Pages are generated; do not edit by hand.",
        "",
        "Definitions: see [Fidelity glossary](glossary.html).",
        "",
        "| Fidelity | Classes |",
        "| --- | ---: |",
    ]
    counts: dict[str, int] = {}
    for r in mapped:
        counts[_kind_label(r)] = counts.get(_kind_label(r), 0) + 1
    for label in ("exact", "approximate", "simulation-only"):
        if label in counts:
            lines.append(f"| {label} | {counts[label]} |")
    lines.append(f"| unsupported | {len(unmapped)} |")
    lines.append(f"| total v14 classes | {len(v14)} |")
    lines.append("")
    lines.append("## Mapped classes")
    lines.append("")
    lines.append("| CDL class | Fidelity | Page |")
    lines.append("| --- | --- | --- |")
    for r in sorted(mapped, key=lambda x: _short(x["cls"])):
        slug = _slug(_short(r["cls"]))
        lines.append(
            f"| {_short(r['cls'])} | {_kind_label(r)} | "
            f"[detail](blocks/{slug}.html) |"
        )
    lines.append("")
    lines.append("Unsupported classes are listed on the [unsupported](unsupported.html) page.")
    return "\n".join(lines) + "\n"


def render_unsupported(rows: list[dict]) -> str:
    v14 = [r for r in rows if not r["alias"] and r["kind"] == MappingKind.UNSUPPORTED]
    lines = [
        _front_matter("Unsupported CDL classes", parent="kitControl block reference"),
        "# Unsupported CDL classes",
        "",
        "The importer refuses these v14 elementary classes for commissioning export.",
        "",
        "| CDL class | Reason |",
        "| --- | --- |",
    ]
    for r in sorted(v14, key=lambda x: _short(x["cls"])):
        note = (r["notes"] or "No stock mapping.").replace("|", "/")
        lines.append(f"| {_short(r['cls'])} | {note} |")
    return "\n".join(lines) + "\n"


def render_glossary() -> str:
    return """---
title: Fidelity glossary
parent: kitControl block reference
nav_order: 1
---

# Fidelity glossary

exact: Same outputs as CDL for the same inputs on a station.

approximate: Stock kitControl composition with a documented difference. Some differences block a commissioning export; see Build and verification.

simulation-only: No stock kitControl block. Modelica and pybog simulation can run, but the archive cannot be saved for Niagara.

unsupported: Importer stops and names the class.

Commissioning export uses policy commissioning on pybog convert or a passing pybog build with delivery gates when handing work to a technician.
"""


def elementary_docs() -> dict[str, dict]:
    out: dict[str, dict] = {}
    for path in sorted(ELEMENTARY.glob("*.json")):
        out[path.stem] = json.loads(path.read_text(encoding="utf-8"))
    return out


def write_site(rows: list[dict]) -> dict[Path, str]:
    """Return mapping of path -> content for all generated kitcontrol site files."""
    elem = elementary_docs()
    files: dict[Path, str] = {
        SITE / "index.md": render_index(rows),
        SITE / "unsupported.md": render_unsupported(rows),
        SITE / "glossary.md": render_glossary(),
    }
    v14_rows = [r for r in rows if not r["alias"]]
    for row in v14_rows:
        if row["kind"] == MappingKind.UNSUPPORTED:
            continue
        slug = _slug(_short(row["cls"]))
        files[BLOCKS / f"{slug}.md"] = render_block_page(row, elem)
    return files


def check_site(rows: list[dict]) -> int:
    expected = write_site(rows)
    stale = 0
    for path, content in sorted(expected.items()):
        current = path.read_text(encoding="utf-8").replace("\r\n", "\n") if path.exists() else ""
        if current != content.replace("\r\n", "\n"):
            print(f"stale: {path.relative_to(SITE.parents[1])}")
            stale += 1
    if stale:
        print(f"{stale} generated file(s) stale; run python tools/kitcontrol_coverage.py")
        return 1
    return 0


def publish_site(rows: list[dict]) -> None:
    files = write_site(rows)
    for path, content in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")
    print(f"wrote {len(files)} files under {SITE.relative_to(SITE.parents[1])}")