#!/usr/bin/env python3
"""Generate .bog wire sheets from CDL-JSON sources under ``sources/``."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from bog_builder.bog_inspect import assert_valid_bog
from bog_builder.cdl import import_cdl_json
from bog_builder.cdl.validation_note import add_cross_engine_validation_note

HERE = Path(__file__).resolve().parent
SOURCES = HERE / "sources"
OUTPUT = HERE


def main() -> None:
    gen = HERE / "generate_elementary_sources.py"
    subprocess.run([sys.executable, str(gen)], check=True)

    json_files = sorted(SOURCES.rglob("*.json"))
    if not json_files:
        raise SystemExit(f"No JSON sources under {SOURCES}")

    for path in json_files:
        document = json.loads(path.read_text(encoding="utf-8"))
        rel = path.relative_to(SOURCES)
        out_bog = OUTPUT / rel.with_suffix(".bog")
        out_bog.parent.mkdir(parents=True, exist_ok=True)
        builder = import_cdl_json(document)
        add_cross_engine_validation_note(builder, rel)
        builder.save(str(out_bog))
        assert_valid_bog(out_bog)
        print(f"Wrote {out_bog.relative_to(HERE)}")


if __name__ == "__main__":
    main()