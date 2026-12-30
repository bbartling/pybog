"""``pybog`` command: a CXF or CDL-JSON file in, a Niagara ``.bog`` out.

::

    pybog convert Enable.jsonld -o enable.bog
    pybog convert Alarms.jsonld --param damPosHys=0.05 --policy commissioning
    pybog convert out/cxf/Buildings/Controls/OBC/ASHRAE/G36/Generic/TrimAndRespond.jsonld

A CXF file that is where modelica-json wrote it is read together with the files
of the classes it uses (``--cxf-dir`` names the directory when it is elsewhere).

The archive is written with stock blocks only. Findings that would stop a
``commissioning`` export are printed to stderr; under ``--policy commissioning``
they stop the export and no file is written.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from . import __version__
from .cdl import CommissioningExportError, ExportPolicy, cxf_to_cdl_document, import_cdl_json
from .cdl.export_policy import blocking

_CDL_CONTENT_KEYS = ("blocks", "inputs", "outputs", "connections")


def _parameter(text: str) -> tuple[str, Any]:
    name, sep, raw = text.partition("=")
    if not sep or not name:
        raise argparse.ArgumentTypeError(f"expected NAME=VALUE, got {text!r}")
    try:
        return name, json.loads(raw)
    except json.JSONDecodeError:
        return name, raw


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pybog",
        description="Translate CDL (ASHRAE 231) control sequences to Niagara .bog wire sheets.",
    )
    parser.add_argument("--version", action="version", version=f"pybog {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)
    convert = sub.add_parser(
        "convert",
        help="write a .bog from a CXF (JSON-LD) or CDL-JSON file",
        description="Write a .bog from modelica-json CXF output (-o cxf) or a CDL-JSON document.",
    )
    convert.add_argument("input", type=Path, help="CXF .jsonld or CDL-JSON .json file")
    convert.add_argument(
        "-o", "--output", type=Path, help="archive to write (default: the input name with .bog)"
    )
    convert.add_argument(
        "--format",
        choices=("auto", "cxf", "cdl"),
        default="auto",
        help="input format (default: cxf for a JSON-LD file, cdl otherwise)",
    )
    convert.add_argument(
        "--policy",
        choices=[p.value for p in ExportPolicy],
        default=ExportPolicy.EXPLORATORY.value,
        help="commissioning refuses a sequence whose archive is known to differ from the CDL",
    )
    convert.add_argument(
        "--param",
        action="append",
        type=_parameter,
        default=[],
        metavar="NAME=VALUE",
        help="value for a parameter of the CXF block (repeatable)",
    )
    convert.add_argument(
        "--cxf-dir",
        type=Path,
        metavar="DIR",
        help="directory modelica-json wrote the CXF files to, for the other classes the "
        "sequence uses (default: found from the path of the input file)",
    )
    convert.add_argument(
        "--no-note", action="store_true", help="leave the developer note off the wire sheet"
    )
    convert.add_argument(
        "--handle-base",
        type=lambda s: int(s, 0),
        default=0,
        metavar="N",
        help="offset Niagara h: handles (hex ok, e.g. 0x3000); use disjoint bases when "
        "pasting several archives into one station folder",
    )
    sub.add_parser("doctor", help="report Docker, the toolchain image, and native compilers")
    sub.add_parser("bootstrap", help="pull the pinned toolchain image")
    check = sub.add_parser("check", help="check a Modelica CDL source with OpenModelica")
    _add_source_args(check)
    simulate = sub.add_parser("simulate", help="simulate a Modelica model with OpenModelica")
    _add_source_args(simulate)
    simulate.add_argument("--stop-time", type=float, default=1.0)
    simulate.add_argument("--intervals", type=int, default=20)
    build = sub.add_parser("build", help="check, translate, and export a commissioning .bog")
    _add_source_args(build)
    build.add_argument("-o", "--output", type=Path, default=Path("runs/build"))
    build.add_argument("--param", action="append", type=_parameter, default=[], metavar="NAME=VALUE")
    build.add_argument(
        "--simulate",
        action="store_true",
        help="also simulate the class; blocks with unbound inputs fail this stage",
    )
    build.add_argument("--requirements", type=Path, help="independent requirement cases")
    build.add_argument(
        "--check-model",
        type=Path,
        help="Modelica model that drives the sequence for the requirement check",
    )
    build.add_argument(
        "--delivery",
        action="store_true",
        help="handoff build for technicians: require PASS on reference simulation and functional testing",
    )
    validate = sub.add_parser("validate", help="offline structural check of a .bog archive")
    validate.add_argument("archive", type=Path)
    report = sub.add_parser("report", help="print the engineering report from a build directory")
    report.add_argument("build_dir", type=Path)
    pack = sub.add_parser(
        "generate-test-pack",
        help="write a Niagara test pack from .bog archives; does not run Niagara",
    )
    pack.add_argument("archives", nargs="+", type=Path)
    pack.add_argument("-o", "--output", type=Path, default=Path("packs/test-pack"))
    station_check = sub.add_parser(
        "station-check",
        help="replay build I/O on a throwaway Niagara bench and compare traces (optional)",
    )
    station_check.add_argument(
        "--build-dir",
        type=Path,
        help="pybog build output directory (fills .bog, requirements, reference CSV paths)",
    )
    station_check.add_argument("--bog", type=Path, help="generated .bog archive")
    station_check.add_argument("--requirements", type=Path, help="requirement manifest JSON")
    station_check.add_argument("--reference-csv", type=Path, help="OpenModelica reference trajectory CSV")
    station_check.add_argument(
        "--manifest",
        type=Path,
        help="station I/O mapping JSON (trace columns to slot paths under parent)",
    )
    station_check.add_argument(
        "--throwaway-station",
        metavar="NAME",
        help="required for --execute: exact disposable station name (never production or a JACE)",
    )
    station_check.add_argument("--host", default=os.environ.get("PYBOG_STATION_HOST", "localhost"))
    station_check.add_argument(
        "--port",
        type=int,
        default=int(os.environ.get("PYBOG_STATION_WEB_PORT", "443")),
    )
    station_check.add_argument(
        "--verify-tls",
        action="store_true",
        help="validate the station HTTPS certificate (default: allow self-signed)",
    )
    station_check.add_argument(
        "--execute",
        action="store_true",
        help="connect and run the check (default: dry-run plan only)",
    )
    station_check.add_argument(
        "-o",
        "--evidence",
        type=Path,
        default=Path("station_evidence.json"),
        help="machine-readable evidence JSON (default: station_evidence.json)",
    )
    return parser


def _convert(args: argparse.Namespace) -> int:
    try:
        payload = json.loads(args.input.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"pybog: cannot read {args.input}: {exc}", file=sys.stderr)
        return 2
    if not isinstance(payload, dict):
        print(f"pybog: {args.input} is not a JSON object", file=sys.stderr)
        return 2
    fmt = args.format
    if fmt == "auto":
        fmt = "cxf" if "@graph" in payload or "@context" in payload else "cdl"
    if fmt == "cdl" and not payload.get("blocks"):
        print(f"pybog: {args.input} has no CDL blocks to convert", file=sys.stderr)
        return 1
    if args.param and fmt != "cxf":
        print("pybog: --param applies to CXF input only", file=sys.stderr)
        return 2
    if args.cxf_dir is not None and fmt != "cxf":
        print("pybog: --cxf-dir applies to CXF input only", file=sys.stderr)
        return 2
    output = args.output or args.input.with_suffix(".bog")
    options = {
        "policy": args.policy,
        "dev_note": not args.no_note,
        "handle_base": args.handle_base,
    }
    try:
        document = payload
        if fmt == "cxf":
            document = cxf_to_cdl_document(
                args.input, parameters=dict(args.param), cxf_dir=args.cxf_dir
            )
            if not any(document.get(key) for key in _CDL_CONTENT_KEYS):
                print(f"pybog: {args.input} has no CDL blocks to convert", file=sys.stderr)
                return 1
        builder = import_cdl_json(document, **options)
        builder.save(output)
    except CommissioningExportError as exc:
        print(f"pybog: {exc}", file=sys.stderr)
        return 1
    except KeyError as exc:
        print(f"pybog: cannot convert {args.input}: missing key {exc}", file=sys.stderr)
        return 1
    except (TypeError, ValueError) as exc:
        print(f"pybog: cannot convert {args.input}: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"pybog: cannot write {output}: {exc}", file=sys.stderr)
        return 2
    findings = blocking(builder.export_diagnostics)
    for finding in findings:
        print(finding, file=sys.stderr)
    blocks = len({d.block_id for d in builder.export_diagnostics})
    print(f"Wrote {output} ({blocks} CDL block(s))")
    if findings:
        print(f"{len(findings)} finding(s) above would stop a commissioning export.")
    return 0


def _add_source_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("source", type=Path, help="Modelica .mo file")
    parser.add_argument("--class", dest="modelica_class", help="top-level class (default: from the file)")
    parser.add_argument(
        "--backend",
        choices=("auto", "container", "native"),
        default="auto",
        help="container runs the pinned image; native uses omc and modelica-json on this machine",
    )


def _needs_container(backend: str) -> bool:
    from .engineering import docker_available, in_toolchain

    if in_toolchain() or backend == "native":
        return False
    if backend == "container":
        return True
    return docker_available()


def _source_mount(path: Path) -> Path:
    from .engineering import discover_class, source_root

    try:
        return source_root(path.resolve(), discover_class(path))
    except (OSError, ValueError):
        return path.resolve().parent


def _container_invocation(args: argparse.Namespace) -> tuple[list[str], list[str]]:
    from . import engineering

    if args.command == "generate-test-pack":
        inputs = [(path, path.resolve().parent) for path in args.archives]
        mapped, volumes = engineering.plan_container_paths(
            inputs, args.output, output_must_be_new=True
        )
        argv = ["generate-test-pack", *[mapped[path] for path in args.archives]]
        argv += ["-o", mapped[args.output]]
        return argv, volumes
    inputs = [(args.source, _source_mount(args.source))]
    if args.command == "build":
        if args.requirements:
            inputs.append((args.requirements, args.requirements.resolve().parent))
        if args.check_model:
            inputs.append((args.check_model, _source_mount(args.check_model)))
        mapped, volumes = engineering.plan_container_paths(inputs, args.output)
    else:
        mapped, volumes = engineering.plan_container_paths(inputs, None)
    argv = [args.command, mapped[args.source]]
    if getattr(args, "modelica_class", None):
        argv += ["--class", args.modelica_class]
    argv += ["--backend", "native"]
    if args.command == "build":
        argv += ["-o", mapped[args.output]]
        for item in args.param:
            argv += ["--param", f"{item[0]}={json.dumps(item[1])}"]
        if args.simulate:
            argv.append("--simulate")
        if args.requirements:
            argv += ["--requirements", mapped[args.requirements]]
        if args.check_model:
            argv += ["--check-model", mapped[args.check_model]]
    if args.command == "simulate":
        argv += ["--stop-time", str(args.stop_time), "--intervals", str(args.intervals)]
    return argv, volumes


def _run_engineering(args: argparse.Namespace) -> int:
    from . import engineering

    if _needs_container(args.backend):
        if not engineering.docker_available():
            print("pybog: Docker is not available and this process is not inside the toolchain", file=sys.stderr)
            return 2
        argv, volumes = _container_invocation(args)
        return engineering.rerun_in_container(argv, volumes)
    if not args.source.is_file():
        print(f"pybog: cannot read {args.source}", file=sys.stderr)
        return 2
    try:
        class_name = engineering.discover_class(args.source, args.modelica_class)
    except ValueError as exc:
        print(f"pybog: {exc}", file=sys.stderr)
        return 2
    if args.command != "build":
        work = Path(tempfile.mkdtemp(prefix="pybog-command-"))
    if args.command == "check":
        result = engineering.check_model(args.source.resolve(), class_name, work)
        print(json.dumps({"class": class_name, "status": result["status"]}, indent=2))
        if result["status"] != engineering.PASS:
            print(result["diagnostics"], file=sys.stderr)
            return 1
        return 0
    if args.command == "simulate":
        result = engineering.simulate_model(
            args.source.resolve(),
            class_name,
            work,
            stop_time=args.stop_time,
            intervals=args.intervals,
        )
        print(json.dumps({key: result[key] for key in ("class", "status", "rows", "result")}, indent=2))
        if result["status"] != engineering.PASS:
            print(result["diagnostics"], file=sys.stderr)
            return 1
        return 0
    try:
        if args.delivery and not args.requirements:
            print("pybog: --delivery requires --requirements and --check-model", file=sys.stderr)
            return 2
        report = engineering.build_sequence(
            args.source,
            args.output,
            class_name=class_name,
            parameters=dict(args.param),
            simulate=args.simulate,
            requirements=args.requirements,
            check_model_path=args.check_model,
            delivery=args.delivery,
        )
    except (FileExistsError, ValueError) as exc:
        print(f"pybog: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report["stages"], indent=2))
    cxf_path = (report.get("cxf") or {}).get("cxf")
    if cxf_path:
        effective = dict(report.get("parameters") or {})
        for key, value in dict(args.param).items():
            effective.setdefault(key, value)
        try:
            document = cxf_to_cdl_document(Path(cxf_path), parameters=effective)
            summary = engineering.cdl_instance_mapping_summary(document)
            print(engineering.format_cdl_mapping_fidelity_summary(summary))
        except (KeyError, TypeError, ValueError, OSError) as exc:
            print(f"pybog: could not summarize CDL fidelity: {exc}", file=sys.stderr)
    delivery = args.command == "build" and args.delivery
    if not engineering.required_gates_passed(report, delivery=delivery):
        mode = report.get("build_mode", "exploratory")
        print(
            f"pybog: {mode} build failed; see {args.output / 'reports' / 'validation.json'}",
            file=sys.stderr,
        )
        return 1
    if delivery:
        print("pybog: delivery build passed all verification gates")
    else:
        print("pybog: exploratory build (unverified for handoff until delivery gates pass)")
    print(f"Wrote {args.output}")
    return 0


def _doctor() -> int:
    from . import engineering

    lock = engineering.load_lock()
    report = {
        "pybog": __version__,
        "in_toolchain": engineering.in_toolchain(),
        "docker": engineering.docker_available(),
        "image": engineering.image_reference(lock),
        "image_present": engineering.image_present(engineering.image_reference(lock)),
        "profile": os.environ.get("PYBOG_PROFILE", lock["default_profile"]),
        "native_omc": shutil.which("omc") is not None,
        "native_node": shutil.which("node") is not None,
    }
    print(json.dumps(report, indent=2))
    if report["in_toolchain"] or report["image_present"] or (
        report["native_omc"] and report["native_node"]
    ):
        return 0
    print(
        "pybog: run pybog bootstrap with Docker running to pull the pinned image. "
        "OpenModelica and Node also work with --backend native",
        file=sys.stderr,
    )
    return 1


def _bootstrap() -> int:
    from . import engineering

    if engineering.in_toolchain():
        print("pybog: already inside the toolchain image")
        return 0
    if not engineering.docker_available():
        print("pybog: Docker is required to bootstrap the container toolchain", file=sys.stderr)
        return 2
    image = engineering.image_reference()
    if image == "pybog-toolchain:dev":
        if engineering.image_present(image):
            print(f"{image} is already present")
            return 0
        print(
            "pybog: bootstrap does not pull latest. "
            "Build pybog-toolchain:dev, or set PYBOG_TOOLCHAIN_IMAGE to "
            "ghcr.io/bbartling/pybog-toolchain@sha256:<digest>.",
            file=sys.stderr,
        )
        return 2
    print(f"Pulling {image}")
    pulled = subprocess.run(["docker", "pull", image])
    return pulled.returncode


def _validate(archive: Path) -> int:
    from .bog_inspect import inspect_bog_archive

    if not archive.is_file():
        print(f"pybog: cannot read {archive}", file=sys.stderr)
        return 2
    inspection = inspect_bog_archive(archive)
    payload = {
        "archive": str(archive),
        "offline_graph_validation": (
            "PASS" if not inspection.errors and not inspection.unresolved else "FAIL"
        ),
        "errors": inspection.errors,
        "unresolved": inspection.unresolved,
        "niagara_bogcheck": "NOT RUN",
        "note": "Offline validation is not a Niagara decode.",
    }
    print(json.dumps(payload, indent=2))
    return 0 if not inspection.errors and not inspection.unresolved else 1


def main(argv: list[str] | None = None) -> int:
    try:
        return _dispatch(argv)
    except (ValueError, OSError) as exc:
        print(f"pybog: {exc}", file=sys.stderr)
        return 2


def _dispatch(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    if args.command == "convert":
        return _convert(args)
    if args.command == "doctor":
        return _doctor()
    if args.command == "bootstrap":
        return _bootstrap()
    if args.command == "validate":
        return _validate(args.archive)
    if args.command == "generate-test-pack":
        from . import engineering
        from .test_pack import generate_test_pack

        if not engineering.in_toolchain():
            if not engineering.docker_available():
                print(
                    "pybog: generate-test-pack runs in the toolchain image",
                    file=sys.stderr,
                )
                return 2
            argv, volumes = _container_invocation(args)
            return engineering.rerun_in_container(argv, volumes)
        try:
            manifest = generate_test_pack(args.archives, args.output)
        except (FileNotFoundError, FileExistsError, ValueError, OSError) as exc:
            print(f"pybog: {exc}", file=sys.stderr)
            return 2
        print(json.dumps(manifest, indent=2))
        return 0
    if args.command == "report":
        report = args.build_dir / "reports" / "validation.json"
        if not report.is_file():
            print(f"pybog: no report at {report}", file=sys.stderr)
            return 2
        print(report.read_text(encoding="utf-8"), end="")
        return 0
    if args.command == "station-check":
        return _station_check(args)
    return _run_engineering(args)


def _station_check(args: argparse.Namespace) -> int:
    from .station.check_runner import StationCheckPlan, resolve_build_artifacts, run_station_check

    dry_run = not args.execute
    if args.execute and not args.throwaway_station:
        print(
            "pybog: --execute requires --throwaway-station naming a disposable bench station",
            file=sys.stderr,
        )
        return 2
    blocked = ("production", "jace", "prod-")
    name = (args.throwaway_station or "").casefold()
    if args.execute and any(token in name for token in blocked):
        print(
            "pybog: refused — station name looks like production; use a throwaway bench only",
            file=sys.stderr,
        )
        return 2
    archive = args.bog
    requirements = args.requirements
    reference = args.reference_csv
    manifest = args.manifest
    if args.build_dir:
        resolved_archive, resolved_req, resolved_ref = resolve_build_artifacts(args.build_dir)
        archive = archive or resolved_archive
        requirements = requirements or resolved_req
        reference = reference or resolved_ref
        manifest = manifest or (args.build_dir / "station_manifest.json")
    if not archive or not requirements or not reference or not manifest:
        print(
            "pybog: need --build-dir or explicit --bog, --requirements, --reference-csv, --manifest",
            file=sys.stderr,
        )
        return 2
    if not manifest.is_file():
        print(f"pybog: station manifest not found at {manifest}", file=sys.stderr)
        return 2
    plan = StationCheckPlan(
        throwaway_station=args.throwaway_station or "",
        host=args.host,
        port=args.port,
        verify_tls=args.verify_tls,
        build_dir=args.build_dir,
        archive=archive.resolve(),
        requirements_path=requirements.resolve(),
        reference_csv=reference.resolve(),
        manifest_path=manifest.resolve(),
        evidence_path=args.evidence.resolve(),
        dry_run=dry_run,
    )
    if dry_run:
        print(json.dumps(plan.summary(), indent=2))
        return 0
    evidence = run_station_check(plan, prompt_password=sys.stdin.isatty())
    print(json.dumps(evidence, indent=2))
    return 0 if evidence.get("station_behavior_verified") == "PASS" else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
