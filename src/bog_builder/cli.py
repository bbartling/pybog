"""``pybog`` command: a CXF or CDL-JSON file in, a Niagara ``.bog`` out.

::

    pybog convert Enable.jsonld -o enable.bog
    pybog convert Alarms.jsonld --param damPosHys=0.05 --policy commissioning
    pybog convert out/cxf/Buildings/Controls/OBC/ASHRAE/G36/Generic/TrimAndRespond.jsonld

A CXF file that is where modelica-json wrote it is read together with the files
of the classes it uses (``--cxf-dir`` names the directory when it is elsewhere).

The archive is written with stock blocks only. Findings that would stop a
``commissioning`` export are printed to stderr; under ``--policy commissioning``
they stop the export and no file is written.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from . import __version__
from .cdl import CommissioningExportError, ExportPolicy, cxf_to_cdl_document, import_cdl_json
from .cdl.export_policy import blocking

_CDL_CONTENT_KEYS = ("blocks", "inputs", "outputs", "connections")


def _parameter(text: str) -> tuple[str, Any]:
    name, sep, raw = text.partition("=")
    if not sep or not name:
        raise argparse.ArgumentTypeError(f"expected NAME=VALUE, got {text!r}")
    try:
        return name, json.loads(raw)
    except json.JSONDecodeError:
        return name, raw


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pybog",
        description="Translate CDL (ASHRAE 231) control sequences to Niagara .bog wire sheets.",
    )
    parser.add_argument("--version", action="version", version=f"pybog {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)
    convert = sub.add_parser(
        "convert",
        help="write a .bog from a CXF (JSON-LD) or CDL-JSON file",
        description="Write a .bog from modelica-json CXF output (-o cxf) or a CDL-JSON document.",
    )
    convert.add_argument("input", type=Path, help="CXF .jsonld or CDL-JSON .json file")
    convert.add_argument(
        "-o", "--output", type=Path, help="archive to write (default: the input name with .bog)"
    )
    convert.add_argument(
        "--format",
        choices=("auto", "cxf", "cdl"),
        default="auto",
        help="input format (default: cxf for a JSON-LD file, cdl otherwise)",
    )
    convert.add_argument(
        "--policy",
        choices=[p.value for p in ExportPolicy],
        default=ExportPolicy.EXPLORATORY.value,
        help="commissioning refuses a sequence whose archive is known to differ from the CDL",
    )
    convert.add_argument(
        "--param",
        action="append",
        type=_parameter,
        default=[],
        metavar="NAME=VALUE",
        help="value for a parameter of the CXF block (repeatable)",
    )
    convert.add_argument(
        "--cxf-dir",
        type=Path,
        metavar="DIR",
        help="directory modelica-json wrote the CXF files to, for the other classes the "
        "sequence uses (default: found from the path of the input file)",
    )
    convert.add_argument(
        "--no-note", action="store_true", help="leave the developer note off the wire sheet"
    )
    convert.add_argument(
        "--handle-base",
        type=lambda s: int(s, 0),
        default=0,
        metavar="N",
        help="offset Niagara h: handles (hex ok, e.g. 0x3000); use disjoint bases when "
        "pasting several archives into one station folder",
    )
    return parser


def _convert(args: argparse.Namespace) -> int:
    try:
        payload = json.loads(args.input.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"pybog: cannot read {args.input}: {exc}", file=sys.stderr)
        return 2
    if not isinstance(payload, dict):
        print(f"pybog: {args.input} is not a JSON object", file=sys.stderr)
        return 2
    fmt = args.format
    if fmt == "auto":
        fmt = "cxf" if "@graph" in payload or "@context" in payload else "cdl"
    if fmt == "cdl" and not payload.get("blocks"):
        print(f"pybog: {args.input} has no CDL blocks to convert", file=sys.stderr)
        return 1
    if args.param and fmt != "cxf":
        print("pybog: --param applies to CXF input only", file=sys.stderr)
        return 2
    if args.cxf_dir is not None and fmt != "cxf":
        print("pybog: --cxf-dir applies to CXF input only", file=sys.stderr)
        return 2
    output = args.output or args.input.with_suffix(".bog")
    options = {
        "policy": args.policy,
        "dev_note": not args.no_note,
        "handle_base": args.handle_base,
    }
    try:
        document = payload
        if fmt == "cxf":
            document = cxf_to_cdl_document(
                args.input, parameters=dict(args.param), cxf_dir=args.cxf_dir
            )
            if not any(document.get(key) for key in _CDL_CONTENT_KEYS):
                print(f"pybog: {args.input} has no CDL blocks to convert", file=sys.stderr)
                return 1
        builder = import_cdl_json(document, **options)
        builder.save(output)
    except CommissioningExportError as exc:
        print(f"pybog: {exc}", file=sys.stderr)
        return 1
    except KeyError as exc:
        print(f"pybog: cannot convert {args.input}: missing key {exc}", file=sys.stderr)
        return 1
    except (TypeError, ValueError) as exc:
        print(f"pybog: cannot convert {args.input}: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"pybog: cannot write {output}: {exc}", file=sys.stderr)
        return 2
    findings = blocking(builder.export_diagnostics)
    for finding in findings:
        print(finding, file=sys.stderr)
    blocks = len({d.block_id for d in builder.export_diagnostics})
    print(f"Wrote {output} ({blocks} CDL block(s))")
    if findings:
        print(f"{len(findings)} finding(s) above would stop a commissioning export.")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    return _convert(args)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
