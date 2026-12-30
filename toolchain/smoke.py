"""Offline smoke test of the pinned toolchain.

Runs inside the image with no network. Each step is reported on its own;
a Modelica check is not treated as a simulation, and a simulation is not
treated as a Niagara result.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXAMPLE = HERE / "examples" / "PyBogExamples" / "ZoneCoolingThermostat.mo"
PROFILE = os.environ.get("PYBOG_PROFILE", "buildings14")
LIBRARIES = Path("/opt/pybog/profiles") / PROFILE
CLASS = "PyBogExamples.ZoneCoolingThermostat"


def run(args: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True)


def omc(script: str, work: Path) -> str:
    mos = work / "step.mos"
    mos.write_text(script, encoding="utf-8")
    result = run(["omc", str(mos)], cwd=work)
    output = result.stdout + result.stderr
    if result.returncode != 0 or "PYBOG_LOAD_FAILED" in output or "Error:" in output:
        raise SystemExit(output)
    return output


def load_script(extra_path: Path) -> str:
    from bog_builder.engineering import _load_script

    return (
        _load_script(LIBRARIES, PROFILE, extra_path)
        + "loadModel(PyBogExamples); getErrorString();\n"
    )


def main() -> None:
    report: dict[str, object] = {"profile": PROFILE, "steps": {}}
    verify = run([sys.executable, str(HERE / "verify.py"), PROFILE])
    report["steps"]["toolchain_lock"] = "PASS" if verify.returncode == 0 else "FAIL"
    if verify.returncode != 0:
        print(verify.stdout + verify.stderr)
        raise SystemExit(1)

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        source_root = HERE / "examples"
        checked = omc(load_script(source_root) + f"checkModel({CLASS}); getErrorString();\n", work)
        if "completed successfully" not in checked:
            print(checked)
            raise SystemExit("checkModel failed")
        report["steps"]["openmodelica_check"] = "PASS"

        compiled = omc(
            load_script(source_root) + f"translateModel({CLASS}); getErrorString();\n",
            work,
        )
        generated = work / f"{CLASS.replace('.', '/')}.c".replace("/", "_")
        # OpenModelica writes PyBogExamples.ZoneCoolingThermostat.c in cwd
        generated = work / "PyBogExamples.ZoneCoolingThermostat.c"
        if not generated.is_file():
            print(compiled)
            raise SystemExit("translateModel did not compile the example")
        report["steps"]["openmodelica_compilation"] = "PASS"

        simulated = omc(
            load_script(source_root)
            + "simulate(Buildings.Controls.OBC.CDL.Reals.Validation.Hysteresis, "
            'stopTime=1.0, numberOfIntervals=20, outputFormat="csv", '
            'fileNamePrefix="hys"); getErrorString();\n',
            work,
        )
        result_csv = work / "hys_res.csv"
        if "finished successfully" not in simulated or not result_csv.is_file():
            print(simulated)
            raise SystemExit("simulation failed")
        rows = result_csv.read_text(encoding="utf-8").splitlines()
        if len(rows) < 3 or "hysteresis.y" not in rows[0]:
            raise SystemExit("simulation result is missing hysteresis.y")
        report["steps"]["openmodelica_simulation"] = "PASS"
        report["simulation_rows"] = len(rows) - 1

        env = os.environ.copy()
        env["MODELICAPATH"] = f"{LIBRARIES}:{source_root}"
        cxf_dir = work / "cxf-out"
        parsed = subprocess.run(
            [
                "node",
                "/opt/modelica-json/app.js",
                "-i",
                str(EXAMPLE),
                "-o",
                "cxf",
                "--elementary",
                "--validate",
                "cdl",
                "-d",
                str(cxf_dir),
                "-l",
                "warn",
            ],
            env=env,
            capture_output=True,
            text=True,
        )
        cxf = cxf_dir / "cxf" / "PyBogExamples" / "ZoneCoolingThermostat.jsonld"
        if parsed.returncode != 0 or not cxf.is_file():
            print(parsed.stdout + parsed.stderr)
            raise SystemExit("CDL validation or CXF export failed")
        report["steps"]["cdl_validation_and_cxf"] = "PASS"

        archive = work / "zone_cooling_thermostat.bog"
        converted = run(
            [
                "pybog",
                "convert",
                str(cxf),
                "-o",
                str(archive),
                "--policy",
                "commissioning",
            ]
        )
        if converted.returncode != 0 or not archive.is_file():
            print(converted.stdout + converted.stderr)
            raise SystemExit("commissioning export failed")
        xml = zipfile.ZipFile(archive).read("file.xml").decode("utf-8")
        for required in ("kitControl:GreaterThan", "kitControl:And", "kitControl:Or"):
            if f't="{required}"' not in xml:
                raise SystemExit(f"archive is missing {required}")
        report["steps"]["bog_generation"] = "PASS"

        not_cdl = HERE / "examples" / "PyBogExamples" / "NotCdl.mo"
        checked_not_cdl = omc(
            load_script(source_root)
            + f'loadFile("{not_cdl}"); getErrorString();\n'
            + "checkModel(PyBogExamples.NotCdl); getErrorString();\n",
            work,
        )
        if "completed successfully" not in checked_not_cdl:
            print(checked_not_cdl)
            raise SystemExit("non-CDL fixture failed checkModel")
        rejected_cdl = subprocess.run(
            [
                "node",
                "/opt/modelica-json/app.js",
                "-i",
                str(not_cdl),
                "-o",
                "json",
                "--validate",
                "cdl",
                "-d",
                str(work / "not-cdl"),
                "-l",
                "warn",
            ],
            env=env,
            capture_output=True,
            text=True,
        )
        if rejected_cdl.returncode == 0:
            raise SystemExit("valid non-CDL model passed CDL validation")
        report["steps"]["openmodelica_check_non_cdl"] = "PASS"
        report["steps"]["cdl_validation_rejects_non_cdl"] = "PASS"

        bad = work / "Bad.mo"
        bad.write_text("block Bad\n  Real x\nend Bad;\n", encoding="utf-8")
        rejected = subprocess.run(
            ["node", "/opt/modelica-json/app.js", "-i", str(bad), "-o", "cxf", "-l", "error"],
            env=env,
            capture_output=True,
            text=True,
            cwd=work,
        )
        if rejected.returncode == 0:
            raise SystemExit("malformed source was accepted")
        report["steps"]["malformed_source_rejected"] = "PASS"

    report["niagara_bogcheck"] = "NOT RUN"
    report["niagara_runtime"] = "NOT RUN"
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()