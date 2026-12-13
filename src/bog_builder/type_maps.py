"""Niagara kitControl type and slot ontology used by :class:`BogFolderBuilder`.

Centralises COMPONENT_OUTPUT_TYPE, SLOT_TYPE_MAPPING, CONVERSION_MAP, and
COMPONENT_SLOT_MAP so validation logic stays separate from Pydantic models.
"""

from __future__ import annotations

COMPONENT_OUTPUT_TYPE = {
    "control:NumericWritable": "StatusNumeric",
    "control:BooleanWritable": "StatusBoolean",
    "control:EnumWritable": "StatusEnum",
    "control:StringWritable": "StatusString",
    "kitControl:NumericConst": "StatusNumeric",
    "kitControl:BooleanConst": "StatusBoolean",
    "kitControl:EnumConst": "StatusEnum",
    "kitControl:Add": "StatusNumeric",
    "kitControl:AbsValue": "StatusNumeric",
    "kitControl:Modulus": "StatusNumeric",
    "kitControl:Power": "StatusNumeric",
    "kitControl:Subtract": "StatusNumeric",
    "kitControl:Multiply": "StatusNumeric",
    "kitControl:Divide": "StatusNumeric",
    "kitControl:Average": "StatusNumeric",
    "kitControl:Minimum": "StatusNumeric",
    "kitControl:Maximum": "StatusNumeric",
    "kitControl:SineWave": "StatusNumeric",
    "kitControl:Counter": "StatusNumeric",
    "kitControl:NumericLatch": "StatusNumeric",
    "kitControl:BooleanLatch": "StatusBoolean",
    "kitControl:NumericSwitch": "StatusNumeric",
    "kitControl:BooleanSwitch": "StatusBoolean",
    "kitControl:NumericSelect": "StatusNumeric",
    "kitControl:Reset": "StatusNumeric",
    "kitControl:LoopPoint": "StatusNumeric",
    "kitControl:BooleanSelect": "StatusBoolean",
    "kitControl:LeadLagRuntime": "StatusBoolean",
    "kitControl:LeadLagCycles": "StatusBoolean",
    "kitControl:GreaterThan": "StatusBoolean",
    "kitControl:LessThan": "StatusBoolean",
    "kitControl:Equal": "StatusBoolean",
    "kitControl:NotEqual": "StatusBoolean",
    "kitControl:GreaterThanEqual": "StatusBoolean",
    "kitControl:LessThanEqual": "StatusBoolean",
    "kitControl:And": "StatusBoolean",
    "kitControl:Or": "StatusBoolean",
    "kitControl:Xor": "StatusBoolean",
    "kitControl:Not": "StatusBoolean",
    "kitControl:Tstat": "StatusBoolean",
    "kitControl:OneShot": "StatusBoolean",
    "kitControl:MultiVibrator": "StatusBoolean",
    "kitControl:BooleanDelay": "StatusBoolean",
    "kitControl:NumericDelay": "StatusNumeric",
    "sch:BooleanSchedule": "StatusBoolean",
    "sch:NumericSchedule": "StatusNumeric",
    "sch:EnumSchedule": "StatusEnum",
    "cdlSim:RampSource": "StatusNumeric",
    "cdlSim:SinSource": "StatusNumeric",
    "cdlSim:PulseSource": "StatusBoolean",
    "cdlSim:NumericPulseSource": "StatusNumeric",
    "cdlSim:TriggeredMax": "StatusNumeric",
    "cdlSim:TriggeredMovingMean": "StatusNumeric",
    "cdlSim:PeriodicTimeTable": "StatusNumeric",
    "cdlSim:PeriodicBooleanTimeTable": "StatusBoolean",
    "cdlSim:CalendarTime": "StatusNumeric",
    "cdlSim:Stage": "StatusNumeric",
    "cdlSim:SunRiseSet": "StatusNumeric",
    "cdlSim:Sort": "StatusNumeric",
    "cdlSim:VariablePulse": "StatusBoolean",
    "cdlSim:Proof": "StatusBoolean",
    "cdlSim:IntegerChange": "StatusBoolean",
    "cdlSim:MovingAverage": "StatusNumeric",
    "cdlSim:TimerAccumulating": "StatusNumeric",
    "cdlSim:OnCounter": "StatusNumeric",
    "cdlSim:Timer": "StatusNumeric",
    "cdlSim:Toggle": "StatusBoolean",
    "cdlSim:SampleTrigger": "StatusBoolean",
    "cdlSim:IntegratorWithReset": "StatusNumeric",
    "cdlSim:LimitSlewRate": "StatusNumeric",
    "kitControl:Sine": "StatusNumeric",
    "kitControl:Cosine": "StatusNumeric",
    "kitControl:Tangent": "StatusNumeric",
    "kitControl:ArcSine": "StatusNumeric",
    "kitControl:ArcCosine": "StatusNumeric",
    "kitControl:ArcTangent": "StatusNumeric",
    "kitControl:ArcTangent2": "StatusNumeric",
    "kitControl:Exponential": "StatusNumeric",
    "kitControl:LogNatural": "StatusNumeric",
    "kitControl:LogBase10": "StatusNumeric",
    "kitControl:SquareRoot": "StatusNumeric",
    "kitControl:Derivative": "StatusNumeric",
    "cdlSim:Derivative": "StatusNumeric",
    "cdlSim:CivilTime": "StatusNumeric",
    "cdlSim:TimeTable": "StatusNumeric",
}

