#!/usr/bin/env python3
"""Write docs/kitcontrol-coverage.md: which kitControl blocks the CDL importer emits.

For every CDL class in the mapping registry the table lists the mapping kind,
the kitControl blocks its lowering actually emits (found by importing the
elementary example that uses it), the example .bog that proves it saves, and
the LBNL validation cases that replay it. A second table lists every component
in the public kitControl guide with the CDL classes that use it.

    python tools/kitcontrol_coverage.py          # rewrite the doc
    python tools/kitcontrol_coverage.py --check  # exit 1 if the doc is stale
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
from bog_builder.cdl.mapping import CDL_KITCONTROL_MAPPINGS, MappingKind  # noqa: E402

ELEMENTARY = REPO / "examples" / "cdl_bogs" / "sources" / "elementary"
OFFICIAL = REPO / "examples" / "cdl_bogs" / "sources" / "official"
CASES = REPO / "validation" / "cases.json"
DOC = REPO / "docs" / "kitcontrol-coverage.md"
CDL = "Buildings.Controls.OBC.CDL."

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
        for m in CDL_KITCONTROL_MAPPINGS:
            short = _short(m.cdl_class)
            if name == short or (short.startswith("ASHRAE.") and name.startswith(short)):
                case_ids[m.cdl_class].append(case["id"])
    rows = []
    for m in sorted(CDL_KITCONTROL_MAPPINGS, key=lambda m: m.cdl_class):
        used_in = [stem for stem, d in elementary if any(b["class"] == m.cdl_class for b in d["blocks"])]
        in_official = sum(1 for _, d in official if any(b["class"] == m.cdl_class for b in d["blocks"]))
        emitted: set[str] = set()
        bog = ""
        if used_in:
            emitted = _emitted(dict(elementary)[used_in[0]], m.cdl_class)
            bog = f"elementary/{used_in[0]}.bog"
        else:
            for stem, d in official:
                if any(b["class"] == m.cdl_class for b in d["blocks"]) and _saveable(d):
                    emitted = _emitted(d, m.cdl_class)
                    bog = f"official/{stem}.bog"
                    break
        if not bog and m.kitcontrol_type:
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
    return ", ".join(parts) if parts else "links only (no block)"


def render(rows: list[dict]) -> str:
    counts = defaultdict(int)
    for r in rows:
        counts[_kind_label(r)] += 1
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
        "elementary block, how faithful the lowering is, and what proves it:",
        "",
        "- **Kind**: *exact* means the same output for the same inputs; *approximate* "
        "means a stock lowering with a documented difference (see the note, and "
        "[export-policy.md](export-policy.md) for which differences block a "
        "`commissioning` export); *offline only* means there is no stock block and "
        "the archive cannot be saved.",
        "- **Proving bog**: the elementary example under `examples/cdl_bogs/` that "
        "contains the block, or else the first official G36 sequence that uses it "
        "and saves with stock blocks (both built by `examples/cdl_bogs/build_cdl_bogs.py`). "
        "Every one of these is saved by the builder and decoded "
        "headlessly by BogCheck under a local Niagara 4.15 `nre` (archive decode "
        "only, not a station test).",
        "- **LBNL cases**: `validation/cases.json` cases that replay the block "
        "against the LBNL reference trace (results in `validation/RESULTS.md`).",
        "- **G36**: how many official Guideline 36 sequences use the block.",
        "",
        "| Kind | CDL classes |",
        "| --- | ---: |",
    ]
    lines += [f"| {k} | {counts[k]} |" for k in ("exact", "approximate", "offline only") if counts[k]]
    lines += [f"| total | {len(rows)} |", "", "## By CDL class", ""]
    lines += [
        "| CDL class | Kind | kitControl blocks | Proving bog | LBNL cases | G36 | Note |",
        "| --- | --- | --- | --- | --- | ---: | --- |",
    ]
    for r in rows:
        note = r["notes"].replace("|", "/").replace("\n", " ")
        cases = ", ".join(f"`{c}`" for c in r["cases"]) or "-"
        bog = f"`{r['bog']}`" if r["bog"] else "unit tests"
        lines.append(
            f"| `{_short(r['cls'])}` | {_kind_label(r)} | {_types(r['emitted'])} | {bog} | "
            f"{cases} | {r['official']} | {note} |"
        )
    lines += [
        "",
        "## By kitControl component",
        "",
        "Every component in the public kitControl guide, with the CDL classes whose "
        "lowering emits it. Components the importer never emits are listed with a dash.",
        "",
        "| kitControl component | Emitted for |",
        "| --- | --- |",
    ]
    for comp in sorted(set(GUIDE_COMPONENTS) | set(by_component)):
        used = ", ".join(f"`{c}`" for c in sorted(set(by_component.get(comp, [])))) or "-"
        lines.append(f"| `{comp}` | {used} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="exit 1 if the doc is stale")
    args = ap.parse_args(argv)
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
