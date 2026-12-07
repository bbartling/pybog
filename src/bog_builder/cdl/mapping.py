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
        return self.kind != MappingKind.UNSUPPORTED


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
        "Buildings.Controls.OBC.CDL.Reals.Sources.Ramp",
        "cdlSim:RampSource",
        MappingKind.EXACT,
        "Time-based ramp source for offline replay (cdl.compose.install_ramp_source).",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Sources.Sin",
        "cdlSim:SinSource",
        MappingKind.EXACT,
        "Sine wave source for offline replay (cdl.compose.install_sin_source).",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.MultiSum",
        "kitControl:Add",
        MappingKind.EXACT,
        "Weighted sum via multiply-add chain (cdl.compose.install_multisum).",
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
        "kitControl:NumericLatch",
        MappingKind.APPROXIMATE,
        "Composed trim/respond stack (see cdl.compose.install_trim_and_respond).",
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
        MappingKind.APPROXIMATE,
        "Equal for positive operands; the sign of the stock result for a negative "
        "operand is not documented.",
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
        "CDL Line inputs x1/f1/x2/f2 map to Reset inputLowLimit/outputLowLimit/"
        "inputHighLimit/outputHighLimit; Reset needs x1 < x2 and always clamps "
        "(limitBelow/limitAbove=true).",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Limiter",
        "kitControl:Minimum",
        MappingKind.APPROXIMATE,
        "Composed from Maximum + Minimum with parameter constants (see cdl.compose).",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Hysteresis",
        "kitControl:Or",
        MappingKind.APPROXIMATE,
        "Composed set/hold loop: Or(u > uHigh, And(y, not u < uLow)); "
        "pre_y_start=true is not carried by the archive.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Average",
        "kitControl:Average",
        MappingKind.EXACT,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.LimitSlewRate",
        "kitControl:NumericDelay",
        MappingKind.APPROXIMATE,
        "Rate limit via NumericDelay maxStepSize (sample period required).",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Ramp",
        "kitControl:NumericDelay",
        MappingKind.APPROXIMATE,
        "Ramp via delay-limited integration (cdl.compose.install_ramp).",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.LimPID",
        "kitControl:LoopPoint",
        MappingKind.APPROXIMATE,
        "PID + limiter chain (install_lim_pid).",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.IntegratorWithReset",
        "cdlSim:IntegratorWithReset",
        MappingKind.APPROXIMATE,
        "No stock integrator block; offline replay only "
        "(cdl.compose.install_integrator_with_reset).",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Sin",
        "kitControl:Sine",
        MappingKind.EXACT,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Cos",
        "kitControl:Cosine",
        MappingKind.EXACT,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Tan",
        "kitControl:Tangent",
        MappingKind.EXACT,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Asin",
        "kitControl:ArcSine",
        MappingKind.EXACT,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Acos",
        "kitControl:ArcCosine",
        MappingKind.EXACT,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Atan",
        "kitControl:ArcTangent",
        MappingKind.EXACT,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Atan2",
        "kitControl:ArcTangent2",
        MappingKind.EXACT,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Exp",
        "kitControl:Exponential",
        MappingKind.EXACT,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Log",
        "kitControl:LogNatural",
        MappingKind.EXACT,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Log10",
        "kitControl:LogBase10",
        MappingKind.EXACT,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Sqrt",
        "kitControl:SquareRoot",
        MappingKind.EXACT,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.MultiplyByParameter",
        "kitControl:Multiply",
        MappingKind.APPROXIMATE,
        "CDL MultiplyByParameter is single input x parameter; mapped to Multiply with a NumericConst.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Sources.CivilTime",
        "cdlSim:CivilTime",
        MappingKind.EXACT,
        "Civil time equals simulation time for offline replay (cdl.compose.install_civil_time).",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Derivative",
        "kitControl:Derivative",
        MappingKind.APPROXIMATE,
        "Stock Derivative is the wire-sheet stand-in; official filtered CDL algorithm is used offline.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Logical.MultiOr",
        "kitControl:Or",
        MappingKind.APPROXIMATE,
        "Chained OR for vector inputs u1..uN (cdl.compose.install_multi_or).",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Psychrometrics.WetBulb_TDryBulPhi",
        "kitControl:Psychrometric",
        MappingKind.APPROXIMATE,
        "Stock Psychrometric is the wire-sheet stand-in; CDL Kelvin / fraction-RH algorithm is used offline.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Psychrometrics.DewPoint_TDryBulPhi",
        "kitControl:Psychrometric",
        MappingKind.APPROXIMATE,
        "Stock Psychrometric is the wire-sheet stand-in; CDL dew-point algorithm is used offline.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Psychrometrics.SpecificEnthalpy_TDryBulPhi",
        "kitControl:Psychrometric",
        MappingKind.APPROXIMATE,
        "Stock Psychrometric is the wire-sheet stand-in; CDL enthalpy algorithm is used offline.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.ASHRAE.G36.Generic.TimeSuppression",
        "kitControl:GreaterThan",
        MappingKind.APPROXIMATE,
        "Stock stand-in is GreaterThan (TSet vs TZon); official TimeSuppression algorithm is used offline.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Logical.Switch",
        "kitControl:BooleanSwitch",
        MappingKind.EXACT,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Logical.Latch",
        "kitControl:And",
        MappingKind.APPROXIMATE,
        "Set/clear loop: And(Not(clr), Or(OneShot(u), y)). Offline the OneShot is "
        "a one-step pulse (CDL edge); on a station it lasts its time slot.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Discrete.UnitDelay",
        "kitControl:NumericDelay",
        MappingKind.APPROXIMATE,
        "Placeholder only: samplePeriod and y_start are not exported.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Discrete.ZeroOrderHold",
        "kitControl:NumericDelay",
        MappingKind.APPROXIMATE,
        "Placeholder only: samplePeriod is not exported.",
    ),
    # Added: current CDL names, thresholds, rounding, integer math
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Multiply",
        "kitControl:Multiply",
        MappingKind.EXACT,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Divide",
        "kitControl:Divide",
        MappingKind.EXACT,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.AddParameter",
        "kitControl:Add",
        MappingKind.APPROXIMATE,
        "Add with a NumericConst parameter (cdl.compose.install_add_parameter).",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.GreaterThreshold",
        "kitControl:GreaterThan",
        MappingKind.APPROXIMATE,
        "GreaterThan vs NumericConst t; hysteresis h simulated offline.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.LessThreshold",
        "kitControl:LessThan",
        MappingKind.APPROXIMATE,
        "LessThan vs NumericConst t; hysteresis h simulated offline.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.MultiMax",
        "kitControl:Maximum",
        MappingKind.APPROXIMATE,
        "Chained Maximum for u1..uN (cdl.compose.install_multi_max).",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.MultiMin",
        "kitControl:Minimum",
        MappingKind.APPROXIMATE,
        "Chained Minimum for u1..uN (cdl.compose.install_multi_min).",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Round",
        "kitControl:Modulus",
        MappingKind.APPROXIMATE,
        "Round half away from zero from stock Multiply/AbsValue/Add/Modulus/Subtract/GreaterThan/NumericSwitch/Divide.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Sources.TimeTable",
        "cdlSim:TimeTable",
        MappingKind.APPROXIMATE,
        "Offline replay source only (single output); no stock table source, so it cannot be saved to a .bog.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Conversions.BooleanToInteger",
        "kitControl:NumericSwitch",
        MappingKind.APPROXIMATE,
        "NumericSwitch with integerTrue/integerFalse constants.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Conversions.RealToInteger",
        "kitControl:Modulus",
        MappingKind.APPROXIMATE,
        "Round half away from zero composed from stock math (same as Reals.Round with n=0).",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Integers.Abs",
        "kitControl:AbsValue",
        MappingKind.APPROXIMATE,
        "Numeric wire-sheet block; integer overflow rules differ.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Integers.AddParameter",
        "kitControl:Add",
        MappingKind.APPROXIMATE,
        "Add with a NumericConst parameter.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Integers.Multiply",
        "kitControl:Multiply",
        MappingKind.APPROXIMATE,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Integers.MultiSum",
        "kitControl:Add",
        MappingKind.APPROXIMATE,
        "Weighted multiply-add chain (cdl.compose.install_multisum).",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Integers.Max",
        "kitControl:Maximum",
        MappingKind.APPROXIMATE,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Integers.Min",
        "kitControl:Minimum",
        MappingKind.APPROXIMATE,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Integers.Equal",
        "kitControl:Equal",
        MappingKind.APPROXIMATE,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Integers.GreaterEqual",
        "kitControl:GreaterThanEqual",
        MappingKind.APPROXIMATE,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Integers.Less",
        "kitControl:LessThan",
        MappingKind.APPROXIMATE,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Integers.LessEqual",
        "kitControl:LessThanEqual",
        MappingKind.APPROXIMATE,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Integers.GreaterThreshold",
        "kitControl:GreaterThan",
        MappingKind.APPROXIMATE,
        "GreaterThan vs NumericConst t.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Integers.GreaterEqualThreshold",
        "kitControl:GreaterThanEqual",
        MappingKind.APPROXIMATE,
        "GreaterThanEqual vs NumericConst t.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Integers.LessThreshold",
        "kitControl:LessThan",
        MappingKind.APPROXIMATE,
        "LessThan vs NumericConst t.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Integers.LessEqualThreshold",
        "kitControl:LessThanEqual",
        MappingKind.APPROXIMATE,
        "LessThanEqual vs NumericConst t.",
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
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Integers.Subtract",
        "kitControl:Subtract",
        MappingKind.APPROXIMATE,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Integers.Product",
        "kitControl:Multiply",
        MappingKind.APPROXIMATE,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Integers.Greater",
        "kitControl:GreaterThan",
        MappingKind.APPROXIMATE,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Integers.Switch",
        "kitControl:NumericSwitch",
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
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Logical.Sources.Pulse",
        "cdlSim:PulseSource",
        MappingKind.EXACT,
        "Boolean pulse source for offline replay (cdl.compose.install_pulse_source).",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Logical.Sources.SampleTrigger",
        "kitControl:MultiVibrator",
        MappingKind.APPROXIMATE,
        "MultiVibrator(period) clocks a OneShot: one pulse per period. The pulse lasts "
        "the OneShot time and ignores shift; offline replay keeps the CDL sample event.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Logical.MultiAnd",
        "kitControl:And",
        MappingKind.APPROXIMATE,
        "Chained AND for vector inputs u1..uN (cdl.compose.install_multi_and).",
    ),
    # Conversions
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Conversions.BooleanToReal",
        "kitControl:NumericSwitch",
        MappingKind.APPROXIMATE,
        "NumericSwitch with 0/1 (or parameter) constants.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Conversions.RealToBoolean",
        "kitControl:GreaterThan",
        MappingKind.APPROXIMATE,
        "Compare to threshold constant.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Conversions.IntegerToReal",
        "kitControl:Multiply",
        MappingKind.APPROXIMATE,
        "Pass-through multiply by 1.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Logical.Edge",
        "kitControl:OneShot",
        MappingKind.APPROXIMATE,
        "Rising edge on stock OneShot; offline it is a one-step pulse (CDL edge()).",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Logical.Change",
        "kitControl:OneShot",
        MappingKind.APPROXIMATE,
        "OneShot(u) OR OneShot(not u); offline each OneShot is a one-step pulse.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Logical.FallingEdge",
        "kitControl:OneShot",
        MappingKind.APPROXIMATE,
        "Falling edge via Not + OneShot (approximate).",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Logical.Nand",
        "kitControl:Not",
        MappingKind.APPROXIMATE,
        "And + Not composition.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Logical.Nor",
        "kitControl:Not",
        MappingKind.APPROXIMATE,
        "Or + Not composition.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Discrete.Sampler",
        "kitControl:NumericDelay",
        MappingKind.APPROXIMATE,
        "Placeholder only: samplePeriod is not exported.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Discrete.TriggeredSampler",
        "kitControl:NumericLatch",
        MappingKind.APPROXIMATE,
        "Stock latch samples u on the trigger rising edge; y_start and the "
        "no-sample-at-initialization rule are offline only.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Discrete.FirstOrderHold",
        "kitControl:NumericDelay",
        MappingKind.APPROXIMATE,
        "Placeholder only: samplePeriod is not exported.",
    ),
    # Timers (common in sequences)
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Logical.Pre",
        "kitControl:BooleanDelay",
        MappingKind.APPROXIMATE,
        "BooleanDelay with no On or Off Delay; pre_u_start is not exported.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Logical.Timer",
        "kitControl:BooleanDelay",
        MappingKind.APPROXIMATE,
        "passed = BooleanDelay(On Delay t, Off Delay 0); the elapsed-time output y "
        "has no stock block and links from it are refused.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Logical.TrueDelay",
        "kitControl:BooleanDelay",
        MappingKind.APPROXIMATE,
        "BooleanDelay(On Delay delayTime, Off Delay 0); delayOnInit=false start-up "
        "pass-through is not carried by the archive.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Logical.TrueFalseHold",
        "kitControl:Or",
        MappingKind.APPROXIMATE,
        "OneShot true/false hold windows on y with And/Or/Not; the start-up hold "
        "window (pre(y) = u) has not been demonstrated on a station.",
    ),
    # Routing
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Routing.BooleanScalarReplicator",
        None,
        MappingKind.EXACT,
        "Folded into links: every y[i] is wired from the block that drives u.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Routing.IntegerScalarReplicator",
        None,
        MappingKind.EXACT,
        "Folded into links: every y[i] is wired from the block that drives u.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Routing.RealScalarReplicator",
        None,
        MappingKind.EXACT,
        "Folded into links: every y[i] is wired from the block that drives u.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Routing.RealExtractor",
        "kitControl:NumericSelect",
        MappingKind.APPROXIMATE,
        "index clamped to 1..nin with Maximum/Minimum (CDL takes the nearest valid "
        "element), then NumericSelect select (1 = inA); at most 10 inputs. Select "
        "numbering follows playgrounds/numeric_select.py.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Routing.IntegerExtractor",
        "kitControl:NumericSelect",
        MappingKind.APPROXIMATE,
        "index clamped to 1..nin with Maximum/Minimum (CDL takes the nearest valid "
        "element), then NumericSelect select (1 = inA); at most 10 inputs. Select "
        "numbering follows playgrounds/numeric_select.py.",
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