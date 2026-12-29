"""Modelica/CDL engineering build: check, simulate, translate, and export.

Each stage is reported on its own. A passed OpenModelica check is not a
simulation, and neither stage is Niagara validation. Commissioning output is
written only when every required gate passes.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Any

from . import __version__
from .bog_inspect import inspect_bog_archive
from .cdl import CommissioningExportError, cxf_to_cdl_document, import_cdl_json
from .cdl.export_policy import blocking
from .cdl.human_terms import (
    all_exact_stock_line,
    approximate_classes_line,
    simulation_only_classes_line,
)
from .cdl.mapping import MappingKind, lookup_cdl_mapping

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
_PARAM_NAME = re.compile(r"^[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*$")


def load_lock() -> dict[str, Any]:
    path = Path(__file__).with_name("toolchain_lock.json")
    return json.loads(path.read_text(encoding="utf-8"))


def release_manifest_paths() -> list[Path]:
    """``pybog-toolchain.json`` locations (repo checkout or current working directory)."""
    root = Path(__file__).resolve().parents[2]
    return [root / "pybog-toolchain.json", Path.cwd() / "pybog-toolchain.json"]


def load_release_manifest() -> dict[str, Any] | None:
    for path in release_manifest_paths():
        if path.is_file():
            return json.loads(path.read_text(encoding="utf-8"))
    return None


def image_reference(lock: dict[str, Any] | None = None) -> str:
    """Image for this run. A published digest must be set explicitly."""
    lock = lock or load_lock()
    override = os.environ.get("PYBOG_TOOLCHAIN_IMAGE", "").strip()
    if override:
        if override != "pybog-toolchain:dev" and not re.fullmatch(
            r"[^@\s]+@sha256:[0-9a-f]{64}", override
        ):
            raise ValueError("Set PYBOG_TOOLCHAIN_IMAGE to a pinned digest or pybog-toolchain:dev")
        return override
    if not in_toolchain():
        manifest = load_release_manifest()
        if manifest:
            image = manifest.get("image", "")
            digest = manifest.get("image_digest", "")
            if image and digest:
                return f"{image}@{digest}"
    return "pybog-toolchain:dev"


def image_digest(image: str) -> str:
    inspected = _run(["docker", "image", "inspect", image, "--format", "{{index .RepoDigests 0}}"])
    text = inspected.stdout.strip()
    if inspected.returncode == 0 and "@sha256:" in text:
        return text.split("@", 1)[1]
    identified = _run(["docker", "image", "inspect", image, "--format", "{{.Id}}"])
    if identified.returncode == 0:
        return identified.stdout.strip()
    return ""


def image_present(image: str) -> bool:
    return (
        shutil.which("docker") is not None
        and _run(["docker", "image", "inspect", image]).returncode == 0
    )


def in_toolchain() -> bool:
    return os.environ.get("PYBOG_IN_TOOLCHAIN") == "1"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def discover_class(source: Path, explicit: str | None = None) -> str:
    text = source.read_text(encoding="utf-8")
    within = _WITHIN.search(text)
    declared = _CLASS.search(text)
    if declared is None:
        raise ValueError(f"{source}: no Modelica class declaration found")
    name = f"{within.group(1)}.{declared.group(1)}" if within else declared.group(1)
    if (
        explicit
        and explicit != name
        and not ("." not in explicit and name.rsplit(".", 1)[-1] == explicit)
    ):
        raise ValueError(f"{source} declares {name}, not {explicit}")
    return name


def driver_instantiates(text: str, class_name: str, driver: str) -> bool:
    """True when the driver declares this class, not merely the same short name."""
    # Fast preflight only. The simulation also queries the compiler for the resolved type.
    text = re.sub(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"', " ", text, flags=re.S)
    short = class_name.rsplit(".", 1)[-1]
    package = class_name.rsplit(".", 1)[0] if "." in class_name else ""
    within = _WITHIN.search(text)
    driver_package = within.group(1) if within else ""
    pattern = re.compile(
        rf"(?:(?P<qual>[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)\.)?{re.escape(short)}\s+{re.escape(driver)}\b"
    )
    for match in pattern.finditer(text):
        qualifier = match.group("qual")
        if qualifier and f"{qualifier}.{short}" == class_name:
            return True
        if qualifier == package and package:
            return True
        if qualifier is None and (not package or driver_package == package):
            return True
    return False


def _copy_once(source: Path, target: Path) -> None:
    if target.exists():
        if target.read_bytes() != source.read_bytes():
            raise ValueError(f"conflicting Modelica sources for {target.name}")
        return
    shutil.copy2(source, target)


def _snapshot_model(source: Path, class_name: str, destination: Path) -> Path:
    """Copy the Modelica files the build will read into a private directory."""
    destination.mkdir(parents=True, exist_ok=True)
    try:
        libraries = _libraries(_profile()).resolve()
    except FileNotFoundError:
        libraries = None
    # A library class stays on MODELICAPATH. Copy only the selected file so the
    # build does not duplicate the installed Buildings tree.
    if libraries is not None and _under(source.resolve(), libraries):
        target = destination / source.name
        _copy_once(source, target)
        return target
    root = source_root(source, class_name)
    if root == source.parent:
        target = destination / source.name
        _copy_once(source, target)
        package = source.parent / "package.mo"
        if package.is_file():
            _copy_once(package, destination / "package.mo")
        return target
    package_dir = source.parent
    for item in package_dir.glob("*.mo"):
        if not item.is_file():
            continue
        target = destination / item.relative_to(root)
        target.parent.mkdir(parents=True, exist_ok=True)
        _copy_once(item, target)
    cursor = package_dir.parent
    while cursor != root and _under(cursor, root):
        package = cursor / "package.mo"
        if package.is_file():
            target = destination / package.relative_to(root)
            target.parent.mkdir(parents=True, exist_ok=True)
            _copy_once(package, target)
        cursor = cursor.parent
    return destination / source.relative_to(root)


def _copy_source_closure(source: Path, destination: Path) -> None:
    """Copy the selected file and the sibling Modelica files in its package."""
    package = source.parent / "package.mo"
    if package.is_file():
        for item in sorted(source.parent.iterdir()):
            if item.is_file() and item.suffix == ".mo":
                shutil.copy2(item, destination / item.name)
        return
    shutil.copy2(source, destination / source.name)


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


def _run(args: list[str], *, cwd: Path | None = None, env: dict[str, str] | None = None):
    return subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True)


def _omc(script: str, work: Path) -> subprocess.CompletedProcess:
    mos = work / "step.mos"
    mos.write_text(script, encoding="utf-8")
    return _run(["omc", str(mos)], cwd=work)


def _load_script(libraries: Path, profile: str, extra: Path) -> str:
    expected = load_lock()["profiles"][profile]["libraries"]
    files = {
        "Complex": "Complex.mo",
        "ModelicaServices": "ModelicaServices/package.mo",
        "Modelica": "Modelica/package.mo",
        "Buildings": "Buildings/package.mo",
    }
    script = f'setModelicaPath("{libraries}:{extra}");\n'
    for package, filename in files.items():
        version = expected.get(package, expected["Modelica"])["version"]
        script += (
            f'if not loadFile("{libraries / filename}") then print("PYBOG_LOAD_FAILED {package}"); end if; getErrorString();\n'
            f'if getVersion({package}) <> "{version}" then print("PYBOG_LOAD_FAILED {package} version"); end if;\n'
        )
    return script


def _omc_clean(output: str) -> bool:
    return "PYBOG_LOAD_FAILED" not in output and "Error:" not in output


def _parameter_script(class_name: str, parameters: dict[str, Any] | None) -> str:
    if not parameters:
        return ""
    lines = []
    for key, value in parameters.items():
        if not _PARAM_NAME.fullmatch(key) or "." in key:
            raise ValueError(f"unsupported parameter name {key}")
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(float(value))
        ):
            raise ValueError(f"parameter {key} must be a finite number")
        lines.append(
            f"if not setParameterValue({class_name}, {key}, {value}) then\n"
            f'  print("PYBOG_PARAMETER_FAILED {key}");\n'
            "end if;\n"
            "getErrorString();\n"
        )
    return "".join(lines)


_CONNECTOR_CAUSALITY = re.compile(
    r'<ScalarVariable\s+name="([^"]+)"[^>]*\scausality="(input|output)"',
    re.I,
)


def controller_connectors_from_init(work: Path, class_name: str) -> dict[str, frozenset[str]]:
    """Public controller connectors from a translateModel ``*_init.xml``."""
    path = work / f"{class_name}_init.xml"
    if not path.is_file():
        return {"inputs": frozenset(), "outputs": frozenset()}
    inputs: set[str] = set()
    outputs: set[str] = set()
    for match in _CONNECTOR_CAUSALITY.finditer(path.read_text(encoding="utf-8", errors="replace")):
        name, causality = match.group(1), match.group(2).lower()
        if "." in name:
            continue
        (outputs if causality == "output" else inputs).add(name)
    return {"inputs": frozenset(inputs), "outputs": frozenset(outputs)}


def _compiled_parameters(work: Path, class_name: str) -> dict[str, float]:
    path = work / f"{class_name}_init.xml"
    if not path.is_file():
        return {}
    found: dict[str, float] = {}
    name = None
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        stripped = line.strip()
        if stripped.startswith('name = "'):
            name = stripped.split('"', 2)[1]
        elif name and 'start="' in stripped and stripped.startswith(("<Real", "<Integer")):
            found[name] = float(stripped.split('start="', 1)[1].split('"', 1)[0])
            name = None
        elif stripped.startswith("</ScalarVariable>"):
            name = None
    return found


def check_model(
    source: Path,
    class_name: str,
    work: Path,
    parameters: dict[str, Any] | None = None,
) -> dict[str, Any]:
    profile = _profile()
    libraries = _libraries(profile)
    root = source_root(source, class_name)
    package = source.parent / "package.mo"
    load_package = f'loadFile("{package}"); getErrorString();\n' if package.is_file() else ""
    script = (
        _load_script(libraries, profile, root)
        + load_package
        + f'loadFile("{source}"); getErrorString();\n'
        + _parameter_script(class_name, parameters)
        + f"checkModel({class_name}); getErrorString();\n"
    )
    result = _omc(script, work)
    output = result.stdout + result.stderr
    ok = (
        result.returncode == 0
        and "completed successfully" in output
        and _omc_clean(output)
        and "PYBOG_PARAMETER_FAILED" not in output
    )
    return {
        "status": PASS if ok else FAIL,
        "class": class_name,
        "parameters": parameters or {},
        "diagnostics": output.strip(),
    }


def _override_clause(parameters: dict[str, Any] | None, prefix: str = "") -> str:
    if not parameters:
        return ""
    parts = []
    for key, value in parameters.items():
        if prefix and not key.startswith(prefix + "."):
            name = f"{prefix}.{key}"
        else:
            name = key
        if not _PARAM_NAME.fullmatch(name):
            raise ValueError(f"unsupported parameter name {key}")
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"parameter {key} must be a finite number")
        if not math.isfinite(float(value)):
            raise ValueError(f"parameter {key} must be a finite number")
        parts.append(f"{name}={value}")
    return ', simflags="-override ' + ",".join(parts) + '"'


def compile_model(
    source: Path,
    class_name: str,
    work: Path,
    parameters: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Translate the class to C. This is compilation, unlike checkModel."""
    profile = _profile()
    libraries = _libraries(profile)
    root = source_root(source, class_name)
    package = source.parent / "package.mo"
    load_package = f'loadFile("{package}"); getErrorString();\n' if package.is_file() else ""
    script = (
        _load_script(libraries, profile, root)
        + load_package
        + f'loadFile("{source}"); getErrorString();\n'
        + _parameter_script(class_name, parameters)
        + f"translateModel({class_name}); getErrorString();\n"
    )
    result = _omc(script, work)
    output = result.stdout + result.stderr
    generated = work / f"{class_name}.c"
    compiled = _compiled_parameters(work, class_name)
    mismatches = []
    for key, value in (parameters or {}).items():
        if key not in compiled or abs(compiled[key] - float(value)) > 1e-9:
            mismatches.append(key)
    ok = (
        result.returncode == 0
        and generated.is_file()
        and not mismatches
        and _omc_clean(output)
        and "PYBOG_PARAMETER_FAILED" not in output
    )
    diagnostics = output.strip()
    if mismatches:
        diagnostics = (
            diagnostics + "\ncompiled parameters do not match: " + ", ".join(mismatches)
        ).strip()
    return {
        "status": PASS if ok else FAIL,
        "class": class_name,
        "parameters": parameters or {},
        "compiled_parameters": {
            key: compiled[key] for key in (parameters or {}) if key in compiled
        },
        "generated": str(generated) if generated.is_file() else None,
        "diagnostics": diagnostics,
    }


