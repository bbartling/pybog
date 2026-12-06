#!/usr/bin/env python3
"""Write CXF JSON-LD fixtures for the G36 example corpus (see tools/cxf/pins.json).

Fixtures are produced from the flat CDL-JSON under ``examples/cdl_bogs/sources/g36``
using the same graph shape as modelica-json ``-o cxf --elementary`` (via
``validation.harness.cdl_to_cxf``). Regenerate after changing a G36 CDL source:

    python tools/cxf/generate_g36_cxf_fixtures.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO))

from validation.harness.cdl_to_cxf import cdl_document_to_cxf  # noqa: E402

G36 = REPO / "examples" / "cdl_bogs" / "sources" / "g36"
OUT = REPO / "examples" / "cdl_bogs" / "sources" / "cxf" / "g36"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    paths = sorted(G36.glob("*.json"))
    if not paths:
        raise SystemExit(f"No sources in {G36}")
    for path in paths:
        doc = json.loads(path.read_text(encoding="utf-8"))
        case_id = path.stem
        cxf = cdl_document_to_cxf(doc, case_id=case_id)
        out = OUT / f"{case_id}.jsonld"
        out.write_text(json.dumps(cxf, indent=2) + "\n", encoding="utf-8")
        print(out.relative_to(REPO))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())