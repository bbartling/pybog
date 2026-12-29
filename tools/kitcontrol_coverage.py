#!/usr/bin/env python3
"""Write docs/kitcontrol-coverage.md: which kitControl blocks the CDL importer emits.

The registry has one row per elementary block class of the CDL package of the
Modelica Buildings Library v14.0.0. For every class the importer lowers, the
table lists the mapping kind, the kitControl blocks its lowering actually emits
(found by importing the elementary example that uses it), the example .bog that
proves it saves, and the LBNL validation cases that replay it. The classes it
does not lower are listed with the reason, then the names the importer accepts
that are not v14 classes. A last table lists every component in the public
kitControl guide with the CDL classes that use it.

    python tools/kitcontrol_coverage.py          # rewrite the doc
    python tools/kitcontrol_coverage.py --check  # exit 1 if the doc is stale
    python tools/kitcontrol_coverage.py --buildings PATH
        # compare the registry's class list with a checkout of the library
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from bog_builder.cdl import import_cdl_json  # noqa: E402
from bog_builder.cdl.mapping import (  # noqa: E402
    CDL_ALIAS_MAPPINGS,
    CDL_KITCONTROL_MAPPINGS,
    CDL_V14_ELEMENTARY_CLASSES,
    MappingKind,
    coverage_summary,
)

ELEMENTARY = REPO / "examples" / "cdl_bogs" / "sources" / "elementary"
OFFICIAL = REPO / "examples" / "cdl_bogs" / "sources" / "official"
CASES = REPO / "validation" / "cases.json"
DOC = REPO / "docs" / "kitcontrol-coverage.md"
CDL = "Buildings.Controls.OBC.CDL."
#: Packages of the CDL package that hold no elementary block classes.
NOT_BLOCKS = ("Interfaces", "Types", "Validation", "BaseClasses")

#: Lowerings added after the last BogCheck run. An official sequence that uses
#: one of these classes now saves, but its archive has not been decoded under
#: Niagara, so it is not named as a proving bog for any class. Remove an entry
#: once BogCheck has passed on such an archive.
NOT_BOGCHECKED = frozenset({CDL + "Routing.BooleanExtractor"})

#: Component names from the vendor's kitControl guide (Workbench Help; not kept in this repository).
GUIDE_COMPONENTS = (
    "AbsValue Add AlarmCountToRelay And ArcCosine ArcSine ArcTangent Average BooleanConst "
    "BooleanDelay BooleanLatch BooleanSelect BooleanSwitch BooleanToStatusBoolean "
    "BqlExprComponent ChangeOfStateCountAlarmExt Cosine Counter CurrentTime DegreeDays "
    "DigitalInputDemux Divide DoubleToStatusNumeric ElapsedActiveTimeAlarmExt "
    "ElectricalDemandLimit EnumConst EnumLatch EnumSelect EnumSwitch EnumToStatusEnum Equal "
    "Exponential Factorial FloatToStatusNumeric GreaterThan GreaterThanEqual IntToStatusNumeric "
    "InterstartDelayControl InterstartDelayMaster LeadLagCycles LeadLagRuntime LessThan "
    "LessThanEqual LogBase10 LogNatural LongToStatusNumeric LoopAlarmExt LoopPoint Maximum "
    "MinMaxAvg Minimum Modulus MultiVibrator Multiply Negative NightPurge Not NotEqual "
    "NumericBitAnd NumericBitOr NumericBitXor NumericConst NumericDelay NumericLatch "
    "NumericSelect NumericSwitch NumericToBitsDemux NumericUnitConverter OneShot "
    "OptimizedStartStop Or OutsideAirOptimization Power Psychrometric RaiseLower Ramp Random "
    "Reset SequenceBinary SequenceLinear SetpointLoadShed SetpointOffset ShedControl Sine "
    "SineWave SlidingWindowDemandCalc SquareRoot StatusBooleanToBoolean StatusDemux "
    "StatusEnumToEnum StatusEnumToInt StatusEnumToStatusBoolean StatusEnumToStatusNumeric "
    "StatusNumericToDouble StatusNumericToFloat StatusNumericToInt StatusNumericToStatusEnum "
    "StatusNumericToStatusString StatusStringToStatusNumeric StringConcat StringConst "
    "StringIndexOf StringLatch StringLen StringSelect StringSubstring StringTest "
    "StringToStatusString StringTrim Subtract Tangent TimeDifference Tstat Xor"
).split()


def _short(cls: str) -> str:
    return cls.removeprefix(CDL).removeprefix("Buildings.Controls.OBC.")


def _docs(folder: Path) -> list[tuple[str, dict]]:
    return [
        (p.stem, json.loads(p.read_text(encoding="utf-8")))
        for p in sorted(folder.glob("*.json"), key=lambda p: p.name)
    ]


def _emitted(doc: dict, cls: str) -> set[str]:
    """kitControl types created for the blocks of class ``cls`` in ``doc``."""
    builder = import_cdl_json(doc, dev_note=False)
    ids = [b["id"] for b in doc["blocks"] if b["class"] == cls]
    types: set[str] = set()
    for name, comp in builder._components.items():
        if any(name == i or name.startswith(i + "__") for i in ids):
            types.add(comp["type"])
    return types


def _emitted_alone(cls: str) -> set[str]:
    """kitControl types created for one block of ``cls`` with default parameters.

    Used for a class that no example document contains. Empty when the class
    cannot be imported without parameters or connections.
    """
    doc = {"name": "Probe", "blocks": [{"id": "blk", "class": cls, "parameters": {}}]}
    try:
        return _emitted(doc, cls)
    except (ValueError, KeyError, TypeError):
        return set()


def _saveable(doc: dict) -> bool:
    """True when the exploratory import uses stock blocks only (the archive saves)."""
    try:
        builder = import_cdl_json(doc, dev_note=False)
    except (ValueError, KeyError):
        return False
    return not any(c["type"].startswith("cdlSim:") for c in builder._components.values())


def collect() -> list[dict]:
    elementary = _docs(ELEMENTARY)
    official = _docs(OFFICIAL)
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    case_ids: dict[str, list[str]] = defaultdict(list)
    for case in cases if isinstance(cases, list) else cases.get("cases", []):
        if case.get("kind") != "lbnl_reference":
            continue
        # "CDL.Logical.Validation.Latch" replays "Logical.Latch"
        name = case["name"].replace("G36 ", "ASHRAE.G36.").removeprefix("CDL.").replace(".Validation.", ".")
        for m in CDL_KITCONTROL_MAPPINGS + CDL_ALIAS_MAPPINGS:
            short = _short(m.cdl_class)
            if name == short or (short.startswith("ASHRAE.") and name.startswith(short)):
                case_ids[m.cdl_class].append(case["id"])
    rows = []
    aliases = {m.cdl_class for m in CDL_ALIAS_MAPPINGS}
    for m in sorted(CDL_KITCONTROL_MAPPINGS + CDL_ALIAS_MAPPINGS, key=lambda m: m.cdl_class):
        used_in = [stem for stem, d in elementary if any(b["class"] == m.cdl_class for b in d["blocks"])]
        in_official = sum(1 for _, d in official if any(b["class"] == m.cdl_class for b in d["blocks"]))
        emitted: set[str] = set()
        bog = ""
        if not m.supported:
            pass
        elif used_in:
            emitted = _emitted(dict(elementary)[used_in[0]], m.cdl_class)
            bog = f"elementary/{used_in[0]}.bog"
        else:
            for stem, d in official:
                if any(b["class"] == m.cdl_class for b in d["blocks"]) and _saveable(d):
                    emitted = _emitted(d, m.cdl_class)
                    if not any(b["class"] in NOT_BOGCHECKED for b in d["blocks"]):
                        bog = f"official/{stem}.bog"
                        break
        if not emitted and m.supported:
            emitted = _emitted_alone(m.cdl_class)
        if not emitted and m.supported and m.kitcontrol_type:
            emitted = {m.kitcontrol_type}
        rows.append(
            {
                "cls": m.cdl_class,
                "kind": m.kind,
                "emitted": sorted(emitted),
                "bog": bog,
                "cases": sorted(case_ids.get(m.cdl_class, [])),
                "official": in_official,
                "notes": m.notes,
                "alias": m.cdl_class in aliases,
                "v14": m.v14_class,
            }
        )
    return rows


def _kind_label(row: dict) -> str:
    if any(t.startswith("cdlSim:") for t in row["emitted"]):
        return "offline only"
    if row["kind"] == MappingKind.EXACT:
        return "exact"
    if row["kind"] == MappingKind.APPROXIMATE:
        return "approximate"
    return row["kind"].value


def _types(types: list[str]) -> str:
    stock = [t.split(":", 1)[1] for t in types if t.startswith("kitControl:")]
    other = [t for t in types if not t.startswith("kitControl:")]
    parts = [f"`{t}`" for t in stock] + [f"`{t}`" for t in other]
    return ", ".join(parts) if parts else "no block"


def _class_row(r: dict) -> str:
    note = r["notes"].replace("|", "/").replace("\n", " ")
    cases = ", ".join(f"`{c}`" for c in r["cases"]) or "-"
    bog = f"`{r['bog']}`" if r["bog"] else "unit tests"
    name = f"| `{_short(r['cls'])}` |"
    if r["alias"]:
        name += f" `{_short(r['v14'])}` |" if r["v14"] else " - |"
    return (
        f"{name} {_kind_label(r)} | {_types(r['emitted'])} | {bog} | "
        f"{cases} | {r['official']} | {note} |"
    )


def render(rows: list[dict]) -> str:
    v14 = [r for r in rows if not r["alias"]]
    mapped = [r for r in v14 if r["kind"] != MappingKind.UNSUPPORTED]
    unmapped = [r for r in v14 if r["kind"] == MappingKind.UNSUPPORTED]
    alias_rows = [r for r in rows if r["alias"]]
    counts = defaultdict(int)
    for r in mapped:
        counts[_kind_label(r)] += 1
    summary = coverage_summary()
    expected = {
        "exact": summary["exact"],
        "approximate": summary["approximate"],
        "offline only": summary["offline_only"],
    }
    if {k: counts[k] for k in expected} != expected or len(unmapped) != summary["unsupported"]:
        raise SystemExit(
            f"coverage_summary() {summary} disagrees with the lowerings found: {dict(counts)}"
        )
    by_component: dict[str, list[str]] = defaultdict(list)
    for r in rows:
        for t in r["emitted"]:
            if t.startswith("kitControl:"):
                by_component[t.split(":", 1)[1]].append(_short(r["cls"]))
    lines = [
        "# kitControl coverage",
        "",
        "Generated by `python tools/kitcontrol_coverage.py`; do not edit by hand.",
        "",
        "Which stock Niagara `kitControl` blocks the CDL importer emits for each CDL "
        "elementary block, how faithful the lowering is, and what proves it. The "
        f"classes are the {len(v14)} elementary block classes of the CDL package of the "
        "Modelica Buildings Library v14.0.0 (every class file outside its "
        "`Interfaces`, `Types`, `Constants`, `Validation` and `BaseClasses` packages).",
        "",
        "Human-oriented definitions: [cdl-kitcontrol-glossary.md](cdl-kitcontrol-glossary.md). "
        "Do not confuse table kind **offline only** with a Niagara station that is "
        "disconnected from live HVAC.",
        "",
        "- **Kind**: *exact* means the same output for the same inputs; *approximate* "
        "means a stock lowering with a documented difference (see the note, and "
        "[export-policy.md](export-policy.md) for which differences block a "
        "`commissioning` export); *offline only* (**simulation-only** in chat) means "
        "there is no stock `kitControl` block—the CDL runs only in Modelica/pybog "
        "simulation and the archive cannot be saved; *not mapped* means the importer "
        "stops with an error that names the class.",
        "- **kitControl blocks**: *no block* means nothing is written for the class: "
        "its connections are rewired, or (`Utilities.Assert`) dropped.",
        "- **Proving bog**: the elementary example under `examples/cdl_bogs/` that "
        "contains the block, or else the first official G36 sequence that uses it "
        "and saves with stock blocks (both built by `examples/cdl_bogs/build_cdl_bogs.py`). "
        "Every one of these is saved by the builder and decoded "
        "headlessly by BogCheck under a local Niagara 4.15 `nre` (archive decode "
        "only, not a station test). *unit tests* means no such archive has been decoded.",
        "- **LBNL cases**: `validation/cases.json` cases that replay the block "
        "against the LBNL reference trace (results in `validation/RESULTS.md`).",
        "- **G36**: how many official Guideline 36 sequences use the block.",
        "",
        "| Kind | CDL classes |",
        "| --- | ---: |",
    ]
    lines += [f"| {k} | {counts[k]} |" for k in ("exact", "approximate", "offline only") if counts[k]]
    lines += [
        f"| not mapped | {len(unmapped)} |",
        f"| total | {len(v14)} |",
        "",
        f"The importer also accepts {len(alias_rows)} names that are not classes of that "
        "package; they are listed under [Other accepted names](#other-accepted-names) "
        "and are not counted above.",
        "",
        "## By CDL class",
        "",
    ]
    lines += [
        "| CDL class | Kind | kitControl blocks | Proving bog | LBNL cases | G36 | Note |",
        "| --- | --- | --- | --- | --- | ---: | --- |",
    ]
    lines += [_class_row(r) for r in mapped]
    lines += [
        "",
        "## Not mapped",
        "",
        "CDL elementary block classes the importer does not lower. A document that "
        "uses one stops with `No mapping for CDL class ...` and this reason.",
        "",
        "| CDL class | G36 | Reason |",
        "| --- | ---: | --- |",
    ]
    lines += [
        f"| `{_short(r['cls'])}` | {r['official']} | {r['notes'].replace('|', '/')} |"
        for r in unmapped
    ]
    lines += [
        "",
        "## Other accepted names",
        "",
        "Class names the importer accepts that the CDL package of the library does "
        "not contain at v14.0.0. They are kept so documents that use them still "
        "import. **v14 class** is the class of the package with the same function; "
        "a dash means the package has none.",
        "",
        "| Name | v14 class | Kind | kitControl blocks | Proving bog | LBNL cases | G36 | Note |",
        "| --- | --- | --- | --- | --- | --- | ---: | --- |",
    ]
    lines += [_class_row(r) for r in alias_rows]
    lines += [
        "",
        "## By kitControl component",
        "",
        "Every component in the public kitControl guide, with the CDL classes and "
        "other accepted names whose lowering emits it. Components the importer "
        "never emits are listed with a dash.",
        "",
        "| kitControl component | Emitted for |",
        "| --- | --- |",
    ]
    for comp in sorted(set(GUIDE_COMPONENTS) | set(by_component)):
        used = ", ".join(f"`{c}`" for c in sorted(set(by_component.get(comp, [])))) or "-"
        lines.append(f"| `{comp}` | {used} |")
    return "\n".join(lines) + "\n"


def library_classes(buildings: Path) -> list[str]:
    """Elementary block class names in a Modelica Buildings Library checkout."""
    root = buildings / "Buildings" / "Controls" / "OBC" / "CDL"
    if not root.is_dir():
        raise SystemExit(f"{root} is not a directory; pass the root of a library checkout")
    names = []
    for path in root.rglob("*.mo"):
        parts = path.relative_to(root).with_suffix("").parts
        if path.name == "package.mo" or parts == ("Constants",):
            continue
        if any(part in NOT_BLOCKS for part in parts[:-1]):
            continue
        names.append(CDL + ".".join(parts))
    return sorted(names)


def check_library(buildings: Path) -> int:
    found = set(library_classes(buildings))
    listed = set(CDL_V14_ELEMENTARY_CLASSES)
    for name in sorted(found - listed):
        print(f"in the library, not in CDL_V14_ELEMENTARY_CLASSES: {name}")
    for name in sorted(listed - found):
        print(f"in CDL_V14_ELEMENTARY_CLASSES, not in the library: {name}")
    print(f"{len(found)} classes in the library, {len(listed)} in the registry")
    return 0 if found == listed else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="exit 1 if the doc is stale")
    ap.add_argument(
        "--buildings",
        type=Path,
        help="root of a Modelica Buildings Library checkout (tag v14.0.0): compare its "
        "CDL elementary block classes with the registry and exit",
    )
    args = ap.parse_args(argv)
    if args.buildings:
        return check_library(args.buildings)
    text = render(collect())
    if args.check:
        current = DOC.read_text(encoding="utf-8").replace("\r\n", "\n") if DOC.exists() else ""
        if current != text:
            print(f"{DOC.relative_to(REPO)} is stale; run python tools/kitcontrol_coverage.py")
            return 1
        return 0
    DOC.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {DOC.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