def simulate_model(
    source: Path,
    class_name: str,
    work: Path,
    *,
    stop_time: float,
    intervals: int,
    parameters: dict[str, Any] | None = None,
    parameter_prefix: str = "",
    expected_controller: str | None = None,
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
        + (f"getComponents({class_name}); getErrorString();\n" if expected_controller else "")
        + f"simulate({class_name}, stopTime={stop_time}, numberOfIntervals={intervals}, "
        + f'outputFormat="csv", fileNamePrefix="{prefix}"'
        + _override_clause(parameters, parameter_prefix)
        + "); getErrorString();\n"
    )
    result = _omc(script, work)
    output = result.stdout + result.stderr
    csv_path = work / f"{prefix}_res.csv"
    ok = result.returncode == 0 and "finished successfully" in output and csv_path.is_file()
    ok = ok and _omc_clean(output)
    if expected_controller:
        components = re.findall(r"\{([\w.]+),\s*(\w+),", re.sub(r'"(?:\\.|[^"\\])*"', "", output))
        if [typ for typ, instance in components if instance == parameter_prefix] != [
            expected_controller
        ]:
            ok = False
            output += f"\nDriver does not resolve {parameter_prefix} to {expected_controller}"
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


def translate_cxf(source: Path, work: Path, class_name: str | None = None) -> dict[str, Any]:
    profile = _profile()
    libraries = _libraries(profile)
    class_name = class_name or discover_class(source)
    root = source_root(source, class_name)
    app = Path(os.environ.get("PYBOG_MODELICA_JSON", "/opt/modelica-json/app.js"))
    if not app.is_file():
        return {
            "status": FAIL,
            "cdl_status": FAIL,
            "diagnostics": f"modelica-json not found at {app}",
        }
    out = work / "mj"
    env = os.environ.copy()
    env["MODELICAPATH"] = f"{libraries}:{root}"
    validated = _run(
        [
            "node",
            str(app),
            "-i",
            str(source),
            "-o",
            "json",
            "--validate",
            "cdl",
            "-d",
            str(out / "cdl"),
            "-l",
            "warn",
        ],
        env=env,
    )
    cdl_ok = validated.returncode == 0
    result = _run(
        [
            "node",
            str(app),
            "-i",
            str(source),
            "-o",
            "cxf",
            "--elementary",
            "-d",
            str(out),
            "-l",
            "warn",
        ],
        env=env,
    )
    cxf = out / "cxf" / Path(*class_name.split(".")).with_suffix(".jsonld")
    cxf_ok = result.returncode == 0 and cxf.is_file()
    return {
        "status": PASS if cdl_ok and cxf_ok else FAIL,
        "cdl_status": PASS if cdl_ok else FAIL,
        "cxf_status": PASS if cxf_ok else FAIL,
        "cxf": str(cxf) if cxf.is_file() else None,
        "cxf_dir": str(out / "cxf"),
        "diagnostics": (
            validated.stdout + validated.stderr + result.stdout + result.stderr
        ).strip(),
    }


