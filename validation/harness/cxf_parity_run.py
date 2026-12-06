"""Run pybog vs obc normalized CDL graph parity over validation/cxf_parity/manifest.json."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

from bog_builder.cdl.cxf_graph import cxf_jsonld_to_graph
from validation.harness.compare_cxf_graph import GraphCompareResult, compare_cxf_graphs

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "validation" / "cxf_parity" / "manifest.json"
OBC_NORMALIZER = ROOT / "validation" / "obc" / "normalize_cxf_graph.mts"


@dataclass
class SequenceResult:
    sequence_id: str
    label: str
    cxf_path: str
    compare: GraphCompareResult
    pybog_block_count: int = 0
    obc_block_count: int = 0
    notes: list[str] = field(default_factory=list)


def _obc_graph(obc_root: Path, jsonld: Path) -> dict:
    env = {**os.environ, "OBC_ROOT": str(obc_root)}
    raw = subprocess.check_output(
        ["npx", "tsx", str(OBC_NORMALIZER), "--input", str(jsonld)],
        cwd=ROOT / "validation" / "obc",
        env=env,
        text=False,
    )
    return json.loads(raw)


def run_corpus(
    obc_root: Path,
    *,
  manifest_path: Path | None = None,
) -> list[SequenceResult]:
    manifest = json.loads((manifest_path or MANIFEST).read_text(encoding="utf-8"))
    cxf_base = obc_root / "cxf" / "modelica-buildings"
    results: list[SequenceResult] = []
    for entry in manifest["sequences"]:
        rel = entry["cxf"]
        jsonld = cxf_base / rel
        pybog = cxf_jsonld_to_graph(jsonld)
        obc = _obc_graph(obc_root, jsonld)
        compare = compare_cxf_graphs(pybog, obc)
        results.append(
            SequenceResult(
                sequence_id=entry["id"],
                label=entry.get("label", entry["id"]),
                cxf_path=rel,
                compare=compare,
                pybog_block_count=len(pybog.get("blocks") or []),
                obc_block_count=len(obc.get("blocks") or []),
            )
        )
    return results


def format_summary(results: list[SequenceResult]) -> str:
    exact = sum(1 for r in results if r.compare.match)
    lines = [
        "# CXF graph parity (pybog vs obc)",
        "",
        f"Exact matches: **{exact}/{len(results)}**",
        "",
        "| Sequence | Blocks (pybog/obc) | Result |",
        "| --- | --- | --- |",
    ]
    for r in results:
        status = "match" if r.compare.match else r.compare.summary()
        lines.append(
            f"| `{r.sequence_id}` | {r.pybog_block_count}/{r.obc_block_count} | {status} |"
        )
    mismatched = [r for r in results if not r.compare.match]
    if mismatched:
        lines.extend(["", "## Diffs", ""])
        for r in mismatched:
            lines.append(f"### `{r.sequence_id}` — {r.label}")
            lines.append("")
            for m in r.compare.mismatches[:40]:
                lines.append(f"- [{m.kind}] {m.message}")
            if len(r.compare.mismatches) > 40:
                lines.append(f"- … and {len(r.compare.mismatches) - 40} more")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    obc_root = os.environ.get("OBC_ROOT")
    if not obc_root:
        print("OBC_ROOT is required", file=sys.stderr)
        return 2
    results = run_corpus(Path(obc_root))
    summary_path = ROOT / "validation" / "cxf_parity" / "SUMMARY.md"
    summary_path.write_text(format_summary(results), encoding="utf-8")
    print(format_summary(results))
    return 0 if all(r.compare.match for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())