"""Modelica/CDL engineering build: check, simulate, translate, and export.

Each stage is reported on its own. A passed OpenModelica check is not a
simulation, and neither stage is Niagara validation. Commissioning output is
written only when every required gate passes.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Any

from . import __version__
from .bog_inspect import inspect_bog_archive
from .cdl import CommissioningExportError, cxf_to_cdl_document, import_cdl_json
from .cdl.export_policy import blocking

PASS = "PASS"
FAIL = "FAIL"
NOT_RUN = "NOT RUN"
PENDING = "PENDING"

_WITHIN = re.compile(r"^\s*within\s+([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)\s*;", re.M)
_CLASS = re.compile(
    r"^\s*(?:partial\s+)?(?:block|model|class|record|connector|function|package)\s+"
    r"([A-Za-z_]\w*)",
    re.M,
)
_KITCONTROL = re.compile(r't="kitControl:')


def load_lock() -> dict[str, Any]:
    path = Path(__file__).with_name("toolchain_lock.json")
    return json.loads(path.read_text(encoding="utf-8"))


def image_reference(lock: dict[str, Any] | None = None) -> str:
    lock = lock or load_lock()
    return os.environ.get("PYBOG_TOOLCHAIN_IMAGE", f"{lock['image']}:latest")


def in_toolchain() -> bool:
    return os.environ.get("PYBOG_IN_TOOLCHAIN") == "1"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def discover_class(source: Path, explicit: str | None = None) -> str:
    if explicit:
        return explicit
    text = source.read_text(encoding="utf-8")
    within = _WITHIN.search(text)
    declared = _CLASS.search(text)
    if declared is None:
        raise ValueError(f"{source}: no Modelica class declaration found")
    if within:
        return f"{within.group(1)}.{declared.group(1)}"
    return declared.group(1)


def source_root(source: Path, class_name: str) -> Path:
    """Directory that belongs on MODELICAPATH for this class."""
    package = class_name.rsplit(".", 1)[0] if "." in class_name else ""
    if not package:
        return source.parent
    parts = package.split(".")
    root = source.parent
    for part in reversed(parts):
        if root.name != part:
            return source.parent
        root = root.parent
    return root


def _profile() -> str:
    return os.environ.get("PYBOG_PROFILE", load_lock()["default_profile"])


def _libraries(profile: str) -> Path:
    override = os.environ.get("PYBOG_PROFILE_ROOT")
    if override:
        return Path(override) / profile
    installed = Path("/opt/pybog/profiles") / profile
    if installed.is_dir():
        return installed
    raise FileNotFoundError(
        "Modelica libraries for this profile are not installed. "
        "Run the command inside the toolchain image, or set PYBOG_PROFILE_ROOT."
    )


def _msl_version(profile: str) -> str:
    return load_lock()["profiles"][profile]["libraries"]["Modelica"]["version"]


def _run(args: list[str], *, cwd: Path | None = None, env: dict[str, str] | None = None):
    return subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True)


def _omc(script: str, work: Path) -> subprocess.CompletedProcess:
    mos = work / "step.mos"
    mos.write_text(script, encoding="utf-8")
    return _run(["omc", str(mos)], cwd=work)


def _load_script(libraries: Path, profile: str, extra: Path) -> str:
    buildings = libraries / "Buildings" / "package.mo"
    return (
        f'setModelicaPath("{libraries}:{extra}");\n'
        f'loadModel(Modelica, {{"{_msl_version(profile)}"}}); getErrorString();\n'
        f'loadFile("{buildings}"); getErrorString();\n'
    )


def check_model(source: Path, class_name: str, work: Path) -> dict[str, Any]:
    profile = _profile()
    libraries = _libraries(profile)
    root = source_root(source, class_name)
    package = source.parent / "package.mo"
    load_package = f'loadFile("{package}"); getErrorString();\n' if package.is_file() else ""
    script = (
        _load_script(libraries, profile, root)
        + load_package
        + f'loadFile("{source}"); getErrorString();\n'
        + f"checkModel({class_name}); getErrorString();\n"
    )
    result = _omc(script, work)
    output = result.stdout + result.stderr
    ok = result.returncode == 0 and "completed successfully" in output
    return {
        "status": PASS if ok else FAIL,
        "class": class_name,
        "diagnostics": output.strip(),
    }


def simulate_model(
    source: Path, class_name: str, work: Path, *, stop_time: float, intervals: int
) -> dict[str, Any]:
    profile = _profile()
    libraries = _libraries(profile)
    root = source_root(source, class_name)
    prefix = "sim"
    package = source.parent / "package.mo"
    load_package = f'loadFile("{package}"); getErrorString();\n' if package.is_file() else ""
    script = (
        _load_script(libraries, profile, root)
        + load_package
        + f'loadFile("{source}"); getErrorString();\n'
        + f"simulate({class_name}, stopTime={stop_time}, numberOfIntervals={intervals}, "
        + f'outputFormat="csv", fileNamePrefix="{prefix}"); getErrorString();\n'
    )
    result = _omc(script, work)
    output = result.stdout + result.stderr
    csv_path = work / f"{prefix}_res.csv"
    ok = result.returncode == 0 and "finished successfully" in output and csv_path.is_file()
    rows = 0
    if csv_path.is_file():
        rows = max(0, len(csv_path.read_text(encoding="utf-8").splitlines()) - 1)
    return {
        "status": PASS if ok else FAIL,
        "class": class_name,
        "rows": rows,
        "result": str(csv_path) if csv_path.is_file() else None,
        "diagnostics": output.strip(),
    }


def translate_cxf(source: Path, work: Path) -> dict[str, Any]:
    profile = _profile()
    libraries = _libraries(profile)
    class_name = discover_class(source)
    root = source_root(source, class_name)
    app = Path(os.environ.get("PYBOG_MODELICA_JSON", "/opt/modelica-json/app.js"))
    if not app.is_file():
        return {"status": FAIL, "diagnostics": f"modelica-json not found at {app}"}
    out = work / "mj"
    env = os.environ.copy()
    env["MODELICAPATH"] = f"{libraries}:{root}"
    result = _run(
        [
            "node",
            str(app),
            "-i",
            str(source),
            "-o",
            "cxf",
            "--elementary",
            "--validate",
            "cdl",
            "-d",
            str(out),
            "-l",
            "warn",
        ],
        env=env,
    )
    cxf = out / "cxf" / Path(*class_name.split(".")).with_suffix(".jsonld")
    ok = result.returncode == 0 and cxf.is_file()
    return {
        "status": PASS if ok else FAIL,
        "cxf": str(cxf) if cxf.is_file() else None,
        "cxf_dir": str(out / "cxf"),
        "diagnostics": (result.stdout + result.stderr).strip(),
    }


def export_bog(cxf: Path, archive: Path, parameters: dict[str, Any]) -> dict[str, Any]:
    try:
        document = cxf_to_cdl_document(cxf, parameters=parameters)
        if not document.get("blocks"):
            return {
                "status": FAIL,
                "diagnostics": (
                    f"{cxf} produced no CDL blocks. A top-level elementary class is not "
                    "exported as a wiresheet; wrap it in a composite sequence."
                ),
            }
        builder = import_cdl_json(document, policy="commissioning")
        builder.save(archive)
    except CommissioningExportError as exc:
        return {"status": FAIL, "diagnostics": str(exc)}
    except (KeyError, TypeError, ValueError, OSError) as exc:
        return {"status": FAIL, "diagnostics": str(exc)}
    xml = zipfile.ZipFile(archive).read("file.xml")
    inspection = inspect_bog_archive(archive)
    findings = [str(item) for item in blocking(builder.export_diagnostics)]
    ok = not inspection.errors and _KITCONTROL.search(xml.decode("utf-8")) is not None
    return {
        "status": PASS if ok else FAIL,
        "archive": str(archive),
        "sha256": sha256_file(archive),
        "blocks": len({item.block_id for item in builder.export_diagnostics}),
        "inspection_errors": inspection.errors,
        "unresolved": inspection.unresolved,
        "findings": findings,
        "diagnostics": "\n".join(inspection.errors),
    }


def _stage(report: dict[str, Any], name: str, status: str) -> None:
    report["stages"][name] = status


def build_sequence(
    source: Path,
    output: Path,
    *,
    class_name: str | None = None,
    parameters: dict[str, Any] | None = None,
    simulate: bool = False,
    stop_time: float = 1.0,
    intervals: int = 20,
    requirements: Path | None = None,
    check_model_path: Path | None = None,
) -> dict[str, Any]:
    source = source.resolve()
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    source_dir = output / "source"
    source_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, source_dir / source.name)
    work = output / "intermediate"
    work.mkdir(parents=True, exist_ok=True)
    name = discover_class(source, class_name)
    report: dict[str, Any] = {
        "source": str(source),
        "source_sha256": sha256_file(source),
        "class": name,
        "profile": _profile(),
        "pybog": __version__,
        "stages": {
            "openmodelica_syntax": NOT_RUN,
            "modelica_compilation": NOT_RUN,
            "cdl_compliance": NOT_RUN,
            "functional_testing": NOT_RUN,
            "reference_simulation": NOT_RUN,
            "cxf_translation": NOT_RUN,
            "bog_generation": NOT_RUN,
            "offline_graph_validation": NOT_RUN,
            "niagara_bogcheck": NOT_RUN,
            "niagara_runtime": NOT_RUN,
            "commissioning_approval": PENDING,
        },
    }
    checked = check_model(source, name, work)
    _stage(report, "openmodelica_syntax", checked["status"])
    _stage(report, "modelica_compilation", checked["status"])
    report["check"] = checked
    if checked["status"] != PASS:
        _write_report(output, report)
        return report

    if requirements is not None:
        from .requirements import check_trace, load_requirements

        spec = load_requirements(requirements)
        model_path = (check_model_path or source).resolve()
        model_name = discover_class(model_path, spec.get("check_class"))
        simulated = simulate_model(
            model_path,
            model_name,
            work,
            stop_time=float(spec.get("stop_time", stop_time)),
            intervals=int(spec.get("intervals", intervals)),
        )
        _stage(report, "reference_simulation", simulated["status"])
        report["simulation"] = {
            key: simulated[key] for key in ("status", "class", "rows", "result", "diagnostics")
        }
        if simulated["status"] != PASS or not simulated["result"]:
            _stage(report, "functional_testing", FAIL)
            _write_report(output, report)
            return report
        checked_trace = check_trace(spec, Path(simulated["result"]), spec.get("output", "seq.yFan"))
        _stage(report, "functional_testing", checked_trace["status"])
        report["requirements"] = {
            "file": str(requirements),
            "sha256": sha256_file(requirements),
            **checked_trace,
        }
        if checked_trace["status"] != PASS:
            _write_report(output, report)
            return report
    elif simulate:
        simulated = simulate_model(source, name, work, stop_time=stop_time, intervals=intervals)
        _stage(report, "reference_simulation", simulated["status"])
        report["simulation"] = {
            key: simulated[key] for key in ("status", "class", "rows", "result", "diagnostics")
        }
        if simulated["status"] != PASS:
            _write_report(output, report)
            return report
    else:
        _stage(report, "reference_simulation", NOT_RUN)

    translated = translate_cxf(source, work)
    _stage(report, "cdl_compliance", translated["status"])
    _stage(report, "cxf_translation", translated["status"])
    report["cxf"] = translated
    if translated["status"] != PASS:
        _write_report(output, report)
        return report

    archive = output / "niagara" / f"{name.rsplit('.', 1)[-1]}.bog"
    archive.parent.mkdir(parents=True, exist_ok=True)
    exported = export_bog(Path(translated["cxf"]), archive, parameters or {})
    _stage(report, "bog_generation", exported["status"])
    _stage(
        report,
        "offline_graph_validation",
        PASS if exported["status"] == PASS and not exported.get("inspection_errors") else FAIL,
    )
    report["bog"] = exported
    if exported["status"] == PASS:
        xml_path = output / "niagara" / f"{archive.stem}.xml"
        xml_path.write_bytes(zipfile.ZipFile(archive).read("file.xml"))
    _write_report(output, report)
    return report


def _write_report(output: Path, report: dict[str, Any]) -> None:
    reports = output / "reports"
    reports.mkdir(parents=True, exist_ok=True)
    (reports / "validation.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    lines = ["# Engineering report", ""]
    for stage, status in report["stages"].items():
        lines.append(f"- {stage}: {status}")
    lines.append("")
    lines.append("Niagara BogCheck and station runtime were not run.")
    (reports / "validation.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    provenance = {
        "source_sha256": report["source_sha256"],
        "class": report["class"],
        "profile": report["profile"],
        "pybog": report["pybog"],
        "archive_sha256": report.get("bog", {}).get("sha256"),
    }
    (output / "provenance.json").write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")


def required_gates_passed(report: dict[str, Any]) -> bool:
    stages = report["stages"]
    needed = (
        "openmodelica_syntax",
        "modelica_compilation",
        "cdl_compliance",
        "cxf_translation",
        "bog_generation",
        "offline_graph_validation",
    )
    if stages.get("functional_testing") not in (None, NOT_RUN, PASS):
        return False
    if stages.get("reference_simulation") == FAIL:
        return False
    return all(stages[name] == PASS for name in needed)


def docker_available() -> bool:
    return shutil.which("docker") is not None and _run(["docker", "info"]).returncode == 0


def rerun_in_container(argv: list[str], mounts: list[Path]) -> int:
    """Run this command inside the toolchain image. Paths must stay under the mounts."""
    image = image_reference()
    command = ["docker", "run", "--rm", "--network", "none", "-e", "HOME=/tmp"]
    if hasattr(os, "getuid"):
        command += ["--user", f"{os.getuid()}:{os.getgid()}"]
    work = Path.cwd().resolve()
    command += ["-v", f"{work}:/work", "-w", "/work"]
    for mount in mounts:
        resolved = mount.resolve()
        if resolved == work or work in resolved.parents or resolved in work.parents:
            continue
        command += ["-v", f"{resolved}:{resolved}"]
    if os.environ.get("PYBOG_PROFILE"):
        command += ["-e", f"PYBOG_PROFILE={os.environ['PYBOG_PROFILE']}"]
    command += [image, "pybog", *argv]
    print(" ".join(command), file=sys.stderr)
    return subprocess.run(command).returncode
