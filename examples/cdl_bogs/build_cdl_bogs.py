#!/usr/bin/env python3
"""Generate .bog wire sheets from CDL-JSON sources under ``sources/``.

Every source is imported with an export policy (see
``bog_builder.cdl.export_policy``) and its per-block diagnostics are printed:

    python examples/cdl_bogs/build_cdl_bogs.py                      # exploratory (default)
    python examples/cdl_bogs/build_cdl_bogs.py --policy commissioning
    python examples/cdl_bogs/build_cdl_bogs.py --diagnostics-json out.json
    python examples/cdl_bogs/build_cdl_bogs.py -o /tmp/bogs                # another folder
    python examples/cdl_bogs/build_cdl_bogs.py -o out --bogcheck C:\\Niagara\\Niagara-4.15

``--bogcheck NIAGARA_HOME`` (Windows, licensed Niagara 4 install) then decodes
every written archive with BogCheck under that install's ``nre`` (archive
decode only, not a station test); see ``tools/bogcheck/README.md``.

``commissioning`` skips (and exits non-zero for) any sequence with a blocking
finding, naming each one, and removes that sequence's archive from an earlier
run so the output folder only holds accepted archives. It refuses known
differences only; accepted archives still need station validation.

The console shows blocking findings and non-stock notes (``--quiet``: blocking
only); stock diagnostics are never printed. ``--diagnostics-json`` always
records every finding, blocking or not, including for rejected sequences.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from bog_builder.bog_inspect import assert_valid_bog
from bog_builder.cdl import CommissioningExportError, import_cdl_json

HERE = Path(__file__).resolve().parent
# The evidence and validation-note helpers are repository tools (validation/),
# not part of the installed package.
sys.path.insert(0, str(HERE.parents[1]))

from validation.evidence import (  # noqa: E402
    build_manifest,
    evidence_path,
    text_sha256,
    write_manifest,
)
from validation.validation_note import (  # noqa: E402
    add_cross_engine_validation_note,
    export_summary,
    offline_evidence_for_source,
)

SOURCES = HERE / "sources"
OUTPUT = HERE
#: Source folders whose sequences may not import yet (official LBNL sequences):
#: those are reported as skipped instead of failing the build.
BEST_EFFORT = {"official"}
#: Output folders of earlier layouts: old folder -> current source folder.
LEGACY_OUTPUT = {"g36": "importer_fixtures", "g36_official": "official"}
#: Archives of sources that were removed outright (no current source to match).
RETIRED_OUTPUT = ("g36/g36_duct_static_trim_respond", "g36/g36_sat_trim_respond")


def remove_outputs(output: Path, rel: Path) -> None:
    """Delete an earlier run's archive and evidence sidecar for source ``rel``."""
    bog = output / rel.with_suffix(".bog")
    for stale in (bog, evidence_path(bog)):
        if stale.is_file():
            stale.unlink()  # generated output of an earlier run; never ship it


