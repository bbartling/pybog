"""Orchestrate live station replay and equivalence evidence."""

from __future__ import annotations

import csv
import json
import signal
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..requirements import check_trace, compare_output_traces, load_requirements
from .bog_apply import apply_bog_archive
from .client import Box, Station, StationError
from .credentials import station_password, station_user
from .manifest import load_station_manifest, station_path


@dataclass
class StationCheckPlan:
    throwaway_station: str
    host: str
    port: int
    verify_tls: bool
    build_dir: Path | None
    archive: Path
    requirements_path: Path
    reference_csv: Path
    manifest_path: Path
    evidence_path: Path
    dry_run: bool

    def summary(self) -> dict[str, Any]:
        manifest = load_station_manifest(self.manifest_path)
        return {
            "throwaway_station": self.throwaway_station,
            "host": self.host,
            "port": self.port,
            "verify_tls": self.verify_tls,
            "dry_run": self.dry_run,
            "archive": str(self.archive),
            "requirements": str(self.requirements_path),
            "reference_csv": str(self.reference_csv),
            "manifest": str(self.manifest_path),
            "parent": manifest["parent"],
            "inputs": manifest["inputs"],
            "outputs": manifest["outputs"],
            "evidence": str(self.evidence_path),
            "safety": "Refuses production/JACE unless --throwaway-station names a disposable bench.",
        }


def resolve_build_artifacts(build_dir: Path) -> tuple[Path, Path, Path]:
    report_path = build_dir / "reports" / "validation.json"
    if not report_path.is_file():
        raise FileNotFoundError(f"no build report at {report_path}")
    report = json.loads(report_path.read_text(encoding="utf-8"))
    bog_info = report.get("bog") or {}
    archive = bog_info.get("archive")
    if not archive:
        raise FileNotFoundError("build report has no exported .bog archive")
    archive_path = Path(archive)
    if not archive_path.is_file():
        archive_path = build_dir / "niagara" / Path(archive).name
    simulation = report.get("simulation") or {}
    reference = simulation.get("result")
    if not reference:
        raise FileNotFoundError("build report has no reference simulation CSV")
    reference_path = Path(reference)
    if not reference_path.is_file():
        reference_path = build_dir / "intermediate" / Path(reference).name
    requirements_info = report.get("requirements") or {}
    req_file = requirements_info.get("file")
    if not req_file:
        raise FileNotFoundError("build report has no requirements file (re-run build with --requirements)")
    req_path = Path(req_file)
    if not req_path.is_file():
        candidate = build_dir / "source" / Path(req_file).name
        if candidate.is_file():
            req_path = candidate
    return archive_path.resolve(), req_path.resolve(), reference_path.resolve()


def build_evidence(
    *,
    plan: StationCheckPlan,
    requirements: dict[str, Any],
    functional: dict[str, Any],
    equivalence: dict[str, Any],
    station_trace: Path,
    cleanup_ok: bool,
    notes: list[str],
) -> dict[str, Any]:
    verified = functional.get("status") == "PASS" and equivalence.get("status") == "PASS"
    return {
        "station_behavior_verified": "PASS" if verified else "FAIL",
        "throwaway_station": plan.throwaway_station,
        "archive": str(plan.archive),
        "requirements": str(plan.requirements_path),
        "reference_csv": str(plan.reference_csv),
        "station_trace_csv": str(station_trace),
        "functional_testing": functional,
        "reference_equivalence": equivalence,
        "cleanup_completed": cleanup_ok,
        "notes": notes,
        "pybog_gate": "station-behavior-verified label requires owner bench on licensed Niagara",
    }


def _read_output(box: Box, manifest: dict[str, Any], slot: str) -> Any:
    path = station_path(manifest, slot)
    if path.endswith("/out"):
        value, _status = box.read_out(path[: -len("/out")])
        return value
    value, _status = box.read_slot_value(path)
    return value