def cdl_instance_mapping_summary(document: dict[str, Any]) -> dict[str, Any]:
    """Count CDL block instances by kitControl mapping tier (for human-facing build notes)."""
    tiers = {"exact": 0, "approximate": 0, "offline_only": 0, "unsupported": 0}
    approximate: list[str] = []
    offline_only: list[str] = []
    for block in document.get("blocks") or []:
        cls = block.get("class", "")
        row = lookup_cdl_mapping(cls)
        if row is None or not row.supported:
            tiers["unsupported"] += 1
            continue
        if row.offline_only:
            tiers["offline_only"] += 1
            if cls not in offline_only:
                offline_only.append(cls)
        elif row.kind == MappingKind.EXACT:
            tiers["exact"] += 1
        else:
            tiers["approximate"] += 1
            if cls not in approximate:
                approximate.append(cls)
    return {
        "tiers": tiers,
        "approximate_classes": sorted(approximate),
        "offline_only_classes": sorted(offline_only),
    }


def format_cdl_mapping_fidelity_summary(summary: dict[str, Any]) -> str:
    """Stdout summary after ``pybog build`` (plain language; see ``cdl-kitcontrol-glossary``)."""
    approx = summary.get("approximate_classes") or []
    offline = summary.get("offline_only_classes") or []
    lines: list[str] = []
    if offline:
        lines.append(simulation_only_classes_line(offline))
    if approx:
        lines.append(approximate_classes_line(approx))
    if not lines:
        return all_exact_stock_line()
    return "CDL kitControl fidelity (see docs/cdl-kitcontrol-glossary.md):\n" + "\n".join(
        f"  - {line}" for line in lines
    )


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
    ok = (
        not inspection.errors
        and not inspection.unresolved
        and _KITCONTROL.search(xml.decode("utf-8")) is not None
    )
    digest = sha256_file(archive) if archive.exists() else ""
    if not ok and archive.exists():
        archive.unlink()
    return {
        "status": PASS if ok else FAIL,
        "archive": str(archive) if ok else "",
        "sha256": digest if ok else "",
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
    delivery: bool = False,
) -> dict[str, Any]:
    source = source.resolve()
    output = output.resolve()
    name = discover_class(source, class_name)
    if delivery and requirements is None:
        raise ValueError("delivery builds require --requirements and --check-model")
    if requirements is not None:
        from .requirements import load_requirements

        spec = load_requirements(requirements)
        if spec["class"] != name:
            raise ValueError(
                f"requirements class {spec['class']} does not match selected class {name}"
            )
        if check_model_path is None:
            raise ValueError("requirements need --check-model")
        model_path = check_model_path.resolve()
        model_name = discover_class(model_path, spec.get("check_class"))
        if spec.get("check_class") and spec["check_class"] != model_name:
            raise ValueError(
                f"requirements check class {spec['check_class']} does not match {model_name}"
            )
        driver = spec.get("driver", "seq")
        driver_text = model_path.read_text(encoding="utf-8")
        if not driver_instantiates(driver_text, name, driver):
            raise ValueError(f"{model_path} does not instantiate {name} as {driver}")
    if output.exists() and any(output.iterdir()):
        raise FileExistsError(f"{output} is not empty; choose a new build directory")
    output.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".pybog-build-", dir=output.parent))
    try:
        report = _build_into(
            source,
            staging,
            name=name,
            parameters=parameters,
            simulate=simulate,
            stop_time=stop_time,
            intervals=intervals,
            requirements=requirements,
            check_model_path=check_model_path,
            delivery=delivery,
        )
        _publish_build(staging, output, report)
    except Exception:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    return report


