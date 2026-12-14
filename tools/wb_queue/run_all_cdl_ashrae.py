"""Build + HandleAudit + BogCheck for every stock-saveable CDL / ASHRAE G36 archive.

This is the full coverage runner. ``build_all_packets.py`` is the smaller
Workbench punchlist (timing probes). This script also rebuilds:

  - every elementary CDL JSON that saves to stock kitControl
  - every official ASHRAE G36 sequence that saves (simulation-only refused)
  - composed / making_cdl playgrounds

Usage (from pybog repo or via bogs-final shim):

    python tools/wb_queue/run_all_cdl_ashrae.py
    python C:\\Users\\ben\\Documents\\bogs-final\\run_all_cdl_ashrae.py

Not every CDL class can be archived: offline-only / cdlSim blocks are refused at
save() and listed in MANIFEST.md failures.
"""

from __future__ import annotations

import sys
from pathlib import Path

_WB_QUEUE = Path(__file__).resolve().parent
if str(_WB_QUEUE) not in sys.path:
    sys.path.insert(0, str(_WB_QUEUE))

from paths import BOGS_FINAL, PYBOG

ROOT = BOGS_FINAL
if str(PYBOG) not in sys.path:
    sys.path.insert(0, str(PYBOG))


def main(argv: list[str] | None = None) -> None:
    import argparse

    from bogcheck_nre import add_bogcheck_args, maybe_bogcheck
    from handle_audit import audit_handle_collisions

    ap = argparse.ArgumentParser(description=__doc__)
    g = ap.add_mutually_exclusive_group()
    g.add_argument(
        "--punchlist-only",
        action="store_true",
        help="Only rebuild Workbench timing punchlists (build_all_packets)",
    )
    g.add_argument(
        "--massive-only",
        action="store_true",
        help="Only rebuild elementary + official G36 + composed batches",
    )
    add_bogcheck_args(ap)
    args = ap.parse_args(argv)

    targets: list[Path] = []

    if not args.massive_only:
        from build_all_packets import main as punchlist_main

        punch_argv = ["--no-bogcheck"]
        if args.niagara_home:
            punch_argv += ["--niagara-home", args.niagara_home]
        try:
            punchlist_main(punch_argv)
        except SystemExit as exc:
            if exc.code not in (0, None):
                raise
        for p in sorted(ROOT.glob("wb-punchlist-*")):
            if p.is_dir():
                targets.append(p)
        # Archived copies of the same punchlists (historical WB pass) reuse the
        # same handle_base ranges — do not audit them together with living folders.

    if not args.punchlist_only:
        from build_massive_wb_batch import main as massive_main

        mass_argv = ["--no-bogcheck"]
        if args.niagara_home:
            mass_argv += ["--niagara-home", args.niagara_home]
        try:
            massive_main(mass_argv)
        except SystemExit as exc:
            if exc.code not in (0, None):
                raise
        for name in ("wb-batch-elementary", "wb-batch-g36", "wb-batch-composed"):
            targets.append(ROOT / name)

    living = [t for t in targets if t.is_dir() and any(t.glob("*.bog"))]
    clashes = audit_handle_collisions(living, label="HandleAudit (ALL CDL/ASHRAE this run)")
    if clashes:
        raise SystemExit(
            f"HandleAudit FAIL — {len(clashes)} shared h: handle(s). "
            "Fix handle_base before Workbench paste."
        )

    code = maybe_bogcheck(living, mode=args.bogcheck, niagara_home=args.niagara_home)
    if code != 0:
        raise SystemExit(code)
    print("==== run_all_cdl_ashrae: OK ====")


if __name__ == "__main__":
    main()