# Maps a (component_type, slot_name) tuple to the data type that slot EXPECTS.
# This is the "knowledge base" of special slot requirements.
SLOT_TYPE_MAPPING = {
    ("kitControl:MultiVibrator", "period"): "RelTime",
    ("kitControl:MultiVibrator", "enabled"): "Boolean",
    ("kitControl:BooleanDelay", "onDelay"): "RelTime",
    ("kitControl:BooleanDelay", "offDelay"): "RelTime",
    ("kitControl:NumericDelay", "updateTime"): "RelTime",
    ("kitControl:NumericDelay", "maxStepSize"): "Number",
    ("kitControl:LoopPoint", "loopEnable"): "StatusBoolean",
    ("kitControl:LoopPoint", "controlledVariable"): "StatusNumeric",
    ("kitControl:LoopPoint", "setpoint"): "StatusNumeric",
    ("kitControl:LoopPoint", "proportionalConstant"): "Number",
    ("kitControl:LoopPoint", "integralConstant"): "Number",
    ("kitControl:LoopPoint", "derivativeConstant"): "Number",
    ("kitControl:LoopPoint", "loopAction"): "FrozenEnum",
    ("kitControl:Counter", "countIncrement"): "Number",
    # presetValue is a StatusNumeric property (the builder writes b:StatusNumeric);
    # only the preset/clear actions are boolean triggers.
    ("kitControl:Counter", "presetValue"): "StatusNumeric",
    ("kitControl:LeadLagCycles", "cycleCountA"): "Number",
    ("kitControl:LeadLagCycles", "cycleCountB"): "Number",
    ("kitControl:LeadLagCycles", "cycleCountC"): "Number",
    ("kitControl:LeadLagCycles", "cycleCountD"): "Number",
    ("kitControl:LeadLagRuntime", "runtimeA"): "RelTime",
    ("kitControl:LeadLagRuntime", "runtimeB"): "RelTime",
    ("kitControl:LeadLagRuntime", "runtimeC"): "RelTime",
    ("kitControl:LeadLagRuntime", "runtimeD"): "RelTime",
    ("kitControl:LeadLagRuntime", "maxRuntime"): "RelTime",
    ("kitControl:NumericSelect", "select"): "StatusEnum",
    ("kitControl:BooleanSelect", "select"): "StatusEnum",
    ("kitControl:Tstat", "action"): "FrozenEnum",
    ("kitControl:Tstat", "cv"): "StatusNumeric",
    ("kitControl:Tstat", "sp"): "StatusNumeric",
    ("kitControl:Tstat", "diff"): "StatusNumeric",
    ("kitControl:Counter", "countUp"): "StatusBoolean",
    ("kitControl:Counter", "countDown"): "StatusBoolean",
    ("kitControl:Counter", "clear"): "StatusBoolean",
    ("kitControl:Counter", "preset"): "StatusBoolean",
    ("kitControl:LeadLagCycles", "in"): "StatusBoolean",
    ("kitControl:LeadLagCycles", "feedback"): "StatusBoolean",
    ("control:BooleanWritable", "in10"): "StatusBoolean",
    ("control:BooleanWritable", "in16"): "StatusBoolean",
    ("kitControl:And", "inA"): "StatusBoolean",
    ("kitControl:And", "inB"): "StatusBoolean",
    ("kitControl:And", "inC"): "StatusBoolean",
    ("kitControl:And", "inD"): "StatusBoolean",
    ("kitControl:Or", "inA"): "StatusBoolean",
    ("kitControl:Or", "inB"): "StatusBoolean",
    ("kitControl:Or", "inC"): "StatusBoolean",
    ("kitControl:Or", "inD"): "StatusBoolean",
    ("kitControl:Xor", "inA"): "StatusBoolean",
    ("kitControl:Xor", "inB"): "StatusBoolean",
    ("kitControl:Xor", "inC"): "StatusBoolean",
    ("kitControl:Xor", "inD"): "StatusBoolean",
    ("kitControl:Not", "in"): "StatusBoolean",
    ("kitControl:LeadLagRuntime", "in"): "StatusBoolean",
    ("kitControl:LeadLagRuntime", "feedback"): "StatusBoolean",
    **{
        ("kitControl:BooleanSelect", f"in{chr(65 + i)}"): "StatusBoolean"
        for i in range(10)
    },
    ("kitControl:OneShot", "in"): "StatusBoolean",
    ("kitControl:NumericLatch", "clock"): "StatusBoolean",
    ("kitControl:NumericSwitch", "inSwitch"): "StatusBoolean",
    ("kitControl:BooleanDelay", "in"): "StatusBoolean",
    ("kitControl:BooleanLatch", "in"): "StatusBoolean",
    ("kitControl:BooleanLatch", "clock"): "StatusBoolean",
    ("kitControl:BooleanSwitch", "inSwitch"): "StatusBoolean",
    # Tstat null-on settings are plain Boolean properties.
    ("kitControl:Tstat", "nullOnInControl"): "Boolean",
    ("kitControl:Tstat", "nullOnInactive"): "Boolean",
    # Multi-output blocks: data type of each published output slot.
    ("kitControl:LeadLagCycles", "outA"): "StatusBoolean",
    ("kitControl:LeadLagCycles", "outB"): "StatusBoolean",
    ("kitControl:LeadLagCycles", "outC"): "StatusBoolean",
    ("kitControl:LeadLagCycles", "outD"): "StatusBoolean",
    ("kitControl:LeadLagCycles", "outE"): "StatusBoolean",
    ("kitControl:LeadLagCycles", "outF"): "StatusBoolean",
    ("kitControl:LeadLagCycles", "outG"): "StatusBoolean",
    ("kitControl:LeadLagCycles", "outH"): "StatusBoolean",
    ("kitControl:LeadLagCycles", "outI"): "StatusBoolean",
    ("kitControl:LeadLagCycles", "outJ"): "StatusBoolean",
    ("kitControl:LeadLagRuntime", "outA"): "StatusBoolean",
    ("kitControl:LeadLagRuntime", "outB"): "StatusBoolean",
    ("kitControl:LeadLagRuntime", "outC"): "StatusBoolean",
    ("kitControl:LeadLagRuntime", "outD"): "StatusBoolean",
    ("kitControl:LeadLagRuntime", "outE"): "StatusBoolean",
    ("kitControl:LeadLagRuntime", "outF"): "StatusBoolean",
    ("kitControl:LeadLagRuntime", "outG"): "StatusBoolean",
    ("kitControl:LeadLagRuntime", "outH"): "StatusBoolean",
    ("kitControl:LeadLagRuntime", "outI"): "StatusBoolean",
    ("kitControl:LeadLagRuntime", "outJ"): "StatusBoolean",
    ("kitControl:Psychrometric", "outDewPoint"): "StatusNumeric",
    ("kitControl:Psychrometric", "outEnthalpy"): "StatusNumeric",
    ("kitControl:Psychrometric", "outSatPress"): "StatusNumeric",
    ("kitControl:Psychrometric", "outVaporPress"): "StatusNumeric",
    ("kitControl:Psychrometric", "outWetBulbTemp"): "StatusNumeric",
    ("cdlSim:TimerAccumulating", "passed"): "StatusBoolean",
    ("cdlSim:Timer", "passed"): "StatusBoolean",
    ("cdlSim:SunRiseSet", "sunUp"): "StatusBoolean",
    ("cdlSim:VariablePulse", "in"): "StatusNumeric",
}

