"""Portable Niagara test pack produced by the toolchain container.

The pack carries archives, hashes, and the BogCheck sources. It does not
contain a Niagara runtime, and generating it does not run BogCheck.
The destination must be new. An existing folder is never deleted.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
import uuid
from pathlib import Path

from . import __version__

IMAGE_BOGCHECK = Path("/opt/pybog/bogcheck")
IMAGE_SCRIPT = Path("/opt/pybog/Test-PyBogNiagara.ps1")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _contained(parent: Path, child: Path) -> bool:
    try:
        child.resolve().relative_to(parent.resolve())
    except ValueError:
        return False
    return True


def generate_test_pack(archives: list[Path], output: Path) -> dict:
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"{output} already exists; choose a new test-pack directory")
    if not archives:
        raise ValueError("no archives were given")

    resolved = []
    names = set()
    for archive in archives:
        if archive.is_symlink():
            raise ValueError(f"{archive} is a symlink")
        path = archive.resolve()
        if not path.is_file():
            raise FileNotFoundError(path)
        if path.name.casefold() in names:
            raise ValueError(f"duplicate archive name {path.name}")
        names.add(path.name.casefold())
        resolved.append(path)

    parent = output.parent.resolve()
    destination = parent / output.name
    for path in resolved:
        if _contained(destination, path) or path == destination:
            raise ValueError(f"{path} is inside the test-pack destination")

    if not IMAGE_BOGCHECK.is_dir() or not IMAGE_SCRIPT.is_file():
        raise FileNotFoundError(
            "BogCheck sources are available in the toolchain image. "
            "Run pybog generate-test-pack inside that image."
        )

    parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix="pybog-pack-", dir=parent))
    try:
        bog_dir = staging / "bogs"
        bog_dir.mkdir()
        records = []
        for path in resolved:
            dest = bog_dir / path.name
            shutil.copy2(path, dest)
            records.append({"file": f"bogs/{dest.name}", "sha256": _sha256(dest)})
        shutil.copytree(IMAGE_BOGCHECK, staging / "bogcheck")
        shutil.copy2(IMAGE_SCRIPT, staging / "Test-PyBogNiagara.ps1")
        manifest = {
            "pack_id": uuid.uuid4().hex,
            "image_digest": os.environ.get("PYBOG_TOOLCHAIN_DIGEST", ""),
            "pybog": __version__,
            "archives": records,
            "niagara_bogcheck": "NOT RUN",
            "niagara_runtime": "NOT RUN",
            "note": "This pack was generated without Niagara. BogCheck and station checks are not run.",
        }
        (staging / "manifest.json").write_text(
            json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
        )
        lines = [f"{item['sha256']}  {item['file']}" for item in records]
        (staging / "checksums.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")
        (staging / "README.md").write_text(_README, encoding="utf-8")
        for name, target in [("station-parse-check.md", "START-HERE.md"), ("AGENTS.md", "AGENTS.md")]:
            guide = IMAGE_SCRIPT.with_name(name)
            if guide.is_file():
                shutil.copy2(guide, staging / target)
        lines = [
            "# PyBog bench feedback",
            "",
            f"Pack ID {manifest['pack_id']}",
            f"PyBog {__version__}",
            f"Image digest {manifest['image_digest'] or 'unknown'}",
            "",
            "Windows / Workbench / Niagara runtime versions",
            "",
        ]
        for record in records:
            lines.extend(
                [
                    f"## {Path(record['file']).name}",
                    f"SHA-256 {record['sha256']}",
                    "",
                    "- Steps to reproduce",
                    "- BogCheck decode and failure category — NOT RUN",
                    "- Wiresheet appearance and wiring — NOT RUN",
                    "- Application Director during import and startup — NOT RUN",
                    "- Simulated inputs, expected and observed outputs — NOT RUN",
                    "- Minimal redacted error or suggestion",
                    "",
                ]
            )
        lines.append(
            "Review before sending. Exclude customer details, paths, full logs and credentials."
        )
        (staging / "FEEDBACK.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
        staging.rename(destination)
    except Exception:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    return manifest


_README = """# PyBog Niagara test pack

This folder is a standalone decode pack. It does not need Docker, Python,
Modelica, or a Git clone. It does need a licensed Niagara 4 install and
Windows PowerShell.

The archives have not been decoded and have not been run on a station.
`manifest.json` and `checksums.sha256` identify the exact files.

```powershell
powershell -File .\\Test-PyBogNiagara.ps1 -NiagaraHome "C:\\Niagara\\Niagara-4.15" -TestPack .
```

The script checks every archive digest, rejects unexpected `.bog` files, builds
BogCheck from `bogcheck`, and writes a fresh `niagara-report.json`. It does not
start a station and it does not connect to a building network.

`niagara_bogcheck` is `PASS` only when every listed archive matches its digest
and BogCheck decodes that same set. `niagara_runtime` stays `NOT RUN`.
A decode pass is not a station result.

`failure_kind` distinguishes `missing_niagara`, `missing_dependencies`,
`manifest_mismatch`, `timeout`, and `decode_failure`. See START-HERE.md and send only a reviewed
FEEDBACK.md. The raw report includes local paths and must stay private.
"""
