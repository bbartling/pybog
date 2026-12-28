"""Portable Niagara test pack produced by the toolchain container.

The pack carries archives, hashes, and the BogCheck sources. It does not
contain a Niagara runtime, and generating it does not run BogCheck.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

from . import __version__

BOGCHECK = Path(__file__).resolve().parents[2] / "tools" / "bogcheck"
IMAGE_BOGCHECK = Path("/opt/pybog/bogcheck")
SCRIPT_CANDIDATES = (
    Path("/opt/pybog/Test-PyBogNiagara.ps1"),
    Path(__file__).resolve().parents[2] / "toolchain" / "Test-PyBogNiagara.ps1",
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _bogcheck_source() -> Path:
    if IMAGE_BOGCHECK.is_dir():
        return IMAGE_BOGCHECK
    if BOGCHECK.is_dir():
        return BOGCHECK
    raise FileNotFoundError("BogCheck sources are not available")


def generate_test_pack(archives: list[Path], output: Path) -> dict:
    output = output.resolve()
    if output.exists():
        shutil.rmtree(output)
    bog_dir = output / "bogs"
    bog_dir.mkdir(parents=True)
    records = []
    for archive in archives:
        archive = archive.resolve()
        if not archive.is_file():
            raise FileNotFoundError(archive)
        dest = bog_dir / archive.name
        shutil.copy2(archive, dest)
        records.append({"file": f"bogs/{dest.name}", "sha256": _sha256(dest)})
    shutil.copytree(_bogcheck_source(), output / "bogcheck")
    script = next((path for path in SCRIPT_CANDIDATES if path.is_file()), None)
    if script is None:
        raise FileNotFoundError("Test-PyBogNiagara.ps1 is not available")
    shutil.copy2(script, output / "Test-PyBogNiagara.ps1")
    manifest = {
        "pybog": __version__,
        "archives": records,
        "niagara_bogcheck": "NOT RUN",
        "niagara_runtime": "NOT RUN",
        "note": "This pack was generated without Niagara. BogCheck and station checks are not run.",
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    lines = [f"{item['sha256']}  {item['file']}" for item in records]
    (output / "checksums.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (output / "README.md").write_text(_README, encoding="utf-8")
    return manifest


_README = """# PyBog Niagara test pack

This folder was generated without Niagara. The archives have not been decoded
in Workbench and have not been run on a station.

On a Windows computer with a licensed Niagara 4 install:

```powershell
powershell -File .\\Test-PyBogNiagara.ps1 -NiagaraHome "C:\\Niagara\\Niagara-4.15" -TestPack .
```

That script builds BogCheck from the sources in `bogcheck`, decodes every
archive, and writes `niagara-report.json`. It does not start a station, and it
does not connect to a building network.

A BogCheck pass means the archive decoded. It does not mean the sequence ran.
"""