# Maps a (source_type, target_type) tuple to the required converter.
# This is the "how-to" guide for fixing type mismatches.
CONVERSION_MAP = {
    ("StatusNumeric", "RelTime"): "conv:StatusNumericToRelTime",
    ("StatusNumeric", "Number"): "conv:StatusNumericToNumber",
    ("StatusNumeric", "StatusEnum"): "conv:StatusNumericToStatusEnum",
    ("StatusBoolean", "Boolean"): "conv:StatusBooleanToBoolean",
    ("StatusBoolean", "FrozenEnum"): "conv:StatusBooleanToFrozenEnum",
    ("StatusBoolean", "StatusNumeric"): "conv:StatusBooleanToStatusNumeric",
    ("StatusEnum", "StatusNumeric"): "conv:StatusEnumToStatusNumeric",
}


# Niagara control:*Writable priority array inputs in1 (highest) .. in16 (lowest).
_PRIORITY_SLOTS: tuple[str, ...] = tuple(f"in{i}" for i in range(1, 17))

COMPONENT_SLOT_MAP: dict[str, dict[str, list[str]]] = {
    "kitControl:Add": {"inputs": ["inA", "inB", "inC", "inD"], "outputs": ["out"]},
    "kitControl:AbsValue": {"inputs": ["inA"], "outputs": ["out"]},
    "kitControl:Modulus": {"inputs": ["inA", "inB"], "outputs": ["out"]},
    "kitControl:Power": {"inputs": ["inA", "inB"], "outputs": ["out"]},
    "kitControl:Subtract": {"inputs": ["inA", "inB", "inC", "inD"], "outputs": ["out"]},
    "kitControl:Average": {"inputs": ["inA", "inB", "inC", "inD"], "outputs": ["out"]},
    "kitControl:Minimum": {"inputs": ["inA", "inB", "inC", "inD"], "outputs": ["out"]},
    "kitControl:Maximum": {"inputs": ["inA", "inB", "inC", "inD"], "outputs": ["out"]},
    "kitControl:Divide": {"inputs": ["inA", "inB", "inC", "inD"], "outputs": ["out"]},
    "kitControl:Subract": {"inputs": ["inA", "inB", "inC", "inD"], "outputs": ["out"]},
    "kitControl:Multiply": {"inputs": ["inA", "inB", "inC", "inD"], "outputs": ["out"]},
    "kitControl:GreaterThan": {"inputs": ["inA", "inB"], "outputs": ["out"]},
    "kitControl:GreaterThanEqual": {"inputs": ["inA", "inB"], "outputs": ["out"]},
    "kitControl:LessThan": {"inputs": ["inA", "inB"], "outputs": ["out"]},
    "kitControl:LessThanEqual": {"inputs": ["inA", "inB"], "outputs": ["out"]},
    "kitControl:Or": {"inputs": ["inA", "inB", "inC", "inD"], "outputs": ["out"]},
    "kitControl:And": {"inputs": ["inA", "inB", "inC", "inD"], "outputs": ["out"]},
    "kitControl:Xor": {"inputs": ["inA", "inB", "inC", "inD"], "outputs": ["out"]},
    "kitControl:Not": {"inputs": ["in"], "outputs": ["out"]},
    "kitControl:Equal": {"inputs": ["inA", "inB"], "outputs": ["out"]},
    "kitControl:NotEqual": {"inputs": ["inA", "inB"], "outputs": ["out"]},
    "kitControl:NumericSwitch": {
        "inputs": ["inSwitch", "inTrue", "inFalse"],
        "outputs": ["out"],
    },
    "kitControl:NumericSelect": {
        "inputs": ["select"] + [f"in{chr(65 + i)}" for i in range(10)],
        "outputs": ["out"],
    },
    # BooleanSelect slot letter order (inA..inJ) is UNVERIFIED on station; mirrors NumericSelect layout in PyBog.
    "kitControl:BooleanSelect": {
        "inputs": ["select"] + [f"in{chr(65 + i)}" for i in range(10)],
        "outputs": ["out"],
    },
    "kitControl:BooleanLatch": {
        "inputs": ["in", "clock"],
        "outputs": ["out"],
    },
    "kitControl:NumericLatch": {
        "inputs": ["in", "clock"],
        "outputs": ["out"],
    },
    "kitControl:OneShot": {"inputs": ["in"], "outputs": ["out"]},
    "kitControl:BooleanDelay": {
        "inputs": ["in", "onDelay", "offDelay"],
        "outputs": ["out"],
    },
    "kitControl:NumericDelay": {
        "inputs": ["in", "updateTime", "maxStepSize"],
        "outputs": ["out"],
    },
    "kitControl:Counter": {
        "inputs": [
            "countUp",
            "countDown",
            "countIncrement",
            "presetValue",
        ],
        "actions": ["clear", "preset"],
        "outputs": ["out"],
    },
    "kitControl:MultiVibrator": {"inputs": ["period", "enabled"], "outputs": ["out"]},
    "kitControl:SineWave": {"inputs": [], "outputs": ["out"]},
    "cdlSim:RampSource": {"inputs": [], "outputs": ["out"]},
    "cdlSim:SinSource": {"inputs": [], "outputs": ["out"]},
    "cdlSim:PulseSource": {"inputs": [], "outputs": ["out"]},
    "cdlSim:NumericPulseSource": {"inputs": [], "outputs": ["out"]},
    # Outputs are instance-shaped (out + y1..ynout). link_source_slots reads nout
    # from the component properties; the static list here is only a fallback.
    "cdlSim:PeriodicTimeTable": {
        "inputs": [],
        "outputs": ["out", "y1"],
    },
    "cdlSim:PeriodicBooleanTimeTable": {
        "inputs": [],
        "outputs": ["out", "y1"],
    },
    "cdlSim:CalendarTime": {
        "inputs": [],
        "outputs": ["out", "year", "month", "day", "hour", "minute", "weekDay"],
    },
    "cdlSim:Stage": {"inputs": ["in"], "outputs": ["out"]},
    "cdlSim:SunRiseSet": {
        "inputs": [],
        "outputs": ["out", "nextSunRise", "nextSunSet", "sunUp"],
    },
    "cdlSim:Sort": {
        "inputs": [f"in{i}" for i in range(1, 11)],
        "outputs": (
            ["out"]
            + [f"y{i}" for i in range(1, 11)]
            + [f"yIdx{i}" for i in range(1, 11)]
        ),
    },
    "cdlSim:VariablePulse": {"inputs": ["in"], "outputs": ["out"]},
    "cdlSim:Proof": {
        "inputs": ["u_s", "u_m"],
        "outputs": ["out", "yLocFal", "yLocTru"],
    },
    "cdlSim:TriggeredMax": {
        "inputs": ["in", "trigger"],
        "outputs": ["out"],
    },
    "cdlSim:TriggeredMovingMean": {
        "inputs": ["in", "trigger"],
        "outputs": ["out"],
    },
    "cdlSim:IntegerChange": {
        "inputs": ["in"],
        "outputs": ["out", "y", "up", "down"],
    },
    "cdlSim:MovingAverage": {"inputs": ["in"], "outputs": ["out"]},
    "cdlSim:TimerAccumulating": {
        "inputs": ["in", "reset"],
        "outputs": ["out", "y", "passed"],
    },
    "cdlSim:OnCounter": {
        "inputs": ["in", "reset"],
        "outputs": ["out"],
    },
    "cdlSim:Timer": {
        "inputs": ["in"],
        "outputs": ["out", "y", "passed"],
    },
    "cdlSim:Toggle": {
        "inputs": ["in", "clr"],
        "outputs": ["out"],
    },
    "cdlSim:SampleTrigger": {"inputs": [], "outputs": ["out"]},
    "cdlSim:IntegratorWithReset": {
        "inputs": ["inA", "inB", "inC"],
        "outputs": ["out"],
    },
    "cdlSim:LimitSlewRate": {"inputs": ["inA"], "outputs": ["out"]},
    "cdlSim:CivilTime": {"inputs": [], "outputs": ["out"]},
    "cdlSim:TimeTable": {"inputs": [], "outputs": ["out"]},
    "cdlSim:Derivative": {"inputs": ["inA", "inB", "inC"], "outputs": ["out"]},
    "kitControl:Sine": {"inputs": ["inA"], "outputs": ["out"]},
    "kitControl:Cosine": {"inputs": ["inA"], "outputs": ["out"]},
    "kitControl:Tangent": {"inputs": ["inA"], "outputs": ["out"]},
    "kitControl:ArcSine": {"inputs": ["inA"], "outputs": ["out"]},
    "kitControl:ArcCosine": {"inputs": ["inA"], "outputs": ["out"]},
    "kitControl:ArcTangent": {"inputs": ["inA"], "outputs": ["out"]},
    "kitControl:ArcTangent2": {"inputs": ["inA", "inB"], "outputs": ["out"]},
    "kitControl:Exponential": {"inputs": ["inA"], "outputs": ["out"]},
    "kitControl:LogNatural": {"inputs": ["inA"], "outputs": ["out"]},
    "kitControl:LogBase10": {"inputs": ["inA"], "outputs": ["out"]},
    "kitControl:SquareRoot": {"inputs": ["inA"], "outputs": ["out"]},
    "kitControl:Derivative": {"inputs": ["inA", "inB", "inC"], "outputs": ["out"]},
    "control:NumericWritable": {
        "inputs": list(_PRIORITY_SLOTS),
        "outputs": ["out"],
    },
    "control:BooleanWritable": {
        "inputs": list(_PRIORITY_SLOTS),
        "outputs": ["out"],
    },
    "control:EnumWritable": {
        "inputs": list(_PRIORITY_SLOTS),
        "outputs": ["out"],
    },
    "control:StringWritable": {
        "inputs": list(_PRIORITY_SLOTS),
        "outputs": ["out"],
    },
    "kitControl:NumericConst": {"inputs": [], "outputs": ["out"]},
    "kitControl:BooleanConst": {"inputs": [], "outputs": ["out"]},
    "kitControl:EnumConst": {"inputs": [], "outputs": ["out"]},
    "kitControl:BooleanSwitch": {
        "inputs": ["inSwitch", "inTrue", "inFalse"],
        "outputs": ["out"],
    },
    "kitControl:Reset": {
        "inputs": [
            "inA",
            "inputLowLimit",
            "inputHighLimit",
            "outputLowLimit",
            "outputHighLimit",
        ],
        "outputs": ["out"],
    },
    "kitControl:LeadLagCycles": {
        "inputs": [
            "in",
            "feedback",
            "cycleCountA",
            "cycleCountB",
            "cycleCountC",
            "cycleCountD",
            "cycleCountE",
            "cycleCountF",
            "cycleCountG",
            "cycleCountH",
            "cycleCountI",
            "cycleCountJ",
        ],
        "outputs": [
            "outA",
            "outB",
            "outC",
            "outD",
            "outE",
            "outF",
            "outG",
            "outH",
            "outI",
            "outJ",
        ],
    },
    "kitControl:LeadLagRuntime": {
        "inputs": [
            "in",
            "maxRuntime",
            "feedback",
            "runtimeA",
            "runtimeB",
            "runtimeC",
            "runtimeD",
            "runtimeE",
            "runtimeF",
            "runtimeG",
            "runtimeH",
            "runtimeI",
            "runtimeJ",
        ],
        "outputs": [
            "outA",
            "outB",
            "outC",
            "outD",
            "outE",
            "outF",
            "outG",
            "outH",
            "outI",
            "outJ",
        ],
    },
    "kitControl:LoopPoint": {
        "inputs": [
            "loopEnable",
            "controlledVariable",
            "setpoint",
            "loopAction",
            "proportionalConstant",
            "integralConstant",
        ],
        "actions": ["resetIntegral"],
        "outputs": ["out"],
    },
    "kitControl:Tstat": {
        "inputs": [
            "cv",
            "diff",
            "sp",
            "action",
            "nullOnInControl",
            "nullOnInactive",
        ],
        "outputs": ["out"],
    },
    "sch:BooleanSchedule": {"outputs": ["out"]},
    "sch:NumericSchedule": {"outputs": ["out"]},
    "sch:EnumSchedule": {"outputs": ["out"]},
    "kitControl:Psychrometric": {
        "inputs": ["inTemp", "inHumidity"],
        "outputs": [
            "outDewPoint",
            "outEnthalpy",
            "outSatPress",
            "outVaporPress",
            "outWetBulbTemp",
        ],
    },
}