def _publish_build(staging: Path, output: Path, report: dict[str, Any]) -> None:
    if not required_gates_passed(report, delivery=report.get("build_mode") == "delivery"):
        niagara = staging / "niagara"
        if niagara.exists():
            shutil.rmtree(niagara)
    export_dir = staging / "intermediate" / "export"
    if export_dir.is_dir():
        for archive in export_dir.glob("*.bog"):
            archive.unlink()
    if output.exists():
        if any(output.iterdir()):
            raise FileExistsError(f"{output} is not empty; choose a new build directory")
        output.rmdir()
    staging.rename(output)
    _rewrite_report_paths(output, staging, report)


def _rewrite_report_paths(output: Path, staging: Path, report: dict[str, Any]) -> None:
    old = str(staging)
    new = str(output)

    def rewrite(value: Any) -> Any:
        if isinstance(value, str):
            return value.replace(old, new)
        if isinstance(value, list):
            return [rewrite(item) for item in value]
        if isinstance(value, dict):
            return {key: rewrite(item) for key, item in value.items()}
        return value

    rewritten = rewrite(report)
    report.clear()
    report.update(rewritten)
    _write_report(output, report)


def _build_into(
    source: Path,
    output: Path,
    *,
    name: str,
    parameters: dict[str, Any] | None,
    simulate: bool,
    stop_time: float,
    intervals: int,
    requirements: Path | None,
    check_model_path: Path | None,
    delivery: bool = False,
) -> dict[str, Any]:
    output.mkdir(parents=True, exist_ok=True)
    source_dir = output / "source"
    source_dir.mkdir(parents=True, exist_ok=True)
    _copy_source_closure(source, source_dir)
    if check_model_path is not None and check_model_path.is_file():
        shutil.copy2(check_model_path, source_dir / check_model_path.name)
    work = output / "intermediate"
    work.mkdir(parents=True, exist_ok=True)
    modelica_dir = work / "modelica"
    selected_hash = sha256_file(source)
    source = _snapshot_model(source, name, modelica_dir)
    if check_model_path is not None and check_model_path.is_file():
        check_model_path = _snapshot_model(
            check_model_path, discover_class(check_model_path), modelica_dir
        )
    if (
        sha256_file(source) != selected_hash
        or sha256_file(source_dir / source.name) != selected_hash
    ):
        raise ValueError("selected controller changed while copying")
    report: dict[str, Any] = {
        "source": str(source),
        "source_sha256": sha256_file(source),
        "class": name,
        "profile": _profile(),
        "pybog": __version__,
        "build_mode": "delivery" if delivery else "exploratory",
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
    spec = None
    if requirements is not None:
        frozen = source_dir / requirements.name
        _copy_once(requirements, frozen)
        requirements = frozen
        from .requirements import load_requirements

        spec = load_requirements(requirements)
        if spec["class"] != name:
            raise ValueError(
                f"requirements class {spec['class']} does not match selected class {name}"
            )
        merged = dict(spec.get("parameters") or {})
        for key, value in (parameters or {}).items():
            if key in merged and merged[key] != value:
                raise ValueError(f"parameter {key} differs between requirements and --param")
            merged[key] = value
        parameters = merged
    report["parameters"] = parameters or {}

    checked = check_model(source, name, work, parameters)
    _stage(report, "openmodelica_syntax", checked["status"])
    _stage(report, "modelica_compilation", NOT_RUN)
    report["check"] = checked
    if checked["status"] != PASS:
        _write_report(output, report)
        return report

    compiled = compile_model(source, name, work, parameters)
    _stage(report, "modelica_compilation", compiled["status"])
    report["compilation"] = compiled
    if compiled["status"] != PASS:
        _write_report(output, report)
        return report

    if spec is not None:
        from .requirements import check_trace

        if check_model_path is None:
            raise ValueError("requirements need --check-model")
        model_path = check_model_path.resolve()
        model_name = discover_class(model_path, spec.get("check_class"))
        if spec.get("check_class") and spec["check_class"] != model_name:
            raise ValueError(
                f"requirements check class {spec['check_class']} does not match {model_name}"
            )
        driver = spec.get("driver", "seq")
        driver_text = model_path.read_text(encoding="utf-8")
        if not driver_instantiates(driver_text, name, driver):
            raise ValueError(f"{model_path} does not instantiate {name} as {driver}")
        simulated = simulate_model(
            model_path,
            model_name,
            work,
            stop_time=float(spec.get("stop_time", stop_time)),
            intervals=int(spec.get("intervals", intervals)),
            parameters=parameters,
            parameter_prefix=driver,
            expected_controller=name,
        )
        report["parameters"] = parameters
        _stage(report, "reference_simulation", simulated["status"])
        report["simulation"] = {
            key: simulated[key] for key in ("status", "class", "rows", "result", "diagnostics")
        }
        if simulated["status"] != PASS or not simulated["result"]:
            _stage(report, "functional_testing", FAIL)
            _write_report(output, report)
            return report
        connectors = controller_connectors_from_init(work, name)
        checked_trace = check_trace(
            spec,
            Path(simulated["result"]),
            spec.get("output", "seq.yFan"),
            engineering_mode=True,
            driver=driver,
            controller_outputs=connectors["outputs"],
            controller_inputs=connectors["inputs"],
        )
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
        simulated = simulate_model(
            source,
            name,
            work,
            stop_time=stop_time,
            intervals=intervals,
            parameters=parameters,
        )
        _stage(report, "reference_simulation", simulated["status"])
        report["simulation"] = {
            key: simulated[key] for key in ("status", "class", "rows", "result", "diagnostics")
        }
        if simulated["status"] != PASS:
            _write_report(output, report)
            return report
    else:
        _stage(report, "reference_simulation", NOT_RUN)

    translated = translate_cxf(source, work, name)
    _stage(report, "cdl_compliance", translated["cdl_status"])
    _stage(report, "cxf_translation", translated.get("cxf_status", FAIL))
    report["cxf"] = translated
    if translated["cdl_status"] != PASS or translated.get("cxf_status") != PASS:
        _write_report(output, report)
        return report

    archive = output / "niagara" / f"{name.rsplit('.', 1)[-1]}.bog"
    staged = work / "export" / archive.name
    staged.parent.mkdir(parents=True, exist_ok=True)
    exported = export_bog(Path(translated["cxf"]), staged, parameters or {})
    if exported["status"] == PASS:
        archive.parent.mkdir(parents=True, exist_ok=True)
        partial = archive.with_name(archive.name + ".partial")
        try:
            shutil.copy2(staged, partial)
            partial.replace(archive)
        except OSError:
            if partial.exists():
                partial.unlink()
            if archive.exists():
                archive.unlink()
            raise
        exported["archive"] = str(archive)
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
        "image": os.environ.get(
            "PYBOG_TOOLCHAIN_IMAGE", image_reference() if in_toolchain() else ""
        ),
        "image_digest": os.environ.get("PYBOG_TOOLCHAIN_DIGEST", ""),
        "parameters": report.get("parameters", {}),
    }
    (output / "provenance.json").write_text(
        json.dumps(provenance, indent=2) + "\n", encoding="utf-8"
    )