def remove_legacy_outputs(output: Path) -> None:
    """Archives an earlier layout wrote for sources that now live elsewhere."""
    for old, new in LEGACY_OUTPUT.items():
        for bog in sorted((output / old).glob("*.bog")):
            if (SOURCES / new / f"{bog.stem}.json").is_file():
                remove_outputs(output, Path(old) / f"{bog.stem}.json")
    for retired in RETIRED_OUTPUT:
        remove_outputs(output, Path(f"{retired}.json"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--policy",
        choices=("exploratory", "commissioning"),
        default="exploratory",
        help="export policy (default: exploratory)",
    )
    parser.add_argument(
        "--diagnostics-json",
        type=Path,
        default=None,
        help="write per-sequence export diagnostics to this JSON file",
    )
    parser.add_argument("--quiet", action="store_true", help="only print blocking findings")
    parser.add_argument(
        "-o",
        "--output-dir",
        type=Path,
        default=OUTPUT,
        help="folder for the .bog files and evidence sidecars (default: next to this script)",
    )
    parser.add_argument(
        "--bogcheck",
        metavar="NIAGARA_HOME",
        type=Path,
        default=None,
        help="after the build, decode every archive with BogCheck under this Niagara 4 install",
    )
    args = parser.parse_args(argv)
    output = args.output_dir.resolve()

    gen = HERE / "generate_elementary_sources.py"
    subprocess.run([sys.executable, str(gen)], check=True)
    remove_legacy_outputs(output)

    json_files = sorted(SOURCES.rglob("*.json"))
    if not json_files:
        raise SystemExit(f"No JSON sources under {SOURCES}")

    report: dict[str, dict] = {}
    rejected = 0
    skipped = 0
    for path in json_files:
        document = json.loads(path.read_text(encoding="utf-8"))
        rel = path.relative_to(SOURCES)
        key = rel.with_suffix("").as_posix()
        best_effort = rel.parts[0] in BEST_EFFORT
        try:
            builder = import_cdl_json(document, policy=args.policy)
        except CommissioningExportError as exc:
            rejected += 1
            report[key] = {
                "written": False,
                "diagnostics": [d.as_dict() for d in exc.all_diagnostics],
            }
            remove_outputs(output, rel)
            print(f"REJECTED {key}")
            for diag in exc.diagnostics:
                print(f"    {diag}")
            continue
        except (ValueError, KeyError) as exc:
            if not best_effort:
                raise
            skipped += 1
            remove_outputs(output, rel)
            report[key] = {"written": False, "skipped": str(exc).splitlines()[0]}
            if not args.quiet:
                print(f"SKIPPED {key}: {str(exc).splitlines()[0][:120]}")
            continue
        out_bog = output / rel.with_suffix(".bog")
        out_bog.parent.mkdir(parents=True, exist_ok=True)
        diags = builder.export_diagnostics
        add_cross_engine_validation_note(
            builder,
            rel,
            export_line=export_summary(diags),
            source_sha256=text_sha256(path),
            evidence_file=evidence_path(out_bog).name,
        )
        try:
            builder.save(str(out_bog))
        except ValueError as exc:  # a simulation-only stand-in is left in the graph
            if not best_effort:
                raise
            skipped += 1
            remove_outputs(output, rel)
            report[key] = {"written": False, "skipped": str(exc).splitlines()[0]}
            if not args.quiet:
                print(f"SKIPPED {key}: {str(exc).splitlines()[0][:120]}")
            continue
        assert_valid_bog(out_bog)
        write_manifest(
            out_bog,
            build_manifest(
                out_bog,
                source_path=path,
                source_label=f"examples/cdl_bogs/sources/{rel.as_posix()}",
                policy=args.policy,
                export_diagnostics=diags,
                offline=offline_evidence_for_source(rel, path),
                pins_path=HERE.parents[1] / "validation" / "pins.json",
            ),
        )
        report[key] = {"written": True, "diagnostics": [d.as_dict() for d in diags]}
        print(f"Wrote {out_bog.relative_to(output)}")
        for diag in diags:
            if diag.blocking or (not args.quiet and diag.fidelity.value != "stock"):
                print(f"    {diag}")

    if args.diagnostics_json:
        args.diagnostics_json.write_text(
            json.dumps({"policy": args.policy, "sequences": report}, indent=2) + "\n",
            encoding="utf-8",
        )
    written = sum(1 for r in report.values() if r["written"])
    print(f"policy={args.policy} written={written} rejected={rejected} skipped={skipped}")
    status = 1 if rejected else 0
    if args.bogcheck is not None:
        status = max(status, run_bogcheck(args.bogcheck, output))
    return status


def run_bogcheck(niagara_home: Path, target: Path) -> int:
    """Compile BogCheck for ``niagara_home`` and decode every archive under ``target``."""
    tools = HERE.parents[1] / "tools" / "bogcheck"
    work = Path(tempfile.gettempdir()) / "pybog-bogcheck"
    ps = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File"]
    home = ["-NiagaraHome", str(niagara_home)]
    try:
        subprocess.run([*ps, str(tools / "build.ps1"), *home, "-OutDir", str(work)], check=True)
        done = subprocess.run(
            [*ps, str(tools / "run.ps1"), *home, "-Target", str(target), "-OutDir", str(work)]
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f"BogCheck could not run: {exc}")
        return 1
    print(f"BogCheck log: {work / 'bogcheck-log.txt'}")
    return 0 if done.returncode == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