# Blocks whose *data* inputs are booleans (comparisons use numeric/enum operands).
_BOOLEAN_INPUT_COMPONENTS = frozenset({
    "kitControl:And",
    "kitControl:Or",
    "kitControl:Xor",
    "kitControl:Not",
    "kitControl:BooleanLatch",
    "kitControl:BooleanSwitch",
    "kitControl:OneShot",
    "kitControl:BooleanDelay",
})

_BOOLEAN_COUNTER_TRIGGER_SLOTS = frozenset({
    "countUp",
    "countDown",
    "clear",
    "preset",
    "presetValue",
})

_BOOLEAN_ACTION_SLOTS = frozenset({
    "resetIntegral",
})

_WRITABLE_INPUT_SLOTS = frozenset(_PRIORITY_SLOTS)

_WRITABLE_VALUE_TYPES = {
    "control:NumericWritable": "StatusNumeric",
    "control:BooleanWritable": "StatusBoolean",
    "control:EnumWritable": "StatusEnum",
    "control:StringWritable": "StatusString",
}

_WRITABLE_INPUT_SLOT_TYPES = {
    (comp, slot): value_type
    for comp, value_type in _WRITABLE_VALUE_TYPES.items()
    for slot in _PRIORITY_SLOTS
}


_PERIODIC_TIME_TABLES = frozenset(
    {"cdlSim:PeriodicTimeTable", "cdlSim:PeriodicBooleanTimeTable"}
)


