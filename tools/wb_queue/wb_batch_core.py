"""Core logic for massive Workbench batch builds (#125)."""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable


@dataclass(frozen=True)
class BatchJob:
    name: str
    src_dirs: tuple[Path, ...]
    out_dir: Path
    handle_start: int
    inventory: tuple[str, ...]
    prefix: str = ""


SaveFn = Callable[[dict[str, Any], Path, int], None]


@dataclass
class FileReceipt:
    stem: str
    source: str
    sha256: str
    handle_base: int
    runtime_s: float


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_job_dirs(job: BatchJob) -> None:
    for src in job.src_dirs:
        if not src.is_dir():
            raise FileNotFoundError(f"{job.name}: missing source directory {src}")


def plan_sources(job: BatchJob) -> list[tuple[str, Path]]:
    """Return (output_stem, json_path) in stable order; enforce inventory and uniqueness."""
    validate_job_dirs(job)
    paths: list[Path] = []
    for src_dir in job.src_dirs:
        paths.extend(sorted(src_dir.glob("*.json")))
    by_name = {p.name: p for p in paths}
    missing = [name for name in job.inventory if name not in by_name]
    if missing:
        raise ValueError(f"{job.name}: inventory missing sources: {missing}")
    extra = sorted(set(by_name) - set(job.inventory))
    if extra:
        raise ValueError(f"{job.name}: unexpected sources not in inventory: {extra}")
    planned: list[tuple[str, Path]] = []
    seen: set[str] = set()
    for name in job.inventory:
        path = by_name[name]
        stem = f"{job.prefix}{path.stem}" if job.prefix else path.stem
        if stem in seen:
            raise ValueError(f"{job.name}: duplicate output identity {stem!r}")
        seen.add(stem)
        planned.append((stem, path))
    return planned


def run_batch(
    job: BatchJob,
    *,
    save: SaveFn,
    refusal_allowlist: frozenset[str],
) -> tuple[list[FileReceipt], list[str]]:
    job.out_dir.mkdir(parents=True, exist_ok=True)
    for old in job.out_dir.glob("*.bog"):
        old.unlink()
    ok: list[FileReceipt] = []
    bad: list[str] = []
    handle = job.handle_start
    for stem, path in plan_sources(job):
        if stem in refusal_allowlist:
            bad.append(f"{stem}: refused (allowlist)")
            handle += 0x1000
            continue
        out = job.out_dir / f"{stem}.bog"
        started = time.perf_counter()
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
            save(doc, out, handle)
            digest = sha256_file(out)
            ok.append(
                FileReceipt(
                    stem=stem,
                    source=str(path),
                    sha256=digest,
                    handle_base=handle,
                    runtime_s=time.perf_counter() - started,
                )
            )
        except Exception as exc:  # noqa: BLE001
            bad.append(f"{stem}: {exc}")
        handle += 0x1000
    if not ok and not bad:
        raise ValueError(f"{job.name}: empty batch run (no inventory entries)")
    return ok, bad


def load_inventory(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or "batches" not in data:
        raise ValueError(f"{path}: batch inventory must list batches")
    return data