#!/usr/bin/env python3
"""Generate .bog wire sheets from CDL-JSON sources in ``sources/``."""

from __future__ import annotations

import json
from pathlib import Path

from bog_builder.bog_inspect import assert_valid_bog
from bog_builder.cdl import import_cdl_json

HERE = Path(__file__).resolve().parent
SOURCES = HERE / "sources"
OUTPUT = HERE


def main() -> None:
    json_files = sorted(SOURCES.glob("*.json"))
    if not json_files:
        raise SystemExit(f"No JSON sources in {SOURCES}")

    for path in json_files:
        document = json.loads(path.read_text(encoding="utf-8"))
        builder = import_cdl_json(document)
        out_bog = OUTPUT / f"{path.stem}.bog"
        builder.save(str(out_bog))
        assert_valid_bog(out_bog)
        print(f"Wrote {out_bog.name}")


if __name__ == "__main__":
    main()