def _periodic_table_outputs(properties: dict | None) -> list[str]:
    """``out`` plus ``y1..ynout`` for an Integers/Logical TimeTable instance."""
    nout = max(1, int((properties or {}).get("nout", 1)))
    return ["out"] + [f"y{i}" for i in range(1, nout + 1)]


def link_source_data_type(
    component_type: str, slot_name: str, properties: dict | None = None
) -> str | None:
    """Return the data type produced on *slot_name* when used as a link source."""
    if slot_name == "out":
        return COMPONENT_OUTPUT_TYPE.get(component_type)
    if component_type in _PERIODIC_TIME_TABLES and slot_name in _periodic_table_outputs(
        properties
    ):
        return COMPONENT_OUTPUT_TYPE.get(component_type)
    slot_info = COMPONENT_SLOT_MAP.get(component_type)
    if slot_info and slot_name in slot_info.get("outputs", []):
        per_output = SLOT_TYPE_MAPPING.get((component_type, slot_name))
        if per_output is not None:
            return per_output
        return COMPONENT_OUTPUT_TYPE.get(component_type)
    return SLOT_TYPE_MAPPING.get((component_type, slot_name))


def link_target_slots(component_type: str) -> frozenset[str]:
    """Slot names that may be the target of a data link for *component_type*."""
    info = COMPONENT_SLOT_MAP.get(component_type)
    if info is None:
        return frozenset()
    allowed: set[str] = set(info.get("inputs", []))
    allowed.update(info.get("actions", []))
    return frozenset(allowed)


