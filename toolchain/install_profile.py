"""Download, checksum and install one toolchain profile's Modelica libraries.

Run at image build time. A checksum or version mismatch stops the build.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path


def _download(url: str, dest: Path, sha256: str) -> None:
    with urllib.request.urlopen(url) as response, dest.open("wb") as out:
        shutil.copyfileobj(response, out)
    digest = hashlib.sha256(dest.read_bytes()).hexdigest()
    if digest != sha256:
        raise SystemExit(f"{url}: sha256 {digest} does not match lock {sha256}")


def _package_version(package_mo: Path) -> str:
    """Return the package version annotation, ignoring version strings in documentation."""
    for line in package_mo.read_text(encoding="utf-8", errors="replace").splitlines():
        stripped = line.strip()
        if stripped.startswith('version="'):
            return stripped.split('"', 2)[1]
    raise SystemExit(f"no package version annotation in {package_mo}")


def install(lock: dict, profile: str, root: Path, cache: Path) -> None:
    spec = lock["profiles"][profile]["libraries"]
    target = root / profile
    target.mkdir(parents=True, exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)

    msl = spec["Modelica"]
    archive = cache / f"msl-{msl['version']}.zip"
    _download(msl["url"], archive, msl["sha256"])
    with zipfile.ZipFile(archive) as zf:
        zf.extractall(cache / f"msl-{msl['version']}")
    extracted_msl = cache / f"msl-{msl['version']}"
    shutil.move(str(extracted_msl / msl["archive_root"]), target / "Modelica")
    services = extracted_msl / f"ModelicaServices {msl['version']}"
    if not services.is_dir():
        raise SystemExit(f"{profile}: ModelicaServices {msl['version']} is missing from the MSL archive")
    shutil.move(str(services), target / "ModelicaServices")
    complex_dir = extracted_msl / f"Complex {msl['version']}"
    if complex_dir.is_dir():
        shutil.move(str(complex_dir), target / "Complex")
    elif (extracted_msl / "Complex.mo").is_file():
        shutil.move(str(extracted_msl / "Complex.mo"), target / "Complex.mo")

    buildings = spec["Buildings"]
    archive = cache / f"buildings-{buildings['version']}.tar.gz"
    _download(buildings["url"], archive, buildings["sha256"])
    with tarfile.open(archive) as tf:
        tf.extractall(cache / f"buildings-{buildings['version']}")
    extracted = next((cache / f"buildings-{buildings['version']}").iterdir())
    shutil.move(str(extracted / "Buildings"), target / "Buildings")

    modelica_version = _package_version(target / "Modelica" / "package.mo")
    buildings_version = _package_version(target / "Buildings" / "package.mo")
    if modelica_version != msl["version"]:
        raise SystemExit(f"{profile}: Modelica library is {modelica_version}, lock wants {msl['version']}")
    if buildings_version != buildings["version"]:
        raise SystemExit(
            f"{profile}: Buildings library is {buildings_version}, lock wants {buildings['version']}"
        )
    uses = (target / "Buildings" / "package.mo").read_text(encoding="utf-8", errors="replace")
    if f'Modelica(version="{buildings["uses_modelica"]}")' not in uses.replace(" ", ""):
        raise SystemExit(f"{profile}: Buildings does not declare Modelica {buildings['uses_modelica']}")


def main() -> None:
    lock = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    root = Path(sys.argv[2])
    cache = Path(sys.argv[3])
    for profile in lock["profiles"]:
        install(lock, profile, root, cache)
        print(f"installed profile {profile}")


if __name__ == "__main__":
    main()
