"""Write a software inventory for the running toolchain image.

This is an inventory of the open-source tools in the image. It is not a
Niagara runtime listing, and it does not claim a station test.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path


def _run(args: list[str]) -> str:
    result = subprocess.run(args, check=False, capture_output=True, text=True)
    return (result.stdout or "").strip()


def inventory() -> dict:
    lock_path = Path(os.environ.get("PYBOG_TOOLCHAIN_LOCK", "/opt/pybog/lock.json"))
    lock = json.loads(lock_path.read_text(encoding="utf-8")) if lock_path.is_file() else {}
    packages = _run(["dpkg-query", "-W", "-f", "${Package}\\t${Version}\\n"])
    python_packages = _run(["python3", "-m", "pip", "freeze"])
    return {
        "schema": "pybog-toolchain-sbom/1",
        "image_lock": {
            "toolchain_version": lock.get("toolchain_version"),
            "platform": lock.get("platform"),
            "base_image": lock.get("base_image"),
            "modelica_json": lock.get("modelica_json", {}).get("commit"),
            "profiles": sorted(lock.get("profiles", {})),
        },
        "openmodelica": _run(["omc", "--version"]),
        "node": _run(["node", "--version"]),
        "python": _run(["python3", "--version"]),
        "debian_packages": packages.splitlines(),
        "python_packages": python_packages.splitlines(),
        "niagara_runtime_present": Path("/opt/niagara").exists()
        or any(Path("/usr/local").glob("**/nre*")),
        "note": "Inventory of the engineering image. BogCheck and station runtime are not included.",
    }


def main() -> None:
    print(json.dumps(inventory(), indent=2))


if __name__ == "__main__":
    main()