def link_source_slots(
    component_type: str, properties: dict | None = None
) -> frozenset[str]:
    """Slot names that may be the source of a data link for *component_type*."""
    if component_type in _PERIODIC_TIME_TABLES:
        return frozenset(_periodic_table_outputs(properties))
    info = COMPONENT_SLOT_MAP.get(component_type)
    if info is None:
        return frozenset({"out"}) if component_type in COMPONENT_OUTPUT_TYPE else frozenset()
    outputs = info.get("outputs", [])
    return frozenset(outputs) if outputs else frozenset()


def validate_link_slot(
    component_type: str,
    slot_name: str,
    *,
    as_source: bool,
    component_name: str = "",
    properties: dict | None = None,
) -> None:
    """Raise :class:`ValueError` when *slot_name* is not valid for *component_type*."""
    label = f"{component_name}." if component_name else ""
    if component_type not in COMPONENT_SLOT_MAP:
        return

    allowed = (
        link_source_slots(component_type, properties)
        if as_source
        else link_target_slots(component_type)
    )
    if slot_name in allowed:
        return

    role = "source" if as_source else "target"
    hint = _slot_name_hint(component_type, slot_name, allowed)
    raise ValueError(
        f"Invalid link {role} slot {label}{slot_name!r} on {component_type}. "
        f"Known slots: {', '.join(sorted(allowed))}.{hint}"
    )


