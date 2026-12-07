"""Evidence manifests that bind verdicts to one exported ``.bog``.

A verdict is only useful if it cannot outlive the file it was made for. Each
exported archive gets a sidecar ``<name>.evidence.json`` with:

``artifact``
    File name and SHA-256 of the archive bytes.
``source``
    CDL document path and SHA-256 (line endings normalized).
``config``
    PyBog version, export policy and the pinned toolchains digest.
``verdicts``
    Five separate results that never stand in for one another:

    - ``archive_decode.pybog_validator`` - :func:`bog_builder.bog_inspect.inspect_bog_archive`
    - ``archive_decode.niagara_decode`` - BogCheck under a Niagara ``nre``
      (``UNTESTED`` until a BogCheck log naming this file's SHA-256 is ingested)
    - ``offline_parity`` - the RESULTS.md row for the case, valid only while
      the case inputs still hash to what the harness recorded
    - ``native_runtime`` - station behavior; ``UNTESTED`` unless recorded by hand
    - ``visual_inspection`` - Workbench review; ``UNTESTED`` unless recorded by hand

The wire sheet's own ``Validation`` note carries the source digest, not the
archive digest: the archive digest would change when the note is written,
so it lives only in the sidecar.

This module serves the repository's example build and is not part of the
installed ``bog_builder`` package. Run it from the repository root.

CLI::

    python -m validation.evidence ingest-bogcheck DIR bogcheck-log.txt [more logs]
    python -m validation.evidence verify DIR
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

SCHEMA = "pybog.evidence/1"
UNTESTED = "UNTESTED"
STALE = "STALE"


def file_sha256(path: str | Path) -> str:
    """SHA-256 of the exact bytes (use for binary archives)."""
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def text_sha256(path: str | Path) -> str:
    """SHA-256 of a text file with CRLF normalized to LF."""
    return hashlib.sha256(Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def evidence_path(bog_path: str | Path) -> Path:
    p = Path(bog_path)
    return p.with_name(p.stem + ".evidence.json")


def _pybog_version() -> str:
    try:
        from importlib.metadata import version

        return version("pybog")
    except Exception:  # pragma: no cover - not installed as a distribution
        return "unknown"


def build_manifest(
    bog_path: str | Path,
    *,
    source_path: str | Path,
    source_label: str,
    policy: str,
    export_diagnostics: list[Any],
    offline: dict[str, Any] | None,
    pins_path: str | Path | None = None,
) -> dict[str, Any]:
    """Create the manifest for a freshly saved archive."""
    from bog_builder.bog_inspect import inspect_bog_archive

    report = inspect_bog_archive(bog_path)
    blocking = [d for d in export_diagnostics if getattr(d, "blocking", False)]
    return {
        "schema": SCHEMA,
        "artifact": {"file": Path(bog_path).name, "sha256": file_sha256(bog_path)},
        "source": {"path": source_label, "sha256": text_sha256(source_path)},
        "config": {
            "pybog_version": _pybog_version(),
            "export_policy": policy,
            "pins_sha256": text_sha256(pins_path) if pins_path and Path(pins_path).is_file() else None,
        },
        "export": {
            "blocking_findings": len(blocking),
            "findings": [d.as_dict() for d in export_diagnostics],
        },
        "verdicts": {
            "archive_decode": {
                "pybog_validator": {
                    "status": "pass" if report.ok else "fail",
                    "errors": report.errors,
                    "unresolved": len(report.unresolved),
                },
                "niagara_decode": {"status": UNTESTED},
            },
            "offline_parity": offline or {"status": "none", "detail": "no validation case for this source"},
            "native_runtime": {"status": UNTESTED},
            "visual_inspection": {"status": UNTESTED},
        },
    }


def write_manifest(bog_path: str | Path, manifest: dict[str, Any]) -> Path:
    path = evidence_path(bog_path)
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return path


_RESULT_LINE = re.compile(r"^(PASS|FAIL)\s+(.+?)\s*$")
_SHA_LINE = re.compile(r"^\s+sha256=([0-9a-f]{64})\s*$")
_ERR_LINE = re.compile(r"^\s+ERROR\s+(.*)$")
_RUNTIME_LINE = re.compile(r"^RUNTIME\s+baja=(\S+)\s+java=(\S+)")


def parse_bogcheck_log(text: str) -> dict[str, dict[str, Any]]:
    """Map archive SHA-256 -> BogCheck result. Entries without a digest are dropped."""
    runtime = {"baja": "unknown", "java": "unknown"}
    out: dict[str, dict[str, Any]] = {}
    current: dict[str, Any] | None = None
    for line in text.splitlines():
        m = _RUNTIME_LINE.match(line)
        if m:
            runtime = {"baja": m.group(1), "java": m.group(2)}
            continue
        m = _RESULT_LINE.match(line)
        if m:
            current = {"status": m.group(1).lower(), "path": m.group(2), "errors": []}
            continue
        if current is None:
            continue
        m = _SHA_LINE.match(line)
        if m:
            current["sha256"] = m.group(1)
            current["runtime"] = dict(runtime)
            out[m.group(1)] = current
            continue
        m = _ERR_LINE.match(line)
        if m:
            current["errors"].append(m.group(1))
    return out


def _iter_manifests(directory: Path):
    yield from sorted(directory.rglob("*.evidence.json"))


def verify(directory: str | Path) -> list[str]:
    """Return problems: manifests whose archive changed or is missing."""
    problems: list[str] = []
    for mpath in _iter_manifests(Path(directory)):
        manifest = json.loads(mpath.read_text(encoding="utf-8"))
        bog = mpath.with_name(manifest["artifact"]["file"])
        if not bog.is_file():
            problems.append(f"{mpath.name}: archive {bog.name} is missing")
        elif file_sha256(bog) != manifest["artifact"]["sha256"]:
            problems.append(f"{mpath.name}: {bog.name} changed since its evidence was recorded")
    return problems


def ingest_bogcheck(directory: str | Path, logs: list[str | Path]) -> dict[str, int]:
    """Attach BogCheck results to manifests whose archive digest matches.

    A result applies only when BogCheck printed the same SHA-256 as both the
    manifest and the archive currently on disk.
    """
    results: dict[str, dict[str, Any]] = {}
    for log in logs:
        results.update(parse_bogcheck_log(Path(log).read_text(encoding="utf-8", errors="replace")))
    counts = {"pass": 0, "fail": 0, "untested": 0, "stale": 0}
    for mpath in _iter_manifests(Path(directory)):
        manifest = json.loads(mpath.read_text(encoding="utf-8"))
        bog = mpath.with_name(manifest["artifact"]["file"])
        digest = manifest["artifact"]["sha256"]
        decode = manifest["verdicts"]["archive_decode"]
        if not bog.is_file() or file_sha256(bog) != digest:
            decode["niagara_decode"] = {"status": STALE, "detail": "archive changed after manifest"}
            counts["stale"] += 1
        elif digest in results:
            r = results[digest]
            decode["niagara_decode"] = {
                "status": r["status"],
                "checker": "BogCheck (ValueDocDecoder under nre)",
                "runtime": r["runtime"],
                "sha256": digest,
                "errors": r["errors"],
            }
            counts[r["status"]] += 1
        else:
            counts["untested"] += 1
            continue
        mpath.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return counts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m validation.evidence")
    sub = parser.add_subparsers(dest="cmd", required=True)
    ing = sub.add_parser("ingest-bogcheck", help="attach BogCheck results by archive SHA-256")
    ing.add_argument("directory", type=Path)
    ing.add_argument("logs", nargs="+", type=Path)
    ver = sub.add_parser("verify", help="check that every manifest still matches its archive")
    ver.add_argument("directory", type=Path)
    args = parser.parse_args(argv)
    if args.cmd == "ingest-bogcheck":
        counts = ingest_bogcheck(args.directory, args.logs)
        print(" ".join(f"{k}={v}" for k, v in counts.items()))
        return 1 if counts["fail"] or counts["stale"] else 0
    problems = verify(args.directory)
    for p in problems:
        print(p)
    print(f"problems={len(problems)}")
    return 1 if problems else 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
