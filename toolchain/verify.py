"""Fail unless the running toolchain matches toolchain/lock.json.

Prints one JSON object with the versions and library paths actually found.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

LOCK = Path(os.environ.get("PYBOG_TOOLCHAIN_LOCK", "/opt/pybog/lock.json"))
PROFILES = Path(os.environ.get("PYBOG_PROFILE_ROOT", "/opt/pybog/profiles"))


def _version_of(package_mo: Path) -> str:
    for line in package_mo.read_text(encoding="utf-8", errors="replace").splitlines():
        stripped = line.strip()
        if stripped.startswith('version="'):
            return stripped.split('"', 2)[1]
    raise SystemExit(f"no package version annotation in {package_mo}")


def verify(profile: str) -> dict:
    lock = json.loads(LOCK.read_text(encoding="utf-8"))
    if profile not in lock["profiles"]:
        raise SystemExit(f"unknown profile {profile!r}; known: {', '.join(lock['profiles'])}")
    spec = lock["profiles"][profile]
    omc = subprocess.run(["omc", "--version"], check=True, capture_output=True, text=True)
    omc_version = omc.stdout.strip().split()[1]
    problems = []
    if omc_version != spec["openmodelica"]:
        problems.append(f"OpenModelica {omc_version} != lock {spec['openmodelica']}")
    python_version = f"{sys.version_info.major}.{sys.version_info.minor}"
    if python_version != lock["python"]["version"]:
        problems.append(f"Python {python_version} != lock {lock['python']['version']}")
    found = {}
    for name, library in spec["libraries"].items():
        expected = library["version"]
        package = PROFILES / profile / name / "package.mo"
        if not package.is_file():
            problems.append(f"missing {package}")
            continue
        version = _version_of(package)
        found[name] = {"version": version, "path": str(package.parent)}
        if version != expected:
            problems.append(f"{name} {version} != lock {expected}")
    services = PROFILES / profile / "ModelicaServices" / "package.mo"
    if not services.is_file():
        problems.append(f"missing {services}")
    else:
        found["ModelicaServices"] = {
            "version": _version_of(services),
            "path": str(services.parent),
        }
        services_version = _version_of(services)
        if services_version != spec["libraries"]["Modelica"]["version"]:
            problems.append(
                "ModelicaServices "
                f"{services_version} != lock {spec['libraries']['Modelica']['version']}"
            )
    node = subprocess.run(["node", "--version"], check=True, capture_output=True, text=True)
    node_version = node.stdout.strip().lstrip("v")
    if node_version != lock["node"]["version"]:
        problems.append(f"Node {node_version} != lock {lock['node']['version']}")
    mj_commit = Path(os.environ.get("PYBOG_MODELICA_JSON_COMMIT", "/opt/pybog/modelica-json.COMMIT"))
    commit = mj_commit.read_text(encoding="utf-8").strip() if mj_commit.is_file() else ""
    if commit != lock["modelica_json"]["commit"]:
        problems.append(f"modelica-json {commit or 'missing'} != lock {lock['modelica_json']['commit']}")
    report = {
        "profile": profile,
        "standard_231_normative": spec["standard_231_normative"],
        "openmodelica": omc_version,
        "node": node_version,
        "modelica_json_commit": commit,
        "libraries": found,
        "modelicapath": os.environ.get("MODELICAPATH", ""),
        "problems": problems,
    }
    if problems:
        print(json.dumps(report, indent=2))
        raise SystemExit(1)
    return report


def main() -> None:
    profile = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("PYBOG_PROFILE", "buildings14")
    print(json.dumps(verify(profile), indent=2))


if __name__ == "__main__":
    main()
