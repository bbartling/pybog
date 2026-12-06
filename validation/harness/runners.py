"""Run CDL cases through PyBog, Open Control Engine, and obc translators."""

from __future__ import annotations

import json
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from bog_builder.cdl import graph_from_builder, import_cdl_json

from .oce_errors import format_oce_error
from .oce_lbnl import run_oce_lbnl
from .pybog_lbnl import run_pybog_lbnl
from .reference import parse_reference, summarize_signal_match

VALIDATION_ROOT = Path(__file__).resolve().parent.parent


def ROOT_REL(rel: str) -> Path:
    path = Path(rel)
    if path.is_absolute():
        return path
    return (VALIDATION_ROOT.parent / path).resolve() if rel.startswith("examples/") else (
        VALIDATION_ROOT / rel
    )


@dataclass
class ImplResult:
    status: str  # pass | fail | unverified | unsupported | skip | error
    max_error: float | None = None
    detail: str = ""
    matched: int | None = None
    points: int | None = None


def _run_pybog_step(fixture_path: Path) -> ImplResult:
    payload = json.loads(fixture_path.read_text(encoding="utf-8"))
    tolerance = float(payload.get("tolerance", 1e-9))
    builder = import_cdl_json(payload["cdl_document"])
    graph = graph_from_builder(builder)
    max_err = 0.0
    total = 0
    failed = 0
    for step in payload["steps"]:
        outputs = graph.step(step["inputs"])
        for signal, expected in step["expected"].items():
            total += 1
            actual = outputs[signal]
            if isinstance(expected, bool):
                ok = bool(actual) is expected
                err = 0.0 if ok else 1.0
            else:
                err = abs(float(actual) - float(expected))
                ok = err <= tolerance
            max_err = max(max_err, err)
            failed += 0 if ok else 1
    if failed:
        return ImplResult("fail", max_error=max_err, detail=f"{failed}/{total} steps failed")
    return ImplResult("pass", max_error=max_err, matched=total, points=total)