def required_gates_passed(report: dict[str, Any], *, delivery: bool = False) -> bool:
    stages = report["stages"]
    needed = (
        "openmodelica_syntax",
        "modelica_compilation",
        "cdl_compliance",
        "cxf_translation",
        "bog_generation",
        "offline_graph_validation",
    )
    if delivery:
        if stages.get("reference_simulation") != PASS:
            return False
        if stages.get("functional_testing") != PASS:
            return False
    else:
        if stages.get("functional_testing") not in (None, NOT_RUN, PASS):
            return False
        if stages.get("reference_simulation") == FAIL:
            return False
    return all(stages[name] == PASS for name in needed)


def docker_available() -> bool:
    return shutil.which("docker") is not None and _run(["docker", "info"]).returncode == 0


def _resolved(path: Path) -> Path:
    if path.exists() or path.is_symlink():
        return path.resolve()
    return path.parent.resolve() / path.name


def _under(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
    except ValueError:
        return False
    return True


def plan_container_paths(
    inputs: list[tuple[Path, Path | None]],
    output: Path | None,
    *,
    output_must_be_new: bool = False,
    cwd: Path | None = None,
) -> tuple[dict[Path, str], list[str]]:
    """Map host paths to Linux paths and return docker volume arguments.

    Each input is ``(path, mount_root)``. ``mount_root`` is the directory that
    must stay visible, such as a Modelica source root. The working directory is
    mounted read-only at ``/work``. The output location is mounted writable.
    """
    cwd = (cwd or Path.cwd()).resolve()
    volumes = [f"{cwd}:/work:ro"]
    mapped: dict[Path, str] = {}
    for path, _ in inputs:
        resolved = _resolved(path)
        if not _under(resolved, cwd):
            raise ValueError("input outside project directory")
        mapped[path] = "/work/" + resolved.relative_to(cwd).as_posix()

    if output is not None:
        if output.is_symlink() or (output_must_be_new and output.exists()):
            raise ValueError("choose a fresh output directory")
        output_parent = output.parent
        output_parent.mkdir(parents=True, exist_ok=True)
        parent = output_parent.resolve()
        if parent == cwd:
            raise ValueError("use a dedicated output parent such as runs/build")
        elif any(_under(_resolved(path), parent) for path, _ in inputs) or _under(cwd, parent):
            raise ValueError("output parent would expose input files for writing")
        elif _under(parent, cwd):
            relative = parent.relative_to(cwd).as_posix()
            destination = "/work/" + relative
            volumes.append(f"{parent}:{destination}:rw")
            mapped[output] = destination + "/" + output.name
        else:
            parent_mapped = f"/pybog/m1/{parent.name}"
            volumes.append(f"{parent}:{parent_mapped}:rw")
            mapped[output] = parent_mapped.rstrip("/") + "/" + output.name
    return mapped, volumes


def rerun_in_container(argv: list[str], volumes: list[str]) -> int:
    """Run this command inside the selected toolchain image."""
    image = image_reference()
    if not image_present(image):
        print(
            f"pybog: toolchain image {image} is not present. "
            "Build pybog-toolchain:dev or set PYBOG_TOOLCHAIN_IMAGE to a digest.",
            file=sys.stderr,
        )
        return 2
    digest = image_digest(image)
    command = [
        "docker",
        "run",
        "--rm",
        "--network",
        "none",
        "-e",
        "HOME=/tmp",
        "-e",
        f"PYBOG_TOOLCHAIN_IMAGE={image}",
        "-e",
        f"PYBOG_TOOLCHAIN_DIGEST={digest}",
    ]
    if hasattr(os, "getuid"):
        command += ["--user", f"{os.getuid()}:{os.getgid()}"]
    for volume in volumes:
        command += ["-v", volume]
    command += ["-w", "/work"]
    if os.environ.get("PYBOG_PROFILE"):
        command += ["-e", f"PYBOG_PROFILE={os.environ['PYBOG_PROFILE']}"]
    command += [image, "pybog", *argv]
    print(" ".join(command), file=sys.stderr)
    return subprocess.run(command).returncode
