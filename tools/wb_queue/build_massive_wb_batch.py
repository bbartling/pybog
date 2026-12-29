"""One-shot: dump every stock-saveable elementary + official CDL example as WB bogs.

    python tools/wb_queue/build_massive_wb_batch.py

Writes under:
  wb-batch-elementary/   one .bog per elementary JSON that saves
  wb-batch-g36/          one .bog per official G36 JSON that saves
  MANIFEST.md            counts + failures + receipts.json

Uses exploratory policy so approximate stand-ins still produce archives for AD checks.
"""

from __future__ import annotations

import json
import sys
from dataclasses import asdict
from pathlib import Path

_WB_QUEUE = Path(__file__).resolve().parent
if str(_WB_QUEUE) not in sys.path:
    sys.path.insert(0, str(_WB_QUEUE))

from paths import BOGS_FINAL, PYBOG
from wb_batch_core import BatchJob, FileReceipt, load_inventory, run_batch

if str(PYBOG) not in sys.path:
    sys.path.insert(0, str(PYBOG))

from bog_builder.bog_inspect import assert_valid_bog  # noqa: E402
from bog_builder.cdl import import_cdl_json  # noqa: E402

ROOT = BOGS_FINAL
INVENTORY = _WB_QUEUE / "massive_batch_inventory.json"


def _save(doc: dict, out: Path, handle_base: int) -> None:
    builder = import_cdl_json(doc, policy="exploratory", dev_note=True, handle_base=handle_base)
    builder.save(str(out))
    assert_valid_bog(out)


def batch_jobs(pybog_root: Path, root: Path, data: dict) -> list[BatchJob]:
    jobs: list[BatchJob] = []
    for batch in data["batches"]:
        jobs.append(
            BatchJob(
                name=str(batch["name"]),
                src_dirs=tuple(pybog_root / p for p in batch["src_dirs"]),
                out_dir=root / batch["out_dir"],
                handle_start=int(batch["handle_start"]),
                inventory=tuple(batch["inventory"]),
                prefix=str(batch.get("prefix") or ""),
            )
        )
    return jobs


def main(argv: list[str] | None = None) -> None:
    import argparse

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from bogcheck_nre import add_bogcheck_args, maybe_bogcheck  # noqa: WPS433

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--inventory",
        type=Path,
        default=INVENTORY,
        help="expected source inventory JSON (default: massive_batch_inventory.json)",
    )
    add_bogcheck_args(ap)
    args = ap.parse_args(argv)

    data = load_inventory(args.inventory.resolve())
    refusal = frozenset(data.get("refusal_allowlist") or [])
    all_ok: list[FileReceipt] = []
    all_bad: list[str] = []
    out_dirs: list[Path] = []
    for job in batch_jobs(PYBOG, ROOT, data):
        ok, bad = run_batch(job, save=_save, refusal_allowlist=refusal)
        all_ok.extend(ok)
        all_bad.extend(bad)
        out_dirs.append(job.out_dir)
    receipts_path = ROOT / "receipts.json"
    receipts_path.write_text(
        json.dumps([asdict(r) for r in all_ok], indent=2) + "\n",
        encoding="utf-8",
    )
    lines = [
        "# Massive Workbench batch",
        "",
        f"PyBog tip: run `git -C {PYBOG} rev-parse HEAD` when recording results.",
        "",
        f"## Total OK: **{len(all_ok)}** archives (`receipts.json` has sha256/handle/runtime)",
        "",
        "Paste in chunks (do not dump every file into one station folder — handles collide).",
        "",
        "### Failed to save (simulation-only / refused)",
    ]
    fail_lines = [f"- {n}" for n in all_bad] or ["- (none)"]
    lines.extend(fail_lines)
    lines.append("")
    (ROOT / "MANIFEST.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"TOTAL BOGS {len(all_ok)}; wrote MANIFEST.md and {receipts_path.name}")

    code = maybe_bogcheck(out_dirs, mode=args.bogcheck, niagara_home=args.niagara_home)
    if code != 0:
        raise SystemExit(code)


if __name__ == "__main__":
    main()