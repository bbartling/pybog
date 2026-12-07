"""CLI to dump normalized CDL graphs from CDL-JSON or CXF."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .cxf_importer import cxf_to_cdl_document
from .normalized_graph import dump_normalized_cdl_graph


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Dump a deterministic normalized CDL graph (blocks, parameters, connections)."
    )
    parser.add_argument(
        "input",
        type=Path,
        help="CDL-JSON (.json) or CXF JSON-LD (.json / .jsonld)",
    )
    parser.add_argument(
        "--format",
        choices=("auto", "cdl", "cxf"),
        default="auto",
        help="input format (default: auto from @graph)",
    )
    args = parser.parse_args(argv)
    payload = json.loads(args.input.read_text(encoding="utf-8"))
    fmt = args.format
    if fmt == "auto":
        fmt = "cxf" if isinstance(payload.get("@graph"), list) else "cdl"
    if fmt == "cxf":
        document = cxf_to_cdl_document(payload)
    else:
        document = payload
    sys.stdout.write(dump_normalized_cdl_graph(document))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())