#!/usr/bin/env python3
"""Score contestant submissions through the 6-stage funnel."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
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
from bench.exportability import analyze_cxf  # noqa: E402
from bench.metrics import TASK_TOLERANCES, evaluate_task  # noqa: E402

try:
    from bog_builder import engineering as eng
except ImportError:
    eng = None  # type: ignore


STAGES = (
    "S1_check",
    "S2_cdl",
    "S3_simulate",
    "S4_behavior",
    "S5_export",
    "S6_exportability",
)
TASK_IDS = ("T1", "T2", "T3", "T4", "T5", "T6")
SKIP_COMPILER = "skipped: no compiler"


def _reference_source_hash(reference_root: Path, task: str) -> str:
    block = BLOCK[task]
    ref_mo = reference_root / "AIBench" / f"{block}.mo"
    return hashlib.sha256(ref_mo.read_bytes()).hexdigest() if ref_mo.is_file() else ""


def reference_trajectory_cache_key(reference_root: Path, task: str) -> str:
    """Cache key for reference CSV trajectories; changes when the reference block changes."""
    return f"{task}:{_reference_source_hash(reference_root, task)}"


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


def _stage_results(status: str, detail: str = "") -> dict[str, str]:
    return {"status": status, "detail": detail}


def _mark_remaining_not_run(row: dict[str, object], after_stage: str) -> None:
    try:
        idx = STAGES.index(after_stage) + 1
    except ValueError:
        return
    for stage in STAGES[idx:]:
        row["stages"][stage] = _stage_results("not_run")


def _prepare_modelica_tree(
    source_mo: Path,
    work: Path,
    reference_root: Path,
) -> Path:
    """Copy the reference Modelica tree and overlay one contestant block file."""
    target = work / "modelica"
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(reference_root, target)
    dest = target / "AIBench" / source_mo.name
    shutil.copy2(source_mo, dest)
    return dest


def _prepare_attempt_tree(
    attempt_dir: Path,
    work: Path,
    reference_root: Path,
) -> Path:
    """Overlay all block .mo files from an attempt folder; keep reference package.mo."""
    target = work / "modelica"
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(reference_root, target)
    aibench = target / "AIBench"
    block_dest: Path | None = None
    for mo in sorted(attempt_dir.glob("*.mo")):
        if mo.name == "package.mo":
            continue
        dest = aibench / mo.name
        shutil.copy2(mo, dest)
        if block_dest is None:
            block_dest = dest
    if block_dest is None:
        raise FileNotFoundError(f"no block .mo in {attempt_dir}")
    return block_dest


def _sanitize_path(label: str) -> str:
    return re.sub(r"[^\w.-]+", "_", label)


def score_one(
    task: str,
    attempt_label: str,
    source: Path,
    reference_root: Path,
    work: Path,
    ref_csv_cache: dict[str, Path],  # keyed by reference_trajectory_cache_key
    results_root: Path | None = None,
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

    if source.is_dir():
        if not any(p.name != "package.mo" for p in source.glob("*.mo")):
            for stage in STAGES:
                row["stages"][stage] = _stage_results("fail", "missing submission")
            return row
    elif not source.is_file():
        for stage in STAGES:
            row["stages"][stage] = _stage_results("fail", "missing submission")
        return row

    if not compiler_available():
        return row

    for sub in ("s1", "s2", "s3a", "s3b", "ref_ck", "ref_sim", "ref_tree"):
        (work / sub).mkdir(parents=True, exist_ok=True)

    try:
        if source.is_dir():
            contestant = _prepare_attempt_tree(source, work, reference_root)
        else:
            contestant = _prepare_modelica_tree(source, work, reference_root)
    except OSError as exc:
        row["stages"]["S1_check"] = _stage_results("fail", str(exc))
        _mark_remaining_not_run(row, "S1_check")
        return row

    write_bench(
        task,
        work / "modelica" / "AIBench" / f"{BENCH_META[task]['bench']}.mo",
    )

    s1 = eng.check_model(contestant, class_name, work / "s1")
    row["stages"]["S1_check"] = _stage_results(
        "pass" if s1["status"] == eng.PASS else "fail",
        (s1.get("diagnostics") or "")[-500:],
    )
    if s1["status"] != eng.PASS:
        _mark_remaining_not_run(row, "S1_check")
        return row

    s2 = eng.translate_cxf(contestant, work / "s2", class_name)
    row["stages"]["S2_cdl"] = _stage_results(
        "pass" if s2.get("cdl_status") == eng.PASS else "fail",
        (s2.get("diagnostics") or "")[-500:],
    )
    cxf_path: Path | None = Path(s2["cxf"]) if s2.get("cxf") else None
    if s2.get("cdl_status") != eng.PASS:
        _mark_remaining_not_run(row, "S2_cdl")
        return row

    bench_mo = work / "modelica" / "AIBench" / f"{BENCH_META[task]['bench']}.mo"
    b1 = eng.check_model(bench_mo, bench_class, work / "s3a")
    if b1["status"] != eng.PASS:
        row["stages"]["S3_simulate"] = _stage_results("fail", "bench checkModel failed")
        _mark_remaining_not_run(row, "S3_simulate")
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
        _mark_remaining_not_run(row, "S3_simulate")
        return row

    test_csv = Path(sim["result"])
    if results_root is not None and attempt_label != "reference":
        traj_dest = (
            results_root
            / "trajectories"
            / _sanitize_path(attempt_label)
        )
        traj_dest.mkdir(parents=True, exist_ok=True)
        shutil.copy2(test_csv, traj_dest / f"{task}.csv")

    ref_traj_file = (
        (results_root / "trajectories" / "reference" / f"{task}.csv")
        if results_root is not None
        else None
    )
    cache_key = reference_trajectory_cache_key(reference_root, task)
    if cache_key not in ref_csv_cache or not ref_csv_cache[cache_key].is_file():
        if ref_traj_file is not None and ref_traj_file.is_file():
            ref_csv_cache[cache_key] = ref_traj_file
        else:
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
            if ref_sim["status"] != eng.PASS:
                row["stages"]["S4_behavior"] = _stage_results("fail", "reference sim failed")
                _mark_remaining_not_run(row, "S4_behavior")
                return row
            ref_csv_cache[cache_key] = Path(ref_sim["result"])
            if ref_traj_file is not None:
                ref_traj_file.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ref_csv_cache[cache_key], ref_traj_file)
                ref_csv_cache[cache_key] = ref_traj_file

    tol = TASK_TOLERANCES[task]
    behavior = evaluate_task(task, ref_csv_cache[cache_key], test_csv, tol)
    row["stages"]["S4_behavior"] = _stage_results(
        "pass" if behavior["passed"] else "fail",
        json.dumps(behavior["metrics"]),
    )

    if cxf_path and cxf_path.is_file():
        archive = work / "export.bog"
        s5 = eng.export_bog(cxf_path, archive, {})
        row["stages"]["S5_export"] = _stage_results(
            "pass" if s5["status"] == eng.PASS else "fail",
            (s5.get("diagnostics") or "")[:300],
        )
        s6 = analyze_cxf(cxf_path)
        row["exportability"] = s6
        tier = s6.get("mapping_tiers") or {}
        row["stages"]["S6_exportability"] = _stage_results(
            "pass" if s6.get("commissioning_ok") else "fail",
            json.dumps(
                {
                    "tiers": tier,
                    "offline_only_classes": s6.get("offline_only_classes"),
                }
            ),
        )
    else:
        row["stages"]["S5_export"] = _stage_results("fail", "no cxf")
        row["stages"]["S6_exportability"] = _stage_results("fail", "no cxf")
    return row


def discover_submissions(root: Path) -> list[tuple[str, str, Path]]:
    """Return (model_id, task/label, path) where path is attempt folder or .mo file."""
    found: list[tuple[str, str, Path]] = []
    for model_dir in sorted(root.iterdir()):
        if not model_dir.is_dir():
            continue
        if model_dir.name.startswith("_"):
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
                block_mos = [p for p in folder.glob("*.mo") if p.name != "package.mo"]
                if block_mos:
                    found.append((model_id, f"{task}/{label}", folder))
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
                    args.results,
                )
            )

    for model_id, rel, source in discover_submissions(args.submissions):
        if args.model and model_id != args.model:
            continue
        task = rel.split("/")[0]
        label = rel.split("/")[1]
        with tempfile.TemporaryDirectory(prefix="aibench-") as tmp:
            work = Path(tmp)
            rows.append(
                score_one(
                    task,
                    f"{model_id}/{label}",
                    source,
                    args.reference,
                    work,
                    ref_cache,
                    args.results,
                )
            )

    out_json = args.results / "scores.json"
    out_json.write_text(json.dumps(rows, indent=2), encoding="utf-8")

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