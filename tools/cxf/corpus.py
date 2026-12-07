#!/usr/bin/env python3
"""Real modelica-json CXF output, and what ``import_cxf`` does with it.

``collect``
    Copy the files of the named classes, and of every class, enumeration and
    constant package they use, from a directory modelica-json wrote to another
    directory. The files are copied as they are. The README of
    ``tests/fixtures/cxf_corpus/`` has the commands that filled it::

        python tools/cxf/corpus.py collect --from OUT/cxf --to DIR CLASS [CLASS ...]

``sweep``
    Run ``import_cxf`` on every sequence under a directory modelica-json wrote,
    save each archive, and print how many are written, how many are refused
    and why::

        python tools/cxf/corpus.py sweep OUT/cxf

``report``
    Sweep the committed corpus and write ``docs/cxf-corpus.md``::

        python tools/cxf/corpus.py report
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

from bog_builder.cdl.cxf_importer import CxfImportError, import_cxf, read_cxf

REPO = Path(__file__).resolve().parents[2]
CORPUS = REPO / "tests" / "fixtures" / "cxf_corpus"
REPORT = REPO / "docs" / "cxf-corpus.md"
OBC = "Buildings.Controls.OBC."
WRITTEN = "archive written"
AS_WRITTEN = "as written"
WITH_PARAMETERS = "with parameters"

_DOTTED = re.compile(r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+")


def class_of(path: Path, root: Path) -> str:
    """Class a file describes, from its path under the directory (``A/B/C.jsonld`` is ``A.B.C``)."""
    parts = path.relative_to(root).with_suffix("").parts
    return ".".join(parts[:-1] if parts[-1] == "package" else parts)


def _files_of(name: str, root: Path) -> list[Path]:
    base = root.joinpath(*name.split("."))
    candidates = (base.with_name(base.name + ".jsonld"), base / "package.jsonld")
    return [path for path in candidates if path.is_file()]


def _referenced_names(document: dict[str, Any]) -> set[str]:
    """Dotted names in the values and ``if`` conditions of a file."""
    names: set[str] = set()
    for node in document.get("@graph") or []:
        for key, value in node.items() if isinstance(node, dict) else ():
            if key.endswith((":value", ":conditionalExpression")) and isinstance(value, str):
                names.update(_DOTTED.findall(value))
    return names


def closure(root: Path, classes: list[str]) -> list[Path]:
    """Files of ``classes`` and of everything they use, found under ``root``."""
    found: dict[Path, None] = {}
    pending = list(classes)
    seen: set[str] = set()
    while pending:
        name = pending.pop()
        if name in seen:
            continue
        seen.add(name)
        for path in _files_of(name, root):
            found[path] = None
            document = json.loads(path.read_text(encoding="utf-8"))
            if is_sequence(path, root):  # what is inside an elementary block is not needed
                pending.extend(block.cdl_class for block in read_cxf(path, cxf_dir=root).blocks)
            # ``Types.Kind.literal`` names the file of ``Types.Kind``.
            pending.extend(name.rpartition(".")[0] for name in _referenced_names(document))
    return sorted(found)


def is_sequence(path: Path, root: Path) -> bool:
    """A file that describes a block made of other blocks (not a CDL elementary block)."""
    try:
        sequence = read_cxf(path, cxf_dir=root)
    except CxfImportError:
        return False
    kind = str(sequence.root.get("@type", "")).rpartition(":")[2].rpartition("#")[2]
    return kind == "Block" and bool(sequence.blocks)


def _reason(exc: Exception) -> str:
    """One line for each kind of refusal: no instance names, no values."""
    text = str(exc).splitlines()[0]
    for pattern, reason in (
        (r"conditional component\(s\) cannot be evaluated.*No value for", "an `if` condition needs a parameter that has no value"),
        (r"conditional component\(s\) cannot be evaluated", "an `if` condition cannot be read"),
        (r"array instance\(s\) are not expanded", "array instances (`blk[n]`)"),
        (r"does not exist", "a class the sequence uses is not in the directory"),
        (r"Multiple drivers", "an input with more than one driver"),
        (r"that nothing drives", "a connector of an inner sequence that nothing drives"),
        (r"No mapping for CDL class", "a CDL block with no kitControl mapping"),
        (r"A parameter value must be|not a Boolean value|not an integer", "a parameter that has no value"),
        (r"has no stock kitControl block", "an output with no stock kitControl block"),
        (r"non-stock Niagara types", "a source block that has no stock kitControl block"),
    ):
        if re.search(pattern, text):
            return reason
    return re.sub(r"'[^']*'", "'...'", text)[:100]


def sweep(root: Path, parameters: dict[str, dict[str, Any]] | None = None) -> dict[str, Any]:
    """Import every sequence under ``root`` and save its archive.

    ``parameters`` are values by class name. A sequence counts as written only
    when ``import_cxf(...).save(...)`` succeeds: an import whose blocks cannot
    be saved as stock kitControl is a refusal.
    """
    files = sorted(root.rglob("*.jsonld"), key=lambda p: p.relative_to(root).as_posix())
    rows = []
    with tempfile.TemporaryDirectory() as scratch:
        archive = Path(scratch) / "sequence.bog"
        for path in files:
            if not is_sequence(path, root):
                continue
            cdl_class = class_of(path, root)
            row: dict[str, Any] = {"class": cdl_class}
            given = (parameters or {}).get(cdl_class)
            for label, values in ((AS_WRITTEN, None), (WITH_PARAMETERS, given)):
                if label == WITH_PARAMETERS and values is None:
                    continue
                try:
                    builder = import_cxf(path, parameters=values, cxf_dir=root)
                    row.setdefault("built", True)
                    builder.save(str(archive))
                    row[label] = WRITTEN
                except ValueError as exc:
                    row.setdefault("built", False)
                    row[label] = _reason(exc)
            rows.append(row)
    return {"files": len(files), "rows": rows}


def _summary(result: dict[str, Any]) -> tuple[int, int, Counter]:
    rows = result["rows"]
    written = sum(row[AS_WRITTEN] == WRITTEN for row in rows)
    refused = Counter(row[AS_WRITTEN] for row in rows if row[AS_WRITTEN] != WRITTEN)
    return len(rows), written, refused


def render_sweep(root: Path, result: dict[str, Any]) -> str:
    sequences, written, refused = _summary(result)
    lines = [
        f"{root}: {result['files']} .jsonld files, {sequences} sequences, "
        f"{result['files'] - sequences} other files (elementary blocks, packages, enumerations)",
        f"  import_cxf builds the file as it is: {sum(row['built'] for row in result['rows'])}",
        f"  and the archive is written: {written}",
        f"  refused: {sequences - written}",
    ]
    lines += [f"    {count:4d}  {reason}" for reason, count in refused.most_common()]
    return "\n".join(lines) + "\n"


def corpus_manifest() -> dict[str, Any]:
    return json.loads((CORPUS / "corpus.json").read_text(encoding="utf-8"))


def render_report() -> str:
    lines = [
        "# CXF corpus",
        "",
        "Generated by `python tools/cxf/corpus.py report`; do not edit by hand.",
        "",
        "`tests/fixtures/cxf_corpus/` holds modelica-json CXF output as it was written, in the two "
        "forms modelica-json has used. `tests/cdl/test_cxf_corpus.py` runs `import_cxf` on it in "
        "the test job. Where the files come from is in the "
        "[corpus README](../tests/fixtures/cxf_corpus/README.md).",
        "",
        "A sequence is a file whose block is made of other blocks; the other files are the "
        "elementary blocks, constant packages and enumerations the sequences use. `import_cxf` "
        "reads a sequence together with those files. A sequence is counted when `import_cxf` "
        "builds it and the `.bog` is saved. That is an archive-level result only: it does not "
        "show station behavior.",
        "",
    ]
    for form, entry in corpus_manifest().items():
        root = CORPUS / form
        parameters = {name: seq.get("parameters") for name, seq in entry["sequences"].items()}
        parameters = {name: values for name, values in parameters.items() if values}
        result = sweep(root, parameters)
        sequences, written, _ = _summary(result)
        lines += [
            f"## `{form}`",
            "",
            entry["form"],
            "",
            "| | Count |",
            "| --- | ---: |",
            f"| `.jsonld` files | {result['files']} |",
            f"| Sequences | {sequences} |",
            f"| Archive written from the file as it is | {written} |",
            f"| Archive written once the listed parameters are given | "
            f"{sum(row.get(WITH_PARAMETERS) == WRITTEN for row in result['rows'])} |",
            "",
            "| Sequence | As written | With parameters |",
            "| --- | --- | --- |",
        ]
        for row in result["rows"]:
            given = parameters.get(row["class"])
            listed = ", ".join(f"`{k}={json.dumps(v)}`" for k, v in (given or {}).items())
            with_parameters = f"{row[WITH_PARAMETERS]} ({listed})" if given else ""
            lines.append(
                f"| `{row['class'].replace(OBC, '')}` | {row[AS_WRITTEN]} | {with_parameters} |"
            )
        lines.append("")
    return "\n".join(lines)


def cmd_collect(args: argparse.Namespace) -> int:
    source, target = Path(args.source), Path(args.to)
    files = closure(source, args.classes)
    missing = [name for name in args.classes if not _files_of(name, source)]
    if missing:
        print(f"not found under {source}: {', '.join(missing)}", file=sys.stderr)
        return 1
    for path in files:
        destination = target / path.relative_to(source)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, destination)
    print(f"copied {len(files)} file(s) to {target}")
    return 0


def cmd_sweep(args: argparse.Namespace) -> int:
    root = Path(args.directory)
    print(render_sweep(root, sweep(root)), end="")
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    REPORT.write_text(render_report(), encoding="utf-8", newline="\n")
    print(f"wrote {REPORT.relative_to(REPO)}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    collect = sub.add_parser("collect", help="copy classes and what they use out of modelica-json output")
    collect.add_argument("--from", dest="source", required=True, help="directory modelica-json wrote")
    collect.add_argument("--to", required=True, help="directory to copy to")
    collect.add_argument("classes", nargs="+", metavar="CLASS")
    collect.set_defaults(run=cmd_collect)
    sweep_parser = sub.add_parser("sweep", help="import every sequence under a directory")
    sweep_parser.add_argument("directory")
    sweep_parser.set_defaults(run=cmd_sweep)
    report = sub.add_parser("report", help="write docs/cxf-corpus.md from the committed corpus")
    report.set_defaults(run=cmd_report)
    args = parser.parse_args(argv)
    return args.run(args)


if __name__ == "__main__":
    raise SystemExit(main())
