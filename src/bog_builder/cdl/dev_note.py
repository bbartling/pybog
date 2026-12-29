"""Plain-English developer note for CDL-generated wire sheets.

Every sequence imported with :func:`bog_builder.cdl.import_cdl_json` gets a
``b:WsTextBlock`` note: what the sequence does, how its blocks work, its
inputs and outputs, and how faithfully the exported blocks follow the CDL
reference. The repository's example build appends the cross-engine verdict
and source fingerprint (``validation/validation_note.py``).

Class descriptions come from the Modelica Buildings Library v14.0.0
(``cdl_class_docs.json``, extracted with modelica-json). They stay under that
library's license, which is distributed with pybog unchanged as
``LICENSE-modelica-buildings.html``.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import Any

from .export_policy import Fidelity
from .human_terms import (
    APPROXIMATE_DEFINITION,
    GLOSSARY_DOC,
    SIMULATION_ONLY_DEFINITION,
    fidelity_label_for_export_diagnostic,
)
from .mapping import lookup_cdl_mapping

_DOCS = Path(__file__).with_name("cdl_class_docs.json")
_PREFIX = "Buildings.Controls.OBC."
#: Above this many blocks the note groups blocks by class instead of listing them.
MAX_LISTED_BLOCKS = 12
#: Interface names listed before the note says how many more there are.
MAX_LISTED_POINTS = 24
_SIM_TYPE = re.compile(r"cdlSim:(\w+)")


@lru_cache(maxsize=1)
def class_docs() -> dict[str, dict[str, str]]:
    """CDL class documentation keyed by full class name."""
    if not _DOCS.is_file():
        return {}
    return json.loads(_DOCS.read_text(encoding="utf-8"))


def short_class(cdl_class: str) -> str:
    return cdl_class[len(_PREFIX):] if cdl_class.startswith(_PREFIX) else cdl_class


def class_description(cdl_class: str) -> str:
    """One-sentence description for a CDL class, from the library or the mapping notes."""
    doc = class_docs().get(cdl_class)
    if doc and doc.get("description"):
        text = doc["description"].strip()
        return text if text.endswith(".") else text + "."
    mapping = lookup_cdl_mapping(cdl_class)
    if mapping is not None and mapping.notes:
        return mapping.notes.strip()
    return "No library description (PyBog-only class name)."


def _sentence(text: str) -> str:
    text = " ".join(str(text).split())
    return text if not text or text.endswith((".", "!", "?")) else text + "."


def _trim_summary(text: str) -> str:
    """Drop a trailing sentence that introduces a list the note cannot show."""
    text = " ".join(str(text).split())
    if text.endswith(":") and ". " in text:
        text = text.rsplit(". ", 1)[0] + "."
    return text


def _points(entries: list[dict[str, Any]]) -> str:
    if not entries:
        return "none"
    names = [f"{e['name']} ({e.get('type', 'real')})" for e in entries[:MAX_LISTED_POINTS]]
    more = len(entries) - MAX_LISTED_POINTS
    return ", ".join(names) + (f", and {more} more" if more > 0 else "")


def _what_it_does(document: dict[str, Any]) -> str:
    desc = document.get("description")
    if desc:
        return _sentence(desc)
    source = class_docs().get(document.get("cdl_class") or "", {})
    if source:
        return _sentence(_trim_summary(source.get("summary", "")) or source.get("description", ""))
    blocks = document.get("blocks", [])
    if len(blocks) == 1:
        cls = blocks[0]["class"]
        doc = class_docs().get(cls, {})
        return _sentence(_trim_summary(doc.get("summary", "")) or class_description(cls))
    classes = Counter(short_class(b["class"]).rsplit(".", 1)[-1] for b in blocks)
    top = ", ".join(f"{n} {c}" for c, n in classes.most_common(6))
    return _sentence(
        f"Generated summary: {len(blocks)} CDL blocks ({top}) read "
        f"{len(document.get('inputs', []))} input(s) and drive "
        f"{len(document.get('outputs', []))} output(s)"
    )


def _how_it_works(document: dict[str, Any], targets: dict[str, str]) -> list[str]:
    blocks = document.get("blocks", [])
    lines: list[str] = []
    if len(blocks) <= MAX_LISTED_BLOCKS:
        for b in blocks:
            cls = b["class"]
            target = targets.get(b["id"], "")
            arrow = f" -> {target}" if target else ""
            lines.append(f"- {b['id']}: {short_class(cls)}{arrow}. {class_description(cls)}")
        return lines
    # Large sequences: one line per (CDL class, kitControl target) with every
    # block id, so the block-to-kitControl mapping is kept for each block.
    groups: dict[tuple[str, str], list[str]] = {}
    for b in blocks:
        groups.setdefault((b["class"], targets.get(b["id"], "")), []).append(b["id"])
    order = Counter(b["class"] for b in blocks)
    for (cls, target), ids in sorted(groups.items(), key=lambda kv: (-order[kv[0][0]], kv[0])):
        arrow = f" -> {target}" if target else ""
        lines.append(
            f"- {len(ids)} x {short_class(cls)}{arrow} ({', '.join(ids)}). {class_description(cls)}"
        )
    return lines


def _fidelity_lines(diagnostics, policy: str) -> list[str]:
    non_stock = [d for d in diagnostics if d.fidelity.value != "stock"]
    # Blocks the importer leaves out of the archive (Utilities.Assert).
    dropped = [
        f"- Note: {d.block_id} ({short_class(d.cdl_class)}) -> no block. {_sentence(d.message)}"
        for d in diagnostics
        if d.niagara_target == "no block"
    ]
    header = [
        f"Terminology: see {GLOSSARY_DOC} (exact / approximate / simulation-only; "
        "station vs headless validation).",
    ]
    if not non_stock:
        return header + [
            "Export: every block is exact stock kitControl (no known stand-ins). "
            "Headless pybog replay uses the same stock graph.",
        ] + dropped
    blocking = [d for d in non_stock if d.blocking]
    lines: list[str] = header + dropped
    if blocking:
        lines.append(
            "APPROXIMATION: this wire sheet is NOT equivalent to the CDL sequence on a "
            "Niagara station. "
            f"{len(blocking)} block(s) use stock stand-ins, simulation-only blocks, or "
            "drop behavior; a commissioning export refuses this sequence."
        )
    for d in non_stock:
        tag = "Stand-in" if d.blocking else "Note"
        label = fidelity_label_for_export_diagnostic(d.fidelity.value)
        extra = ""
        if d.fidelity == Fidelity.SIMULATION_ONLY:
            extra = f" {SIMULATION_ONLY_DEFINITION}"
        elif d.fidelity in (
            Fidelity.OFFLINE_SUBSTITUTE,
            Fidelity.INITIAL_CONDITION,
            Fidelity.UNDEMONSTRATED,
            Fidelity.DROPPED_PARAMETER,
        ):
            extra = f" {APPROXIMATE_DEFINITION}"
        lines.append(
            f"- {tag}: {d.block_id} ({short_class(d.cdl_class)}) — {label}. "
            f"Exported target: {d.niagara_target}.{extra} {_sentence(d.message)}"
        )
    return lines


def build_dev_note(document: dict[str, Any], diagnostics, policy: str) -> str:
    """Return the note text (unwrapped) for one imported CDL document."""
    targets = {d.block_id: d.niagara_target for d in diagnostics}
    name = document.get("name", "CDL_Sequence")
    source_class = document.get("cdl_class")
    title = f"{name}: CDL sequence imported by PyBog ({policy} export)"
    lines = [title]
    if source_class:
        lines.append(f"Source class: {source_class}")
    prov = document.get("provenance") or {}
    if prov:
        lines.append(
            f"Flattened from Modelica Buildings Library {prov.get('buildings', '?')} with "
            f"modelica-json {prov.get('modelica_json', '?')}; parameters from "
            f"{prov.get('parameters', 'declared defaults')}."
        )
        if prov.get("placeholders"):
            lines.append(
                f"{len(prov['placeholders'])} parameter(s) had no value anywhere and use a "
                "placeholder; set them before commissioning."
            )
    lines += ["", "What it does:", _what_it_does(document), "", "How it works:"]
    lines += _how_it_works(document, targets)
    lines += [
        "",
        f"Inputs: {_points(document.get('inputs', []))}.",
        f"Outputs: {_points(document.get('outputs', []))}.",
        "",
    ]
    lines += _fidelity_lines(diagnostics, policy)
    # Simulator-only type names never appear in a saved archive, not even as text.
    return _SIM_TYPE.sub(
        lambda m: f"simulation-only CDL {m.group(1)} model",
        "\n".join(lines),
    )
