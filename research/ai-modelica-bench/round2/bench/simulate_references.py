#!/usr/bin/env python3
"""Simulate Round 2 reference wrappers; write trajectories and reference_manifest.json."""

from __future__ import annotations

import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

_ROUND2 = Path(__file__).resolve().parents[1]
_AIM_BENCH = _ROUND2.parent
_ROUND2_BENCH = Path(__file__).resolve().parent
for path in (_AIM_BENCH, _ROUND2_BENCH):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from config import BENCH_META, BLOCK, PACKAGE, TASK_IDS  # noqa: E402
from driver_gen_r2 import write_bench  # noqa: E402

try:
    from bog_builder import engineering as eng
except ImportError:
    print("Install pybog (pip install -e .) or run inside pybog-toolchain with PYBOG_IN_TOOLCHAIN=1", file=sys.stderr)
    raise SystemExit(1)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _collect_source_hashes(reference_root: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for mo in sorted((reference_root / PACKAGE).glob("*.mo")):
        out[mo.name] = _sha256(mo)
    for name in ("config.py", "driver_gen_r2.py", "trajectories_r2.py", "metrics_r2.py"):
        p = _ROUND2_BENCH / name
        if p.is_file():
            out[f"bench/{name}"] = _sha256(p)
    return out


def main() -> int:
    reference_root = _ROUND2 / "reference"
    results_root = _ROUND2 / "results"
    traj_dir = results_root / "trajectories" / "reference"
    traj_dir.mkdir(parents=True, exist_ok=True)

    if not eng.in_toolchain() and not eng.compiler_available():
        print("No OpenModelica/Docker toolchain available", file=sys.stderr)
        return 2

    manifest: dict[str, object] = {
        "schema": "ai-modelica-bench-round2-reference/1",
        "toolchain": {
            "image": eng.image_reference() if hasattr(eng, "image_reference") else None,
            "image_digest": eng.image_digest(eng.image_reference()) if eng.image_present(eng.image_reference()) else None,
            "openmodelica": "1.26.3",
            "buildings": "14.0.0",
            "profile": "buildings14",
        },
        "sources_sha256": _collect_source_hashes(reference_root),
        "tasks": {},
    }

    failures: list[str] = []
    for task in TASK_IDS:
        block = BLOCK[task]
        meta = BENCH_META[task]
        bench_class = f"{PACKAGE}.{meta['bench']}"
        with tempfile.TemporaryDirectory(prefix="aibench-r2-ref-") as tmp:
            work = Path(tmp)
            tree = work / "modelica"
            shutil.copytree(reference_root, tree)
            bench_mo = tree / PACKAGE / f"{meta['bench']}.mo"
            write_bench(task, bench_mo)
            (work / "ck").mkdir(parents=True, exist_ok=True)
            (work / "sim").mkdir(parents=True, exist_ok=True)
            ck = eng.check_model(bench_mo, bench_class, work / "ck")
            if ck["status"] != eng.PASS:
                failures.append(f"{task} checkModel: {(ck.get('diagnostics') or '')[-400:]}")
                continue
            sim = eng.simulate_model(
                bench_mo,
                bench_class,
                work / "sim",
                stop_time=float(meta["stop"]),
                intervals=int(meta["intervals"]),
            )
            if sim["status"] != eng.PASS:
                failures.append(f"{task} simulate: {(sim.get('diagnostics') or '')[-400:]}")
                continue
            dest = traj_dir / f"{task}.csv"
            shutil.copy2(sim["result"], dest)
            manifest["tasks"][task] = {
                "bench_class": bench_class,
                "block_class": f"{PACKAGE}.{block}",
                "rows": sim.get("rows"),
                "trajectory": f"results/trajectories/reference/{task}.csv",
                "trajectory_sha256": _sha256(dest),
            }

    # Pin digest from repo manifest when host-side docker used a released image.
    repo_root = _ROUND2.parents[2]
    lock_path = repo_root / "pybog-toolchain.json"
    if lock_path.is_file():
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        manifest["toolchain"]["release_manifest"] = str(lock_path.relative_to(repo_root))
        manifest["toolchain"]["image_digest"] = lock.get("image_digest")

    out_manifest = results_root / "reference_manifest.json"
    out_manifest.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out_manifest}")
    if failures:
        print("Failures:", file=sys.stderr)
        for line in failures:
            print(f"  - {line}", file=sys.stderr)
        return 1
    print("All reference simulations passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())