def _write_trace(path: Path, header: list[str], rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=header)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def _replay_reference(
    box: Box,
    manifest: dict[str, Any],
    reference_csv: Path,
    *,
    settle_seconds: float,
    log: Callable[[str], None],
) -> tuple[list[dict[str, Any]], list[str]]:
    with reference_csv.open(encoding="utf-8", newline="") as handle:
        timeline = list(csv.DictReader(handle))
    if not timeline or "time" not in timeline[0]:
        raise ValueError(f"{reference_csv} has no time column")
    input_columns = list(manifest["inputs"])
    output_columns = list(manifest["outputs"])
    header = ["time", *output_columns, *input_columns]
    samples: list[dict[str, Any]] = []
    previous_time = 0.0
    for row in timeline:
        sample_time = float(row["time"])
        delay = max(0.0, sample_time - previous_time)
        if delay:
            time.sleep(min(delay, settle_seconds * 4))
        for column, slot in manifest["inputs"].items():
            if column not in row:
                continue
            path = station_path(manifest, slot)
            raw = row[column]
            if raw.lower() in ("true", "false"):
                box.set(path, raw.lower() == "true")
            else:
                box.set(path, float(raw))
        time.sleep(settle_seconds)
        sample: dict[str, Any] = {"time": row["time"]}
        for column, slot in manifest["outputs"].items():
            sample[column] = _read_output(box, manifest, slot)
        for column in input_columns:
            if column in row:
                sample[column] = row[column]
        samples.append(sample)
        previous_time = sample_time
        log(f"t={row['time']} recorded {len(output_columns)} output(s)")
    return samples, header


def run_station_check(
    plan: StationCheckPlan,
    *,
    engineering_mode: bool = True,
    driver: str | None = None,
    controller_outputs: frozenset[str] | None = None,
    controller_inputs: frozenset[str] | None = None,
    prompt_password: bool = True,
) -> dict[str, Any]:
    requirements = load_requirements(plan.requirements_path)
    manifest = load_station_manifest(plan.manifest_path)
    station_trace = plan.evidence_path.with_suffix(".station_trace.csv")
    notes: list[str] = []
    functional: dict[str, Any] = {"status": "FAIL", "reason": "not executed"}
    equivalence: dict[str, Any] = {"status": "FAIL", "reason": "not executed"}
    if plan.dry_run:
        return {
            "station_behavior_verified": "NOT RUN",
            "dry_run": True,
            "plan": plan.summary(),
            "notes": ["dry-run only; no station connection attempted"],
        }

    user = station_user()
    password = station_password(prompt=prompt_password)
    station = Station(plan.host, plan.port, verify_tls=plan.verify_tls)
    station.login(user, password)
    box = station.open_box()
    cleanup_paths: list[str] = []
    cleanup_ok = False

    def cleanup(*_args: Any) -> None:
        nonlocal cleanup_ok
        for path in reversed(cleanup_paths):
            try:
                if box.exists(path):
                    box.remove(path)
            except StationError:
                notes.append(f"cleanup failed for {path}")
        cleanup_ok = True

    previous = signal.getsignal(signal.SIGINT)

    def _interrupt(_signum: int, _frame: Any) -> None:
        cleanup()
        raise SystemExit(130)

    signal.signal(signal.SIGINT, _interrupt)
    try:
        parent = manifest["parent"]
        folder = manifest.get("folder_name")
        apply_target = f"{parent}/{folder}" if folder else parent
        if folder and not box.exists(apply_target):
            box.add(parent, folder, {"nm": "p", "t": "baja:Folder"})
            cleanup_paths.append(apply_target)
        applied = apply_bog_archive(box, plan.archive, apply_target, replace=True)
        cleanup_paths.extend(applied)
        samples, header = _replay_reference(
            box,
            manifest,
            plan.reference_csv,
            settle_seconds=float(manifest.get("settle_seconds", 1.0)),
            log=lambda message: notes.append(message),
        )
        _write_trace(station_trace, header, samples)
        functional = check_trace(
            requirements,
            station_trace,
            requirements.get("output", "seq.y"),
            engineering_mode=engineering_mode,
            driver=driver or requirements.get("driver", "seq"),
            controller_outputs=controller_outputs,
            controller_inputs=controller_inputs,
        )
        equivalence = compare_output_traces(
            requirements,
            plan.reference_csv,
            station_trace,
            engineering_mode=engineering_mode,
            driver=driver or requirements.get("driver", "seq"),
            controller_outputs=controller_outputs,
            controller_inputs=controller_inputs,
        )
    finally:
        signal.signal(signal.SIGINT, previous)
        cleanup()
        box.close()

    evidence = build_evidence(
        plan=plan,
        requirements=requirements,
        functional=functional,
        equivalence=equivalence,
        station_trace=station_trace,
        cleanup_ok=cleanup_ok,
        notes=notes,
    )
    plan.evidence_path.parent.mkdir(parents=True, exist_ok=True)
    plan.evidence_path.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    return evidence