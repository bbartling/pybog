"""CDL elementary block to Niagara kitControl mapping.

The registry has one row for every elementary block class of the CDL package
of the Modelica Buildings Library v14.0.0 (``CDL_V14_ELEMENTARY_CLASSES``):
``exact`` or ``approximate`` when the importer lowers the class, ``unsupported``
with the reason when it does not. Names the importer also accepts that are not
classes of that package are kept apart in ``CDL_ALIAS_MAPPINGS``.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

CDL_PACKAGE = "Buildings.Controls.OBC.CDL."

# Class files of Buildings/Controls/OBC/CDL at tag v14.0.0, without the
# Interfaces, Types, Constants, Validation and BaseClasses packages.
# ``python tools/kitcontrol_coverage.py --buildings PATH`` compares this list
# with a checkout of the library.
_V14_SHORT_NAMES = (
    "Conversions.BooleanToInteger Conversions.BooleanToReal Conversions.IntegerToReal "
    "Conversions.RealToInteger Discrete.FirstOrderHold Discrete.Sampler Discrete.TriggeredMax "
    "Discrete.TriggeredMovingMean Discrete.TriggeredSampler Discrete.UnitDelay "
    "Discrete.ZeroOrderHold Integers.Abs Integers.Add Integers.AddParameter Integers.Change "
    "Integers.Equal Integers.Greater Integers.GreaterEqual Integers.GreaterEqualThreshold "
    "Integers.GreaterThreshold Integers.Less Integers.LessEqual Integers.LessEqualThreshold "
    "Integers.LessThreshold Integers.Max Integers.Min Integers.Multiply Integers.MultiSum "
    "Integers.OnCounter Integers.Sources.Constant Integers.Sources.Pulse "
    "Integers.Sources.TimeTable Integers.Stage Integers.Subtract Integers.Switch Logical.And "
    "Logical.Change Logical.Edge Logical.FallingEdge Logical.Latch Logical.MultiAnd "
    "Logical.MultiOr Logical.Nand Logical.Nor Logical.Not Logical.Or Logical.Pre "
    "Logical.Proof Logical.Sources.Constant Logical.Sources.Pulse "
    "Logical.Sources.SampleTrigger Logical.Sources.TimeTable Logical.Switch Logical.Timer "
    "Logical.TimerAccumulating Logical.Toggle Logical.TrueDelay Logical.TrueFalseHold "
    "Logical.VariablePulse Logical.Xor Psychrometrics.DewPoint_TDryBulPhi "
    "Psychrometrics.SpecificEnthalpy_TDryBulPhi Psychrometrics.WetBulb_TDryBulPhi Reals.Abs "
    "Reals.Acos Reals.Add Reals.AddParameter Reals.Asin Reals.Atan Reals.Atan2 Reals.Average "
    "Reals.Cos Reals.Derivative Reals.Divide Reals.Exp Reals.Greater Reals.GreaterThreshold "
    "Reals.Hysteresis Reals.IntegratorWithReset Reals.Less Reals.LessThreshold Reals.Limiter "
    "Reals.LimitSlewRate Reals.Line Reals.Log Reals.Log10 Reals.MatrixGain Reals.MatrixMax "
    "Reals.MatrixMin Reals.Max Reals.Min Reals.Modulo Reals.MovingAverage Reals.MultiMax "
    "Reals.MultiMin Reals.Multiply Reals.MultiplyByParameter Reals.MultiSum Reals.PID "
    "Reals.PIDWithReset Reals.Ramp Reals.Round Reals.Sin Reals.Sort "
    "Reals.Sources.CalendarTime Reals.Sources.CivilTime Reals.Sources.Constant "
    "Reals.Sources.Pulse Reals.Sources.Ramp Reals.Sources.Sin Reals.Sources.TimeTable "
    "Reals.Sqrt Reals.Subtract Reals.Switch Reals.Tan Routing.BooleanExtractor "
    "Routing.BooleanExtractSignal Routing.BooleanScalarReplicator Routing.BooleanVectorFilter "
    "Routing.BooleanVectorReplicator Routing.IntegerExtractor Routing.IntegerExtractSignal "
    "Routing.IntegerScalarReplicator Routing.IntegerVectorFilter "
    "Routing.IntegerVectorReplicator Routing.RealExtractor Routing.RealExtractSignal "
    "Routing.RealScalarReplicator Routing.RealVectorFilter Routing.RealVectorReplicator "
    "Utilities.Assert Utilities.SunRiseSet "
).split()

#: Elementary block classes of the CDL package of the Modelica Buildings Library v14.0.0.
CDL_V14_ELEMENTARY_CLASSES: tuple[str, ...] = tuple(CDL_PACKAGE + n for n in _V14_SHORT_NAMES)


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
    #: Only for a name in ``CDL_ALIAS_MAPPINGS``: the v14 class it stands for.
    #: Empty when the v14 CDL package has no such block.
    v14_class: str = ""

    @property
    def supported(self) -> bool:
        return self.kind != MappingKind.UNSUPPORTED

    @property
    def offline_only(self) -> bool:
        """The lowering is a ``cdlSim`` block: it runs in the offline simulator
        and :meth:`BogFolderBuilder.save` refuses it."""
        return self.supported and (self.kitcontrol_type or "").startswith("cdlSim:")


_EXTRACT_SIGNAL_NOTE = (
    "Folded into links: every y[i] is wired from the block that drives u[extract[i]]."
)
_VECTOR_FILTER_NOTE = (
    "Folded into links: y[i] is wired from the block that drives the i-th u whose "
    "msk element is true."
)

_MAPPED: tuple[CdlKitMapping, ...] = (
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
        "Buildings.Controls.OBC.CDL.Reals.Less",
        "kitControl:LessThan",
        MappingKind.EXACT,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Greater",
        "kitControl:GreaterThan",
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
        "k/r, 60/Ti, reverseActing and yMin/yMax written; Td is not. Station-checked "
        "2026-12-12 (Direct track, Reverse floor, limits). PI may commission; Td/PD/PID block.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.PIDWithReset",
        "kitControl:LoopPoint",
        MappingKind.APPROXIMATE,
        "ResetIntegral link station-checked; CDL trigger→y_reset is not the same, so "
        "commissioning still refuses PIDWithReset.",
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
        "NumericDelay (Update Time 1 s, Max Step Size raisingSlewRate) behind a "
        "NumericSwitch on active. The delay keeps ramping while active is false; CDL "
        "restarts from u when active rises. fallingSlewRate and Td are not exported.",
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
        "kitControl:NumericLatch",
        MappingKind.APPROXIMATE,
        "Same SampleTrigger + NumericLatch composition as Discrete.Sampler (#88).",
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
        "NumericSwitch with integerTrue/integerFalse constants. "
        "65-class: qualified (commissioning STOCK, LBNL boolean_to_integer).",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Conversions.RealToInteger",
        "kitControl:Modulus",
        MappingKind.APPROXIMATE,
        "Round half away from zero composed from stock math (same as Reals.Round with n=0). "
        "65-class: qualified (commissioning STOCK, LBNL real_to_integer).",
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
        "Buildings.Controls.OBC.CDL.Integers.Change",
        "cdlSim:IntegerChange",
        MappingKind.EXACT,
        "Offline IntegerChange (y/up/down vs pre_u_start). No stock block holds the "
        "previous integer, so the archive cannot be saved.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.MovingAverage",
        "cdlSim:MovingAverage",
        MappingKind.EXACT,
        "Offline moving average over delta (integral window). kitControl has no signal "
        "history block, so the archive cannot be saved.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Logical.TimerAccumulating",
        "cdlSim:TimerAccumulating",
        MappingKind.EXACT,
        "Offline accumulated on-time with reset (y / passed). kitControl has no elapsed-"
        "time output block, so the archive cannot be saved.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Integers.OnCounter",
        "cdlSim:OnCounter",
        MappingKind.EXACT,
        "Offline rising-edge counter with y_start reset. kitControl Counter Clear "
        "always sets 0 (not y_start), so the archive cannot be saved.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Logical.Toggle",
        "cdlSim:Toggle",
        MappingKind.EXACT,
        "Offline toggle on rising u with level clear. kitControl has no toggle block, "
        "so the archive cannot be saved.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Sources.Pulse",
        "cdlSim:NumericPulseSource",
        MappingKind.EXACT,
        "Offline real pulse source (amplitude/width/period/shift/offset). No stock "
        "table/pulse source, so the archive cannot be saved.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Integers.Sources.Pulse",
        "cdlSim:NumericPulseSource",
        MappingKind.EXACT,
        "Offline integer pulse source (same phase as Reals.Sources.Pulse). No stock "
        "source, so the archive cannot be saved.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Discrete.TriggeredMax",
        "cdlSim:TriggeredMax",
        MappingKind.EXACT,
        "Offline max |u| sampled on rising trigger. No stock hold-max block, so the "
        "archive cannot be saved.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Discrete.TriggeredMovingMean",
        "cdlSim:TriggeredMovingMean",
        MappingKind.EXACT,
        "Offline mean of last n trigger samples. No stock sample-history block, so "
        "the archive cannot be saved.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Integers.Sources.TimeTable",
        "cdlSim:PeriodicTimeTable",
        MappingKind.EXACT,
        "Offline periodic integer timetable (constant segments). No stock source, so "
        "the archive cannot be saved.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Logical.Sources.TimeTable",
        "cdlSim:PeriodicBooleanTimeTable",
        MappingKind.EXACT,
        "Offline periodic boolean timetable (constant segments). No stock source, so "
        "the archive cannot be saved.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Sources.CalendarTime",
        "cdlSim:CalendarTime",
        MappingKind.EXACT,
        "Offline calendar fields (year/month/day/hour/minute/weekDay) from simulation "
        "time. kitControl CurrentTime outputs AbsTime instead, so the archive cannot "
        "be saved.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Integers.Stage",
        "cdlSim:Stage",
        MappingKind.EXACT,
        "Offline staged enable count with hysteresis and holdDuration. kitControl has "
        "no stage block, so the archive cannot be saved.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Utilities.SunRiseSet",
        "cdlSim:SunRiseSet",
        MappingKind.EXACT,
        "Offline next sunrise/sunset and sunUp from lat/lon/timZon. kitControl has no "
        "solar block, so the archive cannot be saved.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Sort",
        "cdlSim:Sort",
        MappingKind.EXACT,
        "Offline sorted vector y and 1-based indices yIdx (nin ≤ 10). kitControl has no "
        "sort block, so the archive cannot be saved.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Logical.VariablePulse",
        "cdlSim:VariablePulse",
        MappingKind.EXACT,
        "Offline boolean pulse whose width follows u (period / deltaU / minTruFalHol). "
        "kitControl has no equivalent, so the archive cannot be saved.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Logical.Proof",
        "cdlSim:Proof",
        MappingKind.EXACT,
        "Offline command/feedback proof (yLocFal / yLocTru) with debounce and "
        "feedbackDelay. kitControl has no equivalent, so the archive cannot be saved.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.MatrixGain",
        "kitControl:Multiply",
        MappingKind.EXACT,
        "One weighted multiply-add chain per output row (cdl.compose.install_matrix_gain).",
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
        "NumericSwitch with 0/1 (or parameter) constants. "
        "65-class: qualified (commissioning STOCK, default and nondefault parameters).",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Conversions.IntegerToReal",
        "kitControl:Multiply",
        MappingKind.APPROXIMATE,
        "Pass-through multiply by 1. "
        "65-class: qualified (commissioning STOCK, identity on signed values).",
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
        "kitControl:NumericLatch",
        MappingKind.APPROXIMATE,
        "SampleTrigger (MultiVibrator+OneShot) clocks NumericLatch; samplePeriod "
        "drives the vibrator. Station AD-quiet and latch hold verified 2026-12-12; "
        "commissioning still blocked (SampleTrigger offline_substitute: shift/pulse).",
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
        "passed = BooleanDelay(On Delay t, Off Delay 0) when only passed is used; "
        "sequences that wire y use offline cdlSim:Timer (archive not stock-saveable).",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Logical.TrueDelay",
        "kitControl:BooleanDelay",
        MappingKind.APPROXIMATE,
        "delayOnInit=true is BooleanDelay(On Delay delayTime, Off Delay 0). "
        "delayOnInit=false (default, delayTime>0) ORs that delay with a hold armed "
        "by a 1 ms start-up OneShot so a true input at enable passes immediately; "
        "a rise after that window still waits. Cold-start station-checked 2026-12-13; "
        "OneShot arm window narrowed after Codex overlap review.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Logical.TrueFalseHold",
        "kitControl:Or",
        MappingKind.APPROXIMATE,
        "OneShot true/false hold windows on y with And/Or/Not; station AD-quiet "
        "2026-12-12 on startup_oneshot_delay.bog; start-up hold (pre(y) = u) still "
        "blocks commissioning until cold-start edge is recorded explicitly.",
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
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Routing.BooleanExtractor",
        "kitControl:BooleanSelect",
        MappingKind.APPROXIMATE,
        "index clamped to 1..nin with Maximum/Minimum, then BooleanSelect select; at "
        "most 10 inputs. Select numbering (1 = inA) station-checked 2026-12-12 "
        "(wb-punchlist-w-booleanselect).",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Routing.BooleanExtractSignal",
        None,
        MappingKind.EXACT,
        _EXTRACT_SIGNAL_NOTE,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Routing.IntegerExtractSignal",
        None,
        MappingKind.EXACT,
        _EXTRACT_SIGNAL_NOTE,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Routing.RealExtractSignal",
        None,
        MappingKind.EXACT,
        _EXTRACT_SIGNAL_NOTE,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Routing.BooleanVectorFilter",
        None,
        MappingKind.EXACT,
        _VECTOR_FILTER_NOTE,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Routing.IntegerVectorFilter",
        None,
        MappingKind.EXACT,
        _VECTOR_FILTER_NOTE,
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Routing.RealVectorFilter",
        None,
        MappingKind.EXACT,
        _VECTOR_FILTER_NOTE,
    ),
    # Utilities
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Utilities.Assert",
        None,
        MappingKind.APPROXIMATE,
        "Not exported. The block has no outputs; the archive carries no check and "
        "raises no warning when u is false. Commissioning refuses sequences that "
        "still contain Assert (including flatten provenance dropped_asserts).",
    ),
)

_MATRIX_PORTS = "the importer has no two-dimensional ports."
_NO_SOURCE = "Source block. Neither a stock lowering nor an offline model has been written."

# v14 classes the importer does not lower, with what is missing. Every v14
# class must be either in ``_MAPPED`` or here (tests/cdl/test_mapping_registry.py).
_NOT_MAPPED: dict[str, str] = {
    "Reals.MatrixMax": "Matrix input u[nRow, nCol]; " + _MATRIX_PORTS,
    "Reals.MatrixMin": "Matrix input u[nRow, nCol]; " + _MATRIX_PORTS,
    "Routing.BooleanVectorReplicator": "Matrix output y[nout, nin]; " + _MATRIX_PORTS,
    "Routing.IntegerVectorReplicator": "Matrix output y[nout, nin]; " + _MATRIX_PORTS,
    "Routing.RealVectorReplicator": "Matrix output y[nout, nin]; " + _MATRIX_PORTS,
}

#: One row per v14 CDL elementary block class: lowered (``exact`` or
#: ``approximate``) or ``unsupported`` with the reason in ``notes``.
CDL_KITCONTROL_MAPPINGS: tuple[CdlKitMapping, ...] = _MAPPED + tuple(
    CdlKitMapping(CDL_PACKAGE + name, None, MappingKind.UNSUPPORTED, why)
    for name, why in _NOT_MAPPED.items()
)

#: Names the importer accepts that are not classes of the v14 CDL package.
#: ``v14_class`` names the v14 class with the same function, when there is one.
#: They are not counted in :func:`coverage_summary`.
CDL_ALIAS_MAPPINGS: tuple[CdlKitMapping, ...] = (
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Product",
        "kitControl:Multiply",
        MappingKind.EXACT,
        v14_class="Buildings.Controls.OBC.CDL.Reals.Multiply",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Division",
        "kitControl:Divide",
        MappingKind.EXACT,
        v14_class="Buildings.Controls.OBC.CDL.Reals.Divide",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.Gain",
        "kitControl:Multiply",
        MappingKind.APPROXIMATE,
        "CDL Gain is single input × parameter; mapped to Multiply with a NumericConst.",
        v14_class="Buildings.Controls.OBC.CDL.Reals.MultiplyByParameter",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.LessEqual",
        "kitControl:LessThanEqual",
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
        "Buildings.Controls.OBC.CDL.Reals.G36.TrimAndRespond",
        "kitControl:NumericLatch",
        MappingKind.APPROXIMATE,
        "Composed trim/respond stack (see cdl.compose.install_trim_and_respond). Not "
        "the Guideline 36 TrimAndRespond sequence of the library.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Reals.LimPID",
        "kitControl:LoopPoint",
        MappingKind.APPROXIMATE,
        "PID + limiter chain (install_lim_pid).",
        v14_class="Buildings.Controls.OBC.CDL.Reals.PID",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.ASHRAE.G36.Generic.TimeSuppression",
        "kitControl:GreaterThan",
        MappingKind.APPROXIMATE,
        "A Guideline 36 sequence, not an elementary block, imported as one block. "
        "Stock stand-in is GreaterThan (TSet vs TZon); official TimeSuppression "
        "algorithm is used offline.",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Integers.Product",
        "kitControl:Multiply",
        MappingKind.APPROXIMATE,
        v14_class="Buildings.Controls.OBC.CDL.Integers.Multiply",
    ),
    CdlKitMapping(
        "Buildings.Controls.OBC.CDL.Conversions.RealToBoolean",
        "kitControl:GreaterThan",
        MappingKind.APPROXIMATE,
        "Compare to threshold constant.",
    ),
)


_MAPPING_BY_CDL = {m.cdl_class: m for m in CDL_KITCONTROL_MAPPINGS + CDL_ALIAS_MAPPINGS}


def lookup_cdl_mapping(cdl_class: str) -> CdlKitMapping | None:
    """The registry row for a v14 class or an accepted alias, else ``None``."""
    return _MAPPING_BY_CDL.get(cdl_class)


def unmapped_cdl_classes() -> tuple[str, ...]:
    """v14 CDL elementary block classes the importer does not lower, sorted."""
    return tuple(
        sorted(
            name
            for name in CDL_V14_ELEMENTARY_CLASSES
            if (m := _MAPPING_BY_CDL.get(name)) is None or not m.supported
        )
    )


def coverage_summary() -> dict[str, int]:
    """Counts over the v14 CDL elementary block classes.

    ``exact`` and ``approximate`` count classes that lower to stock blocks;
    ``offline_only`` counts classes that lower to a ``cdlSim`` block whatever
    their declared kind, because the archive cannot be saved. ``mapped`` is the
    sum of the three, ``unsupported`` the classes with no lowering, and
    ``total = mapped + unsupported``. ``aliases`` counts ``CDL_ALIAS_MAPPINGS``,
    which are not part of ``total``.
    """
    rows = [m for m in CDL_KITCONTROL_MAPPINGS if m.supported]
    offline = sum(1 for m in rows if m.offline_only)
    exact = sum(1 for m in rows if m.kind == MappingKind.EXACT and not m.offline_only)
    approximate = sum(
        1 for m in rows if m.kind == MappingKind.APPROXIMATE and not m.offline_only
    )
    unsupported = len(unmapped_cdl_classes())
    return {
        "exact": exact,
        "approximate": approximate,
        "offline_only": offline,
        "mapped": len(rows),
        "unsupported": unsupported,
        "total": len(rows) + unsupported,
        "aliases": len(CDL_ALIAS_MAPPINGS),
    }
