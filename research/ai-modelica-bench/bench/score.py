#!/usr/bin/env python3
"""Score contestant submissions through the 5-stage funnel."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]
_BENCH = Path(__file__).resolve().parents[1]
if str(_BENCH) not in sys.path:
    sys.path.insert(0, str(_BENCH))

from bench.driver_gen import BENCH_META, BLOCK, write_bench  # noqa: E402
from bench.metrics import TASK_TOLERANCES, evaluate_task  # noqa: E402

try:
    from bog_builder import engineering as eng
except ImportError:
    eng = None  # type: ignore


STAGES = ("S1_check", "S2_cdl", "S3_simulate", "S4_behavior", "S5_export")
TASK_IDS = ("T1", "T2", "T3", "T4", "T5", "T6")
SKIP_COMPILER = "skipped: no compiler"


def compiler_available() -> bool:
    if eng is None:
        return False
    if eng.in_toolchain():
        return True
    if shutil.which("omc"):
        return True
    image = os.environ.get("PYBOG_TOOLCHAIN_IMAGE") or (
        eng.image_reference() if eng else ""
    )
    if shutil.which("docker") and image and eng and eng.image_present(image):
        return True
    return False


def _docker_run(cmd: list[str], mounts: dict[Path, str], env: dict[str, str] | None = None) -> int:
    image = eng.image_reference()
    argv = ["docker", "run", "--rm", "--network", "none"]
    for src, mode in mounts.items():
        argv += ["-v", f"{src.resolve()}:{mode}"]
    argv += ["-e", "PYBOG_IN_TOOLCHAIN=1"]
    if env:
        for key, value in env.items():
            argv += ["-e", f"{key}={value}"]
    argv += [image] + cmd
    return subprocess.run(argv, check=False).returncode


def _prepare_modelica_tree(
    source_mo: Path,
    work: Path,
    reference_root: Path,
) -> Path:
    """Copy the reference Modelica tree and overlay the contestant block."""
    target = work / "modelica"
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(reference_root, target)
    dest = target / "AIBench" / source_mo.name
    shutil.copy2(source_mo, dest)
    return dest


def _stage_results(status: str, detail: str = "") -> dict[str, str]:
    return {"status": status, "detail": detail}


def score_one(
    task: str,
    attempt_label: str,
    mo_path: Path,
    reference_root: Path,
    work: Path,
    ref_csv_cache: dict[str, Path],
) -> dict[str, object]:
    block = BLOCK[task]
    class_name = f"AIBench.{block}"
    bench_class = f"AIBench.{BENCH_META[task]['bench']}"
    meta = BENCH_META[task]
    pending = SKIP_COMPILER if not compiler_available() else "not_run"
    row: dict[str, object] = {
        "task": task,
        "attempt": attempt_label,
        "class": class_name,
        "stages": {s: _stage_results(pending) for s in STAGES},
    }
    if not mo_path.is_file():
        for stage in STAGES:
            row["stages"][stage] = _stage_results("fail", "missing submission")
        return row

    if not compiler_available():
        return row

    for sub in ("s1", "s2", "s3a", "s3b", "ref_ck", "ref_sim", "ref_tree"):
        (work / sub).mkdir(parents=True, exist_ok=True)

    contestant = _prepare_modelica_tree(mo_path, work, reference_root)
    bench_mo = write_bench(task, work / "modelica" / "AIBench" / f"{BENCH_META[task]['bench']}.mo")

    # S1
    s1 = eng.check_model(contestant, class_name, work / "s1")
    row["stages"]["S1_check"] = _stage_results(
        "pass" if s1["status"] == eng.PASS else "fail",
        (s1.get("diagnostics") or "")[-500:],
    )
    if s1["status"] != eng.PASS:
        return row

    s2 = eng.translate_cxf(contestant, work / "s2", class_name)
    row["stages"]["S2_cdl"] = _stage_results(
        "pass" if s2.get("cdl_status") == eng.PASS else "fail",
        (s2.get("diagnostics") or "")[-500:],
    )
    if s2.get("cdl_status") != eng.PASS:
        return row

    b1 = eng.check_model(bench_mo, bench_class, work / "s3a")
    if b1["status"] != eng.PASS:
        row["stages"]["S3_simulate"] = _stage_results("fail", "bench checkModel failed")
        return row
    sim = eng.simulate_model(
        bench_mo,
        bench_class,
        work / "s3b",
        stop_time=float(meta["stop"]),
        intervals=int(meta["intervals"]),
    )
    row["stages"]["S3_simulate"] = _stage_results(
        "pass" if sim["status"] == eng.PASS else "fail",
        f"rows={sim.get('rows')}",
    )
    if sim["status"] != eng.PASS:
        return row

    test_csv = Path(sim["result"])
    if task not in ref_csv_cache:
        ref_mo = reference_root / "AIBench" / f"{block}.mo"
        _prepare_modelica_tree(ref_mo, work / "ref_tree", reference_root)
        bench_ref = write_bench(
            task,
            work / "ref_tree" / "modelica" / "AIBench" / f"{BENCH_META[task]['bench']}.mo",
        )
        eng.check_model(bench_ref, bench_class, work / "ref_ck")
        ref_sim = eng.simulate_model(
            bench_ref,
            bench_class,
            work / "ref_sim",
            stop_time=float(meta["stop"]),
            intervals=int(meta["intervals"]),
        )
        ref_csv_cache[task] = Path(ref_sim["result"])

    tol = TASK_TOLERANCES[task]
    outputs = list(tol["outputs"])
    behavior = evaluate_task(task, ref_csv_cache[task], test_csv, tol)
    row["stages"]["S4_behavior"] = _stage_results(
        "pass" if behavior["passed"] else "fail",
        json.dumps(behavior["metrics"]),
    )

    cxf = s2.get("cxf")
    if cxf:
        archive = work / "export.bog"
        s5 = eng.export_bog(Path(cxf), archive, {})
        row["stages"]["S5_export"] = _stage_results(
            "pass" if s5["status"] == eng.PASS else "fail",
            s5.get("diagnostics", "")[:300],
        )
    else:
        row["stages"]["S5_export"] = _stage_results("fail", "no cxf")
    return row


def discover_submissions(root: Path) -> list[tuple[str, str, Path]]:
    found: list[tuple[str, str, Path]] = []
    for model_dir in sorted(root.iterdir()):
        if not model_dir.is_dir():
            continue
        if model_dir.name.startswith("_") and model_dir.name != "_example":
            continue
        model_id = model_dir.name
        for task_dir in sorted(model_dir.iterdir()):
            if not task_dir.is_dir():
                continue
            task = task_dir.name.upper()
            if not task.startswith("T"):
                continue
            for label in ("attempt_0", "final"):
                folder = task_dir / label
                if not folder.is_dir():
                    continue
                mos = list(folder.glob("*.mo"))
                if mos:
                    found.append((model_id, f"{task}/{label}", mos[0]))
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--submissions",
        type=Path,
        default=_BENCH / "submissions",
        help="Submissions root",
    )
    parser.add_argument(
        "--reference",
        type=Path,
        default=_BENCH / "reference",
        help="Reference Modelica package",
    )
    parser.add_argument(
        "--results",
        type=Path,
        default=_BENCH / "results",
        help="Write scores.json and scores.csv",
    )
    parser.add_argument("--model", help="Limit to one model id")
    args = parser.parse_args()

    if eng is None:
        print("pybog not installed; stages will be skipped", file=sys.stderr)

    args.results.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, object]] = []
    ref_cache: dict[str, Path] = {}

    # Always score reference-as-gold for sanity
    for task in TASK_IDS:
        ref_mo = args.reference / "AIBench" / f"{BLOCK[task]}.mo"
        with tempfile.TemporaryDirectory(prefix="aibench-") as tmp:
            work = Path(tmp)
            rows.append(
                score_one(
                    task,
                    "reference",
                    ref_mo,
                    args.reference,
                    work,
                    ref_cache,
                )
            )

    for model_id, rel, mo in discover_submissions(args.submissions):
        if args.model and model_id != args.model:
            continue
        task = rel.split("/")[0]
        label = rel.split("/")[1]
        with tempfile.TemporaryDirectory(prefix="aibench-") as tmp:
            work = Path(tmp)
            rows.append(score_one(task, f"{model_id}/{label}", mo, args.reference, work, ref_cache))

    out_json = args.results / "scores.json"
    out_json.write_text(json.dumps(rows, indent=2), encoding="utf-8")

    import csv

    csv_path = args.results / "scores.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["task", "attempt", *STAGES])
        for row in rows:
            stages = row["stages"]
            writer.writerow(
                [
                    row["task"],
                    row["attempt"],
                    *[stages[s]["status"] for s in STAGES],
                ]
            )
    print(f"Wrote {csv_path} and {out_json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())