def _slot_name_hint(component_type: str, slot_name: str, allowed: frozenset[str]) -> str:
    """Suggest case-correct slot names when the name differs only by case."""
    lower_map = {s.lower(): s for s in allowed}
    canonical = lower_map.get(slot_name.lower())
    if canonical is not None and canonical != slot_name:
        return f" Did you mean {canonical!r}?"
    wrong: list[str] = []
    if component_type == "kitControl:Counter" and slot_name == "reset":
        wrong.append("use action slot 'clear' (Niagara 4.15 Counter has clear and preset, not reset)")
    if component_type == "kitControl:LoopPoint" and slot_name == "reset":
        wrong.append("use action slot 'resetIntegral' (not a data input)")
    if component_type == "kitControl:MultiVibrator" and slot_name == "Period":
        wrong.append("use property slot 'period' (slot names are case-sensitive)")
    if wrong:
        return " " + "; ".join(wrong) + "."
    return ""


def expected_slot_type(component_type: str, slot_name: str) -> str | None:
    """Return the Niagara data type expected on *slot_name*, or None if unknown."""
    explicit = SLOT_TYPE_MAPPING.get((component_type, slot_name))
    if explicit is not None:
        return explicit

    writable = _WRITABLE_INPUT_SLOT_TYPES.get((component_type, slot_name))
    if writable is not None:
        return writable

    if slot_name in _BOOLEAN_COUNTER_TRIGGER_SLOTS or slot_name in _BOOLEAN_ACTION_SLOTS:
        return "StatusBoolean"

    slot_info = COMPONENT_SLOT_MAP.get(component_type)
    if not slot_info:
        return None

    if slot_name in slot_info.get("outputs", []):
        return COMPONENT_OUTPUT_TYPE.get(component_type)

    if slot_name in slot_info.get("actions", []):
        if slot_name in _BOOLEAN_COUNTER_TRIGGER_SLOTS:
            return "StatusBoolean"
        return None

    if slot_name not in slot_info.get("inputs", []):
        return None

    if component_type in _BOOLEAN_INPUT_COMPONENTS:
        return "StatusBoolean"

    # Numeric math / HVAC blocks default to status numeric on data inputs.
    if component_type.startswith("kitControl:") or component_type.startswith("sch:"):
        return "StatusNumeric"

    if component_type.startswith("cdlSim:"):
        if slot_name == "inB" and component_type == "cdlSim:IntegratorWithReset":
            return "StatusBoolean"
        if component_type in ("cdlSim:PulseSource", "cdlSim:SampleTrigger"):
            return "StatusNumeric" if slot_name in ("inA", "inB", "inC") else "StatusBoolean"
        if component_type == "cdlSim:IntegerChange":
            return "StatusNumeric" if slot_name == "in" else "StatusBoolean"
        if component_type == "cdlSim:TimerAccumulating":
            return "StatusBoolean"
        if component_type == "cdlSim:OnCounter":
            return "StatusBoolean"
        if component_type == "cdlSim:Timer":
            return "StatusBoolean"
        if component_type == "cdlSim:Toggle":
            return "StatusBoolean"
        if component_type == "cdlSim:VariablePulse":
            return "StatusNumeric" if slot_name == "in" else "StatusBoolean"
        if component_type == "cdlSim:SunRiseSet":
            return "StatusBoolean" if slot_name == "sunUp" else "StatusNumeric"
        if component_type in ("cdlSim:TriggeredMax", "cdlSim:TriggeredMovingMean"):
            return "StatusBoolean" if slot_name == "trigger" else "StatusNumeric"
        return "StatusNumeric"

    return None


# Status boolean/numeric must not be silently bridged; pass converter_type explicitly.
IMPLICIT_CONVERSION_FORBIDDEN = frozenset({
    ("StatusBoolean", "StatusNumeric"),
    ("StatusNumeric", "StatusBoolean"),
})


def resolve_link_conversion(
    source_data_type: str | None,
    target_data_type: str | None,
    *,
    manual_converter: str | None = None,
    manual_link_type: str | None = None,
) -> tuple[str, str | None]:
    """Pick link and converter types for a source→target connection."""
    if manual_converter:
        return "b:ConversionLink", manual_converter

    link_type = manual_link_type if manual_link_type is not None else "b:Link"
    if (
        source_data_type
        and target_data_type
        and source_data_type != target_data_type
    ):
        converter = CONVERSION_MAP.get((source_data_type, target_data_type))
        if converter:
            return "b:ConversionLink", converter
        raise TypeError(
            f"Type mismatch: source output type '{source_data_type}' cannot connect to "
            f"slot expecting '{target_data_type}'. No automatic converter is defined in "
            "CONVERSION_MAP (see bog_builder.type_maps)."
        )
    return link_type, None
