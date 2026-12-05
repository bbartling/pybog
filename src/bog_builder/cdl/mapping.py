"""CDL elementary block to Niagara kitControl mapping."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from enum import Enum


class MappingKind(str, Enum):
    EXACT = "exact"
    APPROXIMATE = "approximate"
    UNSUPPORTED = "unsupported"


@dataclass(frozen=True)
class CdlKitMapping:
    cdl_class: str
    kitcontrol_type: str | None
    kind: MappingKind
    notes: str = ""

    @property
    def supported(self) -> bool:
        return self.kind != MappingKind.UNSUPPORTED and self.kitcontrol_type is not None


CDL_KITCONTROL_MAPPINGS: tuple[CdlKitMapping, ...] = (
    # Reals
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Add",
        "kitControl:Add",
        MappingKind.EXACT,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Subtract",
        "kitControl:Subtract",
        MappingKind.EXACT,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Product",
        "kitControl:Multiply",
        MappingKind.EXACT,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Division",
        "kitControl:Divide",
        MappingKind.EXACT,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Gain",
        "kitControl:Multiply",
        MappingKind.APPROXIMATE,
        "CDL Gain is single input × parameter; mapped to Multiply with a NumericConst.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Less",
        "kitControl:LessThan",
        MappingKind.EXACT,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.LessEqual",
        "kitControl:LessThanEqual",
        MappingKind.EXACT,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Greater",
        "kitControl:GreaterThan",
        MappingKind.EXACT,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.GreaterEqual",
        "kitControl:GreaterThanEqual",
        MappingKind.EXACT,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Equal",
        "kitControl:Equal",
        MappingKind.EXACT,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.NotEqual",
        "kitControl:NotEqual",
        MappingKind.EXACT,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Sources.Constant",
        "kitControl:NumericConst",
        MappingKind.EXACT,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.PID",
        "kitControl:LoopPoint",
        MappingKind.APPROXIMATE,
        "Anti-windup, sampling interval, and reverse/direct action semantics differ.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.PIDWithReset",
        "kitControl:LoopPoint",
        MappingKind.APPROXIMATE,
        "External reset and tracking behavior is not modeled identically in LoopPoint.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.G36.TrimAndRespond",
        None,
        MappingKind.UNSUPPORTED,
        "ASHRAE Guideline 36 trim/respond logic has no kitControl equivalent; "
        "compose manually with Counter and BooleanDelay (see examples/hvac_g36_*).",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Abs",
        "kitControl:AbsValue",
        MappingKind.EXACT,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Max",
        "kitControl:Maximum",
        MappingKind.EXACT,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Min",
        "kitControl:Minimum",
        MappingKind.EXACT,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Modulo",
        "kitControl:Modulus",
        MappingKind.EXACT,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Switch",
        "kitControl:NumericSwitch",
        MappingKind.APPROXIMATE,
        "CDL real switch maps to NumericSwitch (u2 → inSwitch, u1/u3 → inTrue/inFalse).",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Line",
        "kitControl:Reset",
        MappingKind.APPROXIMATE,
        "CDL Line parameters x1/f1/x2/f2 map to Reset limit slots.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Limiter",
        "kitControl:Minimum",
        MappingKind.APPROXIMATE,
        "Composed from Maximum + Minimum with parameter constants (see cdl.compose).",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Hysteresis",
        None,
        MappingKind.UNSUPPORTED,
        "No kitControl hysteresis block; compose with comparisons and latches.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Logical.Switch",
        "kitControl:BooleanSwitch",
        MappingKind.EXACT,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Logical.Latch",
        "kitControl:BooleanLatch",
        MappingKind.APPROXIMATE,
        "CDL Latch semantics differ slightly from BooleanLatch clock handling.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Discrete.UnitDelay",
        "kitControl:NumericDelay",
        MappingKind.APPROXIMATE,
        "Sample interval must be wired to updateTime separately.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Discrete.ZeroOrderHold",
        "kitControl:NumericDelay",
        MappingKind.APPROXIMATE,
    ),
    # Integers
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Integers.Add",
        "kitControl:Add",
        MappingKind.APPROXIMATE,
        "Uses numeric wiresheet blocks; integer overflow rules differ.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Integers.Sources.Constant",
        "kitControl:NumericConst",
        MappingKind.APPROXIMATE,
    ),
    # Logical
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Logical.And",
        "kitControl:And",
        MappingKind.EXACT,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Logical.Or",
        "kitControl:Or",
        MappingKind.EXACT,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Logical.Xor",
        "kitControl:Xor",
        MappingKind.EXACT,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Logical.Not",
        "kitControl:Not",
        MappingKind.EXACT,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Logical.Sources.Constant",
        "kitControl:BooleanConst",
        MappingKind.EXACT,
    ),
    # Conversions
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Conversions.BooleanToReal",
        None,
        MappingKind.APPROXIMATE,
        "Requires explicit converter blocks on the wiresheet.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Conversions.RealToBoolean",
        None,
        MappingKind.APPROXIMATE,
        "Typically composed from comparison blocks in Niagara.",
    ),
    # Timers (common in sequences)
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Logical.Pre",
        "kitControl:BooleanDelay",
        MappingKind.APPROXIMATE,
        "Rise delay only; fall timing differs from CDL Pre.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Logical.Timer",
        "kitControl:BooleanDelay",
        MappingKind.APPROXIMATE,
        "Sampling and hold semantics differ from CDL timer blocks.",
    ),
)


_MAPPING_BY_CDL = {m.cdl_class: m for m in CDL_KITCONTROL_MAPPINGS}


def lookup_cdl_mapping(cdl_class: str) -> CdlKitMapping | None:
    return _MAPPING_BY_CDL.get(cdl_class)


def iter_exact_mappings() -> Iterable[CdlKitMapping]:
    return (m for m in CDL_KITCONTROL_MAPPINGS if m.kind == MappingKind.EXACT)


def coverage_summary() -> dict[str, int]:
    return {
        "exact": sum(1 for m in CDL_KITCONTROL_MAPPINGS if m.kind == MappingKind.EXACT),
        "approximate": sum(
            1 for m in CDL_KITCONTROL_MAPPINGS if m.kind == MappingKind.APPROXIMATE
        ),
        "unsupported": sum(
            1 for m in CDL_KITCONTROL_MAPPINGS if m.kind == MappingKind.UNSUPPORTED
        ),
        "total": len(CDL_KITCONTROL_MAPPINGS),
    }