def _run_obc_lbnl(
    *,
    obc_root: Path,
    model: str,
    reference: Path,
    signals: list[str],
    dt: float,
    tol: float,
) -> ImplResult:
    script = VALIDATION_ROOT / "obc" / "compare.mjs"
    if not script.is_file():
        return ImplResult("error", detail="obc compare.mjs missing")
    out_dir = obc_root / "out"
    if not out_dir.is_dir():
        return ImplResult("error", detail=f"obc out/ not found under {obc_root}")
    cmd = [
        "node",
        str(script),
        "--obc-root",
        str(obc_root),
        "--model",
        model,
        "--reference",
        str(reference),
        "--signals",
        ",".join(signals),
        "--dt",
        str(dt),
        "--tol",
        str(tol),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode == 2:
        return ImplResult("error", detail=proc.stderr.strip() or proc.stdout.strip())
    report = None
    # Official validation models may print Utilities.Assert messages before the JSON report.
    for line in reversed(proc.stdout.strip().splitlines()):
        try:
            report = json.loads(line)
            break
        except json.JSONDecodeError:
            continue
    if not isinstance(report, dict):
        return ImplResult("error", detail=proc.stdout[:500] or proc.stderr[:500])
    matched = 0
    points = 0
    worst = 0.0
    for signal in signals:
        stats = report.get(signal, {})
        matched += int(stats.get("matched", 0))
        points += int(stats.get("points", 0))
        mismatch = stats.get("firstMismatch")
        if mismatch:
            ref_v = float(mismatch.get("reference", 0))
            model = mismatch.get("model")
            # obc reports null when a block produced no finite value (NaN/Infinity).
            mod_v = float("nan") if model is None else float(model)
            err = abs(mod_v - ref_v)
            worst = float("inf") if err != err else max(worst, err)
    ratio = summarize_signal_match(matched, points)
    if ratio >= 1.0:
        return ImplResult("pass", max_error=worst, matched=matched, points=points)
    return ImplResult(
        "fail",
        max_error=worst,
        matched=matched,
        points=points,
        detail=f"match ratio {ratio:.4f}",
    )


def _run_oce_verify(*, oce_bin: Path, subject: Path, vectors: Path) -> ImplResult:
    if not oce_bin.is_file():
        return ImplResult("unsupported", detail="OCE binary not configured (set OCE_BIN)")
    proc = subprocess.run(
        [str(oce_bin), "verify", str(vectors), "--subject", str(subject)],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode == 2:
        return ImplResult("error", detail=format_oce_error(proc.stdout, proc.stderr))
    try:
        report = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return ImplResult("error", detail=format_oce_error(proc.stdout, proc.stderr))
    body = report.get("body", report)
    scenarios = body.get("scenarios", [])
    failed = sum(int(s.get("failures_total", 0)) for s in scenarios)
    passed = sum(int(s.get("instants", {}).get("passed", 0)) for s in scenarios)
    total = sum(int(s.get("instants", {}).get("checked", 0)) for s in scenarios)
    ok = report.get("ok", proc.returncode == 0)
    if ok and failed == 0:
        return ImplResult("pass", max_error=0.0, matched=passed, points=total)
    return ImplResult(
        "fail",
        max_error=None,
        matched=passed,
        points=total,
        detail=f"verify failures_total={failed}",
    )


def _short(stdout: str, stderr: str) -> str:
    text = (stdout or stderr).strip()
    return text[:800] if text else "unknown OCE error"


def run_case(case: dict[str, Any], *, obc_root: Path | None, oce_bin: Path | None) -> dict[str, ImplResult]:
    kind = case["kind"]
    results: dict[str, ImplResult] = {}

    if kind == "step_trace":
        fixture = VALIDATION_ROOT / case["fixture"]
        results["pybog"] = _run_pybog_step(fixture)
        if case.get("pybog_unsupported"):
            results["pybog"] = ImplResult("unsupported", detail=case["pybog_unsupported"])
        subject = VALIDATION_ROOT / case["oce_subject"]
        vectors = VALIDATION_ROOT / case["oce_vectors"]
        if oce_bin:
            results["open_control_engine"] = _run_oce_verify(
                oce_bin=oce_bin, subject=subject, vectors=vectors
            )
        else:
            results["open_control_engine"] = ImplResult(
                "skip", detail="OCE_BIN not set (local quick mode)"
            )
        results["obc_nf_compiler"] = ImplResult(
            "skip",
            detail="step fixtures use explicit expected tables; obc compared on lbnl_reference cases",
        )
        return results

    if kind == "cdl_import":
        from .g36_pairwise import run_cdl_import_pairwise

        raw = run_cdl_import_pairwise(case, obc_root=obc_root, oce_bin=oce_bin)
        return {
            name: ImplResult(
                item["status"],
                max_error=item.get("max_error"),
                detail=item.get("detail") or "",
                matched=item.get("matched"),
                points=item.get("points"),
            )
            for name, item in raw.items()
        }

    if kind == "lbnl_reference":
        reference = VALIDATION_ROOT / case["reference"]
        if case.get("cdl_document"):
            cdl_path = VALIDATION_ROOT / case["cdl_document"]
            tol = float(case.get("tol", case.get("lbnl_tol", 0.001)))
            dt = float(case.get("dt", 0.005))
            signals = list(case["signals"])
            try:
                status, worst, matched, points, detail = run_pybog_lbnl(
                    cdl_path=cdl_path,
                    reference=reference,
                    signals=signals,
                    dt=dt,
                    tol=tol,
                )
                results["pybog"] = ImplResult(
                    status,
                    max_error=worst,
                    matched=matched,
                    points=points,
                    detail=detail,
                )
            except Exception as exc:  # noqa: BLE001
                results["pybog"] = ImplResult("error", detail=str(exc)[:400])
        elif case.get("pybog_unsupported"):
            results["pybog"] = ImplResult("unsupported", detail=case["pybog_unsupported"])
        else:
            results["pybog"] = ImplResult("unsupported", detail="no cdl_document for PyBog replay")
        dt = float(case.get("dt", 0.005))
        tol = float(case.get("tol", 0.001))
        signals = list(case["signals"])

        if obc_root and obc_root.is_dir():
            results["obc_nf_compiler"] = _run_obc_lbnl(
                obc_root=obc_root,
                model=case["obc_model"],
                reference=reference,
                signals=signals,
                dt=dt,
                tol=tol,
            )
        else:
            results["obc_nf_compiler"] = ImplResult(
                "skip", detail="OBC_ROOT not set (clone normalframework/obc at pins.json commit)"
            )

        if oce_bin and case.get("oce_unsupported"):
            results["open_control_engine"] = ImplResult(
                "unsupported", detail=str(case["oce_unsupported"])
            )
        elif oce_bin and case.get("oce_subject"):
            subject = VALIDATION_ROOT / case["oce_subject"]
            vectors = VALIDATION_ROOT / case["oce_vectors"]
            results["open_control_engine"] = _run_oce_verify(
                oce_bin=oce_bin, subject=subject, vectors=vectors
            )
        elif oce_bin and case.get("cdl_document"):
            cdl_path = VALIDATION_ROOT / case["cdl_document"]
            status, detail = run_oce_lbnl(
                case_id=case["id"],
                cdl_path=cdl_path,
                reference=reference,
                signals=signals,
                dt=dt,
                tol=tol,
                oce_bin=oce_bin,
            )
            results["open_control_engine"] = ImplResult(status, detail=detail)
        elif case.get("oce_subject") and not oce_bin:
            results["open_control_engine"] = ImplResult("skip", detail="OCE_BIN not set")
        elif oce_bin:
            results["open_control_engine"] = ImplResult(
                "unsupported",
                detail="No CDL document or flat CXF for OCE on this case.",
            )
        else:
            results["open_control_engine"] = ImplResult("skip", detail="OCE_BIN not set")

        # Cross-check reference file parses (ground truth integrity).
        _ = parse_reference(reference)
        return results

    results["pybog"] = ImplResult("error", detail=f"unknown case kind {kind!r}")
    return results


def env_paths() -> tuple[Path | None, Path | None]:
    obc = os.environ.get("OBC_ROOT")
    oce = os.environ.get("OCE_BIN")
    return (Path(obc) if obc else None, Path(oce) if oce else None)