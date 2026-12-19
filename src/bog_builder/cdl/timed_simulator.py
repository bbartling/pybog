"""Time-stepped CDL offline simulator for LBNL validation replay."""

from __future__ import annotations

import json
import math
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from typing import Any

from bog_builder.cdl.derivative import DerivativeState
from bog_builder.cdl.derivative import state_from_props as derivative_state_from_props
from bog_builder.cdl.psychrometrics import (
    dew_point_tdrybul_phi,
    specific_enthalpy_tdrybul_phi,
    wet_bulb_tdrybul_phi,
)
from bog_builder.cdl.simulator import apply_writable_priorities, slots_settled, unsettled_error
from bog_builder.cdl.time_suppression import TimeSuppressionState, state_from_props

SlotKey = tuple[str, str]
BlockFn = Callable[..., float | bool]


_TIME_EPS = 1e-9


def _rel_seconds(raw: Any) -> float:
    """A ``b:RelTime`` value (milliseconds, number or string) in seconds."""
    if isinstance(raw, dict):
        raw = raw.get("value", 0)
    return float(raw or 0) / 1000.0


def _slot(component: str, slot: str) -> SlotKey:
    return component, slot


def time_table_value(props: dict[str, Any], time: float) -> float:
    """Evaluate a single-output CDL ``Reals.Sources.TimeTable`` at ``time``."""
    rows = props.get("table", "[[0, 0]]")
    if isinstance(rows, str):
        rows = json.loads(rows)
    scale = float(props.get("timeScale", 1.0))
    offset = float(props.get("offset", 0.0))
    ts = [float(r[0]) * scale for r in rows]
    ys = [float(r[1]) for r in rows]
    t = float(time)
    span = ts[-1] - ts[0]
    extrap = str(props.get("extrapolation", "Periodic"))
    if extrap == "Periodic" and span > 0 and (t < ts[0] or t > ts[-1]):
        t = ts[0] + math.fmod(t - ts[0], span)
        if t < ts[0]:
            t += span
    eps = 1e-9 * max(1.0, abs(t))
    if t < ts[0] - eps:
        return ys[0] + offset
    if t >= ts[-1] - eps:
        return ys[-1] + offset
    idx = 0
    for i, ti in enumerate(ts):
        if ti <= t + eps:
            idx = i
    if str(props.get("smoothness", "LinearSegments")) == "ConstantSegments":
        return ys[idx] + offset
    j = min(idx + 1, len(ts) - 1)
    if ts[j] == ts[idx]:
        return ys[j] + offset
    frac = (t - ts[idx]) / (ts[j] - ts[idx])
    return ys[idx] + frac * (ys[j] - ys[idx]) + offset


_AD = ("inA", "inB", "inC", "inD")
_AB = frozenset(("inA", "inB"))
_ABCD = frozenset(_AD)
_SELECT = frozenset(("select", *(f"in{c}" for c in "ABCDEFGHIJ")))
_SWITCH = frozenset(("inSwitch", "inTrue", "inFalse"))
_PRIORITIES = frozenset(f"in{i}" for i in range(1, 17))
_PSYCHRO = frozenset(("inTemp", "inHumidity", "TDryBul", "phi"))
_UNARY = frozenset(("inA",))
_NONE: frozenset[str] = frozenset()

#: Input slots each block model reads. A link into any other slot of a listed
#: type, or a block of a type that is not listed, makes ``evaluate`` raise
#: ``NotImplementedError`` instead of returning a value the link had no part in.
MODELED_INPUTS: dict[str, frozenset[str]] = {
    "cdlSim:RampSource": _NONE,
    "cdlSim:SinSource": _NONE,
    "cdlSim:PulseSource": _NONE,
    "cdlSim:NumericPulseSource": _NONE,
    "cdlSim:IntegerChange": frozenset(("in",)),
    "cdlSim:MovingAverage": frozenset(("in", "inA")),
    "cdlSim:TimerAccumulating": frozenset(("in", "reset")),
    "cdlSim:OnCounter": frozenset(("in", "reset")),
    "cdlSim:Timer": frozenset(("in",)),
    "cdlSim:Toggle": frozenset(("in", "clr")),
    "cdlSim:Stage": frozenset(("in",)),
    "cdlSim:SunRiseSet": _NONE,
    "cdlSim:Sort": frozenset(f"in{i}" for i in range(1, 11)),
    "cdlSim:VariablePulse": frozenset(("in",)),
    "cdlSim:Proof": frozenset(("u_s", "u_m")),
    "cdlSim:TimeTable": _NONE,
    "cdlSim:PeriodicTimeTable": _NONE,
    "cdlSim:PeriodicBooleanTimeTable": _NONE,
    "cdlSim:TriggeredMax": frozenset(("in", "trigger")),
    "cdlSim:TriggeredMovingMean": frozenset(("in", "trigger")),
    "cdlSim:CivilTime": _NONE,
    "cdlSim:CalendarTime": _NONE,
    # The stock stand-in is a MultiVibrator feeding a OneShot; both carry this type.
    "cdlSim:SampleTrigger": frozenset(("in",)),
    "cdlSim:IntegratorWithReset": frozenset(("inA", "inB", "inC")),
    "cdlSim:WetBulb_TDryBulPhi": _PSYCHRO,
    "cdlSim:DewPoint_TDryBulPhi": _PSYCHRO,
    "cdlSim:SpecificEnthalpy_TDryBulPhi": _PSYCHRO,
    "cdlSim:TimeSuppression": frozenset(("inA", "inB", "TSet", "TZon")),
    "cdlSim:LimitSlewRate": frozenset(("inA", "in")),
    "cdlSim:Derivative": frozenset(("inA", "inB", "inC")),
    "kitControl:Psychrometric": _PSYCHRO,
    # A link into a constant's out replaces its value.
    "kitControl:NumericConst": frozenset(("out",)),
    "kitControl:BooleanConst": frozenset(("out",)),
    "kitControl:Add": _ABCD,
    "kitControl:Subtract": _AB,
    "kitControl:Multiply": _ABCD,
    "kitControl:Divide": _AB,
    "kitControl:GreaterThan": _AB,
    "kitControl:GreaterThanEqual": _AB,
    "kitControl:LessThan": _AB,
    "kitControl:LessThanEqual": _AB,
    "kitControl:Equal": _AB,
    "kitControl:NotEqual": _AB,
    "kitControl:And": _ABCD,
    "kitControl:Or": _ABCD,
    "kitControl:Xor": _ABCD,
    "kitControl:Not": frozenset(("in",)),
    "kitControl:AbsValue": _UNARY,
    "kitControl:Sine": _UNARY,
    "kitControl:Cosine": _UNARY,
    "kitControl:Tangent": _UNARY,
    "kitControl:ArcSine": _UNARY,
    "kitControl:ArcCosine": _UNARY,
    "kitControl:ArcTangent": _UNARY,
    "kitControl:Exponential": _UNARY,
    "kitControl:LogNatural": _UNARY,
    "kitControl:LogBase10": _UNARY,
    "kitControl:SquareRoot": _UNARY,
    "kitControl:ArcTangent2": _AB,
    "kitControl:Modulus": _AB,
    "kitControl:Average": _ABCD,
    "kitControl:Maximum": _ABCD,
    "kitControl:Minimum": _ABCD,
    "kitControl:Reset": frozenset(
        ("inA", "inputLowLimit", "inputHighLimit", "outputLowLimit", "outputHighLimit")
    ),
    "kitControl:NumericSwitch": _SWITCH,
    "kitControl:BooleanSwitch": _SWITCH,
    "kitControl:NumericSelect": _SELECT,
    "kitControl:BooleanSelect": _SELECT,
    "kitControl:OneShot": frozenset(("in",)),
    "kitControl:BooleanDelay": frozenset(("in",)),
    "kitControl:NumericLatch": frozenset(("in", "clock")),
    "kitControl:NumericDelay": frozenset(("in",)),
    "kitControl:LoopPoint": frozenset(("controlledVariable", "setpoint", "loopEnable")),
    "control:NumericWritable": _PRIORITIES,
    "control:BooleanWritable": _PRIORITIES,
    "control:StringWritable": _PRIORITIES,
}


def _number(raw: Any, default: float) -> float:
    """A numeric property, written as a number or as ``{"value": number}``."""
    if isinstance(raw, dict):
        raw = raw.get("value")
    return default if raw is None else float(raw)


def _stage_from_u(u: float, n: int, sta_thr: list[float]) -> int:
    """Stage index for ``u`` given Modelica ``staThr[1..n] = (0..n-1)/n``."""
    if u >= sta_thr[n - 1]:
        return n
    for i in range(1, n):
        # Modelica 1-based: for i in 2:n, match staThr[i-1] <= u < staThr[i] → y = i-1
        if u < sta_thr[i] and u >= sta_thr[i - 1]:
            return i
    return 0


def _hysteresis_flag(prev: bool, u: float, threshold: float, h: float) -> bool:
    """Modelica CDL stage checkUpper/checkLower hysteresis."""
    if not prev:
        return u > threshold + h
    return u >= threshold - h


_SUN_K1 = math.sin(23.45 * 2 * math.pi / 360)
_SUN_K2 = 2 * math.pi / 365.25


def _sun_next_hour_angle(
    t: float, tim_dif_loc_civ: float, lat: float
) -> tuple[float, float, float]:
    """Modelica ``SunRiseSet.nextHourAngle`` → (houAng, tNext, timCor)."""
    i_day = 1
    while True:
        t_next = t + i_day * 86400.0
        bt = math.pi * ((t_next + 86400.0) / 86400.0 - 81.0) / 182.0
        eqn_tim = 60.0 * (
            9.87 * math.sin(2.0 * bt) - 7.53 * math.cos(bt) - 1.5 * math.sin(bt)
        )
        tim_cor = eqn_tim + tim_dif_loc_civ
        dec_ang = math.asin(-_SUN_K1 * math.cos((t_next / 86400.0 + 10.0) * _SUN_K2))
        cos_hou = -math.tan(lat) * math.tan(dec_ang)
        if abs(cos_hou) <= 1.0:
            return math.acos(cos_hou), t_next, tim_cor
        i_day += 1


def _sun_compute_rise(
    t: float, sta_tim: float, tim_dif_loc_civ: float, lat: float
) -> float:
    hou_ang, t_next, tim_cor = _sun_next_hour_angle(t, tim_dif_loc_civ, lat)
    sun_ris = (
        (12.0 - hou_ang * 24.0 / (2.0 * math.pi) - tim_cor / 3600.0) * 3600.0
        + math.floor(t_next / 86400.0) * 86400.0
    )
    return sun_ris + 86400.0 if sta_tim > sun_ris else sun_ris


def _sun_compute_set(
    t: float, sta_tim: float, tim_dif_loc_civ: float, lat: float
) -> float:
    hou_ang, t_next, tim_cor = _sun_next_hour_angle(t, tim_dif_loc_civ, lat)
    sun_set = (
        (12.0 + hou_ang * 24.0 / (2.0 * math.pi) - tim_cor / 3600.0) * 3600.0
        + math.floor(t_next / 86400.0) * 86400.0
    )
    return sun_set + 86400.0 if sta_tim > sun_set else sun_set


def _sun_init_state(sta_tim: float, lat: float, lon: float, tim_zon: float) -> dict[str, Any]:
    """Initial ``nextSunRise`` / ``nextSunSet`` matching Modelica ``SunRiseSet``."""
    tim_dif = lon * 43200.0 / math.pi - tim_zon
    next_rise = _sun_compute_rise(sta_tim - 86400.0, sta_tim, tim_dif, lat)
    # Continuous cosHou at init (Modelica) — polar night/day adjusts nextSunSet.
    dec_ang = math.asin(-_SUN_K1 * math.cos((sta_tim / 86400.0 + 10.0) * _SUN_K2))
    cos_hou = -math.tan(lat) * math.tan(dec_ang)
    next_set = _sun_compute_set(sta_tim - 86400.0, sta_tim, tim_dif, lat)
    if cos_hou < -1.0:
        next_set -= 86400.0
    return {
        "staTim": sta_tim,
        "timDifLocCiv": tim_dif,
        "nextSunRise": next_rise,
        "nextSunSet": next_set,
    }


# Blocks advanced once per evaluate by a ``_capture_*`` pass.
_CAPTURED_TYPES = frozenset(
    {"kitControl:NumericLatch", "cdlSim:TimeSuppression", "cdlSim:Derivative"}
)


@dataclass
class TimedSimulationGraph:
    """Evaluate kitControl + cdlSim wiring at simulation time `time`."""

    block_types: dict[str, str]
    block_properties: dict[str, dict[str, Any]]
    links: list[tuple[str, str, str, str]]
    constants: dict[SlotKey, float | bool] = field(default_factory=dict)
    output_aliases: dict[str, str] = field(default_factory=dict)
    time: float = 0.0
    t0: float = 0.0
    last_dt: float = 0.01
    state: dict[str, Any] = field(default_factory=dict)
    # Settled slot values from the previous evaluate. Niagara slots keep their
    # value between executions, so feedback loops (Hysteresis set/hold) start
    # each step from the last settled state instead of from nothing.
    carried: dict[SlotKey, float | bool] = field(default_factory=dict)
    # Evaluation order (sources first) and each block's outgoing links, built
    # on first use. See ``_settle``.
    _order: list[str] | None = field(default=None, repr=False)
    _out_links: dict[str, list[tuple[str, str, str]]] = field(default_factory=dict, repr=False)
    # Linked input slots per block, built on first use.
    _linked: dict[str, frozenset[str]] | None = field(default=None, repr=False)
    _checked: bool = field(default=False, repr=False)
    # Blocks whose ``out`` the caller supplied for the current evaluate.
    _supplied: frozenset[str] = field(default=frozenset(), repr=False)

    def _linked_slots(self, comp: str) -> frozenset[str]:
        if self._linked is None:
            linked: dict[str, set[str]] = {}
            for _src, _src_slot, tgt, tgt_slot in self.links:
                linked.setdefault(tgt, set()).add(tgt_slot)
            self._linked = {name: frozenset(slots) for name, slots in linked.items()}
        return self._linked.get(comp, _NONE)

    def _check_links_are_modeled(self) -> None:
        """Refuse a link into a slot the block model does not read.

        Such a link changes what a station computes and would change nothing
        here, so the trace would compare a different graph. Block types with
        no model at all are refused when they are evaluated.
        """
        for comp, kit_type in self.block_types.items():
            modeled = MODELED_INPUTS.get(kit_type)
            if modeled is None:
                continue
            ignored = sorted(self._linked_slots(comp) - modeled)
            if ignored:
                raise NotImplementedError(
                    f"Timed simulation of {kit_type!r} ({comp}) does not model a link "
                    f"into {', '.join(ignored)}"
                )
        self._checked = True

    def _extra_inputs(
        self, comp: str, values: dict[SlotKey, float | bool], default: float | bool
    ) -> list[float | bool]:
        """Values of ``inC`` and ``inD`` when they are linked (third and fourth inputs)."""
        linked = self._linked_slots(comp)
        return [
            values.get(_slot(comp, slot), default) for slot in ("inC", "inD") if slot in linked
        ]

    def reset(self, t0: float) -> None:
        self.time = t0
        self.t0 = t0
        self.last_dt = 0.0
        self.state.clear()
        self.carried.clear()
        for comp, kit_type in self.block_types.items():
            props = self.block_properties.get(comp, {})
            if kit_type == "cdlSim:IntegratorWithReset":
                self.state[comp] = float(props.get("y_start", 0.0))

    def advance(self, dt: float) -> None:
        self.last_dt = dt
        self.time += dt

    def evaluate(self, external: dict[str, float | bool] | None = None) -> dict[str, dict[str, float | bool]]:
        if not self._checked:
            self._check_links_are_modeled()
        self._supplied = frozenset(external or ())
        values: dict[SlotKey, float | bool] = dict(self.carried)
        values.update(self.constants)
        if external:
            for name, value in external.items():
                values[_slot(name, "out")] = value

        kit_blocks = dict(self.block_types)
        numeric_next: dict[str, float] = {}
        deferred: dict[str, Any] = {}
        if not self.carried:
            # First step: hold seeded loop outputs (``pre_out``, CDL pre(y)) so the
            # rest of the loop settles around them, then release.
            seeds = {
                comp: bool(props["pre_out"])
                for comp, props in self.block_properties.items()
                if "pre_out" in props and comp in kit_blocks
            }
            # Edge detectors stay quiet in this pre-pass: a loop holding a OneShot
            # (Latch, TrueFalseHold) first settles on its inputs, so a OneShot
            # only fires on the start value of a signal, never on a guess.
            quiet = {
                comp: False
                for comp, kit_type in kit_blocks.items()
                if kit_type == "kitControl:OneShot"
            }
            if seeds or quiet:
                self._settle(
                    values,
                    kit_blocks,
                    numeric_next,
                    deferred,
                    pinned={**quiet, **seeds},
                )
        self._settle(values, kit_blocks, numeric_next, deferred)

        self._capture_numeric_latches(values, numeric_next, deferred)
        self._capture_time_suppressions(values, deferred)
        self._capture_derivatives(values, deferred)

        # Stateful blocks above advance exactly once per evaluate. Settle again with
        # their captured outputs pinned so downstream blocks see this step's value.
        pinned = {
            comp: values[_slot(comp, "out")]
            for comp, kit_type in kit_blocks.items()
            if kit_type in _CAPTURED_TYPES and _slot(comp, "out") in values
        }
        if pinned:
            self._settle(values, kit_blocks, numeric_next, deferred, pinned=pinned)

        for comp, y in numeric_next.items():
            self.state[comp] = y
        self.state.update(deferred)
        self.carried = dict(values)

        nested: dict[str, dict[str, float | bool]] = {}
        for (comp, slot), val in values.items():
            if comp in self.block_types:
                nested.setdefault(comp, {})[slot] = val
        for ports in nested.values():
            if "out" in ports and "y" not in ports:
                ports["y"] = ports["out"]
            if "y" in ports and "out" not in ports:
                ports["out"] = ports["y"]
        for block_id, comp in self.output_aliases.items():
            if comp in nested:
                nested[block_id] = nested[comp]
        return nested

    def _eval_block(
        self,
        comp: str,
        kit_type: str,
        values: dict[SlotKey, float | bool],
        numeric_next: dict[str, float],
        deferred: dict[str, Any],
    ) -> float | bool:
        props = self.block_properties.get(comp, {})
        dt_step = max(self.last_dt, 1e-12)
        if kit_type == "cdlSim:RampSource":
            height = float(props.get("height", 1.0))
            duration = float(props.get("duration", 1.0))
            offset = float(props.get("offset", 0.0))
            start = float(props.get("startTime", 0.0))
            t = self.time
            if t < start:
                return offset
            if t < start + duration:
                return offset + (t - start) * height / duration
            return offset + height
        if kit_type == "cdlSim:SinSource":
            amp = float(props.get("amplitude", 1.0))
            freq = float(props.get("freqHz", 1.0))
            phase = float(props.get("phase", 0.0))
            offset = float(props.get("offset", 0.0))
            start = float(props.get("startTime", 0.0))
            if self.time < start:
                return offset
            return offset + amp * math.sin(
                2 * math.pi * freq * (self.time - start) + phase
            )
        if kit_type == "cdlSim:PulseSource":
            width = max(0.0, min(1.0, float(props.get("width", 0.5))))
            period = float(props.get("period", 1.0))
            shift = float(props.get("shift", 0.0))
            if period <= 0:
                return False
            phase = ((self.time - shift) % period + period) % period
            return phase < width * period
        if kit_type == "cdlSim:NumericPulseSource":
            # Buildings OBC Reals/Integers.Sources.Pulse.js
            width = float(props.get("width", 0.5))
            period = float(props.get("period", 1.0))
            shift = float(props.get("shift", 0.0))
            amplitude = float(props.get("amplitude", 1.0))
            offset = float(props.get("offset", 0.0))
            if period <= 0 or width <= 0 or width > 1:
                return offset
            phase = ((self.time - shift) % period + period) % period
            pulse = amplitude if phase < width * period else 0.0
            return pulse + offset
        if kit_type == "cdlSim:IntegerChange":
            # Buildings OBC Change.js: compare u to previous (pre_u_start), then store u.
            u = int(round(float(values.get(_slot(comp, "in"), 0.0))))
            prev = self.state.get(comp)
            if prev is None:
                prev = int(round(float(props.get("pre_u_start", 0))))
            else:
                prev = int(prev)
            y = u != prev
            up = u > prev
            down = u < prev
            values[_slot(comp, "y")] = y
            values[_slot(comp, "up")] = up
            values[_slot(comp, "down")] = down
            deferred[comp] = u
            return y
        if kit_type == "cdlSim:MovingAverage":
            # Zero-order hold of the previous sample over the elapsed interval,
            # then (μ(t)−μ(t−δ))/δ after startup (Buildings OBC MovingAverage.js
            # shape, with the held-previous-u rule so a step at time t does not
            # pollute the window that ends at t).
            u = float(
                values.get(
                    _slot(comp, "in"),
                    values.get(_slot(comp, "inA"), 0.0),
                )
            )
            delta = float(props.get("delta", 0.0))
            t = float(self.time)
            state = self.state.get(comp)
            if not isinstance(state, dict):
                state = {
                    "mu": 0.0,
                    "history": [],  # list of (t, mu)
                    "t_start": float(self.t0),
                    "t_int": float(self.t0),
                    "prev_u": float(u),
                    "mode": False,
                }
            prev_u = float(state["prev_u"])
            t_int = float(state["t_int"])
            mu = float(state["mu"])
            # Integrate only when the simulation clock has moved; repeated
            # evaluate() at the same time must not double-count.
            if t > t_int + _TIME_EPS:
                mu = mu + prev_u * (t - t_int)
                t_int = t
            history: list[tuple[float, float]] = list(state["history"])
            if not history or abs(history[-1][0] - t) > _TIME_EPS:
                history.append((t, mu))
            else:
                history[-1] = (t, mu)
            keep_from = t - delta - max(float(dt_step), 0.0)
            while len(history) > 2 and history[1][0] < keep_from:
                history.pop(0)

            def mu_at(target: float) -> float:
                if not history or target <= history[0][0]:
                    return history[0][1] if history else 0.0
                i = len(history) - 1
                while i > 0 and history[i][0] > target:
                    i -= 1
                a_t, a_mu = history[i]
                if i + 1 >= len(history):
                    return a_mu
                b_t, b_mu = history[i + 1]
                if b_t <= a_t:
                    return a_mu
                f = (target - a_t) / (b_t - a_t)
                return a_mu + f * (b_mu - a_mu)

            mu_del = mu_at(t - delta) if delta > 0 else 0.0
            mode = bool(state["mode"]) or (t >= float(state["t_start"]) + delta)
            if mode and delta > 0:
                y = (mu - mu_del) / delta
            else:
                y = (mu - mu_del) / (t - float(state["t_start"]) + 1e-3)
            deferred[comp] = {
                "mu": mu,
                "history": history,
                "t_start": float(state["t_start"]),
                "t_int": t_int,
                "prev_u": float(u),
                "mode": mode,
            }
            return y
        if kit_type == "cdlSim:TimerAccumulating":
            # Buildings OBC TimerAccumulating.js: accumulate on-time across u pulses.
            u = bool(values.get(_slot(comp, "in"), False))
            reset = bool(values.get(_slot(comp, "reset"), False))
            thr = float(props.get("t", 0.0))
            now = float(self.time)
            state = self.state.get(comp)
            if not isinstance(state, dict):
                entry_time = now
                y_acc = 0.0
                passed = thr <= 0.0
                prev_u = False
                prev_reset = False
            else:
                entry_time = float(state["entry_time"])
                y_acc = float(state["y_acc"])
                passed = bool(state["passed"])
                prev_u = bool(state["prev_u"])
                prev_reset = bool(state["prev_reset"])
                if reset and not prev_reset:
                    entry_time = now
                    passed = thr <= 0.0
                    y_acc = 0.0
                elif u and not prev_u:
                    entry_time = now
                    passed = thr <= y_acc
                elif u and now >= thr + entry_time - y_acc:
                    passed = True
                elif not u and prev_u:
                    y_acc = y_acc + (now - entry_time)
            y = y_acc + (now - entry_time) if u else y_acc
            values[_slot(comp, "y")] = y
            values[_slot(comp, "passed")] = passed
            deferred[comp] = {
                "entry_time": entry_time,
                "y_acc": y_acc,
                "passed": passed,
                "prev_u": u,
                "prev_reset": reset,
            }
            return y
        if kit_type == "cdlSim:Timer":
            # Buildings OBC Timer.js: elapsed since u rose; passed when elapsed ≥ t.
            u = bool(values.get(_slot(comp, "in"), False))
            thr = float(props.get("t", 0.0))
            now = float(self.time)
            state = self.state.get(comp)
            if not isinstance(state, dict):
                entry_time = now
                passed = thr <= 0.0
                prev_u = u
            else:
                entry_time = float(state["entry_time"])
                passed = bool(state["passed"])
                prev_u = bool(state["prev_u"])
                if u and not prev_u:
                    entry_time = now
                    passed = thr <= 0.0
                elif u and now >= thr + entry_time:
                    passed = True
                elif not u and prev_u:
                    passed = False
            y = (now - entry_time) if u else 0.0
            values[_slot(comp, "y")] = y
            values[_slot(comp, "passed")] = passed
            deferred[comp] = {
                "entry_time": entry_time,
                "passed": passed,
                "prev_u": u,
            }
            return y
        if kit_type == "cdlSim:Toggle":
            # Buildings OBC Toggle.js: rising u toggles; level clr forces false.
            u = bool(values.get(_slot(comp, "in"), False))
            clr = bool(values.get(_slot(comp, "clr"), False))
            state = self.state.get(comp)
            if not isinstance(state, dict):
                y = False if clr else u
                prev_u = u
            else:
                y = bool(state["y"])
                prev_u = bool(state["prev_u"])
                if clr:
                    y = False
                elif u and not prev_u:
                    y = not y
            deferred[comp] = {"y": y, "prev_u": u}
            return y
        if kit_type == "cdlSim:Stage":
            # Buildings OBC / Modelica Integers.Stage: hysteretic thresholds + hold.
            u = float(values.get(_slot(comp, "in"), 0.0))
            n = max(1, int(round(float(props.get("n", 1)))))
            hold = float(props.get("holdDuration", 0.0))
            h = float(props.get("h", 0.02 / n))
            pre_y_start = int(round(float(props.get("pre_y_start", 0))))
            sta_thr = [(i / n) for i in range(n)]
            state = self.state.get(comp)
            if not isinstance(state, dict):
                y = pre_y_start
                upper = 0.0
                lower = 0.0
                prev_check_upper = False
                prev_check_lower = True
                t_next = float(self.time) + hold
            else:
                y = int(state["y"])
                upper = float(state["upperThreshold"])
                lower = float(state["lowerThreshold"])
                prev_check_upper = bool(state["checkUpper"])
                prev_check_lower = bool(state["checkLower"])
                t_next = float(state["tNext"])
            check_upper = _hysteresis_flag(prev_check_upper, u, upper, h)
            check_lower = _hysteresis_flag(prev_check_lower, u, lower, h)
            now = float(self.time)
            if now >= t_next - _TIME_EPS and (check_upper or not check_lower):
                t_next = now + hold
                y = _stage_from_u(u, n, sta_thr)
                upper = sta_thr[n - 1] if y == n else sta_thr[y]
                # Modelica: lowerThreshold = if y==0 then pre(lower) else staThr[y]
                # staThr is 1-based; staThr[y] for y>=1 is (y-1)/n = sta_thr[y-1]
                if y != 0:
                    lower = sta_thr[y - 1]
            deferred[comp] = {
                "y": y,
                "upperThreshold": upper,
                "lowerThreshold": lower,
                "checkUpper": check_upper,
                "checkLower": check_lower,
                "tNext": t_next,
            }
            return float(y)
        if kit_type == "cdlSim:SunRiseSet":
            # Buildings Modelica Utilities.SunRiseSet (sim time, not wall clock).
            lat = float(props.get("lat", 0.0))
            lon = float(props.get("lon", 0.0))
            tim_zon = float(props.get("timZon", 0.0))
            state = self.state.get(comp)
            if not isinstance(state, dict):
                state = _sun_init_state(float(self.time), lat, lon, tim_zon)
            next_rise = float(state["nextSunRise"])
            next_set = float(state["nextSunSet"])
            sta_tim = float(state["staTim"])
            tim_dif = float(state["timDifLocCiv"])
            now = float(self.time)
            if now >= next_rise - _TIME_EPS:
                next_rise = _sun_compute_rise(now, sta_tim, tim_dif, lat)
            if now >= next_set - _TIME_EPS:
                next_set = _sun_compute_set(now, sta_tim, tim_dif, lat)
            sun_up = next_set < next_rise
            values[_slot(comp, "nextSunRise")] = next_rise
            values[_slot(comp, "nextSunSet")] = next_set
            values[_slot(comp, "sunUp")] = sun_up
            deferred[comp] = {
                "staTim": sta_tim,
                "timDifLocCiv": tim_dif,
                "nextSunRise": next_rise,
                "nextSunSet": next_set,
            }
            return next_rise
        if kit_type == "cdlSim:Sort":
            # Buildings OBC Sort.js: sorted values + 1-based original indices.
            nin = max(1, int(round(float(props.get("nin", 1)))))
            ascending = bool(props.get("ascending", True))
            raw = [
                float(values.get(_slot(comp, f"in{i}"), 0.0)) for i in range(1, nin + 1)
            ]
            ordered = sorted(
                enumerate(raw, start=1),
                key=lambda item: item[1],
                reverse=not ascending,
            )
            for pos, (orig_idx, val) in enumerate(ordered, start=1):
                values[_slot(comp, f"y{pos}")] = val
                values[_slot(comp, f"yIdx{pos}")] = float(orig_idx)
            return ordered[0][1] if ordered else 0.0
        if kit_type == "cdlSim:VariablePulse":
            # Buildings OBC VariablePulse.js: width = u*period, with min hold.
            u = float(values.get(_slot(comp, "in"), 0.0))
            period = float(props.get("period", 1.0))
            delta_u = float(props.get("deltaU", 0.01))
            min_hold = float(props.get("minTruFalHol", 0.01 * period))
            adj = max(period, min_hold * 2.02)
            now = float(self.time)
            state = self.state.get(comp)
            if not isinstance(state, dict):
                sampled = u
                t0 = now
                y = False
                entry_true = float("-inf")
                entry_false = float("-inf")
                prev_change = False
                initial = True
            else:
                sampled = float(state["sampled"])
                t0 = float(state["t0"])
                y = bool(state["y"])
                entry_true = float(state["entryTimeTrue"])
                entry_false = float(state["entryTimeFalse"])
                prev_change = bool(state["prevChange"])
                initial = False
            change = abs(u - sampled) > delta_u
            if change and not prev_change:
                t0 = now
            if change:
                sampled = u
            if u <= 0.0:
                cycle = False
            elif u >= 1.0:
                cycle = True
            else:
                # Round period index like Modelica Utilities.Math.Functions.round n=6.
                phase0 = round(math.floor((now - t0) / adj) * adj, 6)
                t_sta = t0 + phase0
                t_end = t_sta + u * adj
                cycle = t_sta <= now < t_end
            if initial:
                y = cycle
                if y:
                    entry_true = now
                else:
                    entry_false = now
            else:
                can_update = (
                    now >= entry_true + min_hold - _TIME_EPS
                    and now >= entry_false + min_hold - _TIME_EPS
                )
                if cycle != bool(state.get("prevCycle", y)) or can_update:
                    new_y = cycle if can_update else y
                    if new_y != y:
                        if new_y:
                            entry_true = now
                        else:
                            entry_false = now
                    y = new_y
            deferred[comp] = {
                "sampled": sampled,
                "t0": t0,
                "y": y,
                "entryTimeTrue": entry_true,
                "entryTimeFalse": entry_false,
                "prevChange": change,
                "prevCycle": cycle,
            }
            return y
        if kit_type == "cdlSim:Proof":
            # Modelica Logical.Proof documentation: lock-on / lock-off alarms.
            u_s = bool(values.get(_slot(comp, "u_s"), False))
            u_m = bool(values.get(_slot(comp, "u_m"), False))
            debounce = float(props.get("debounce", 0.0))
            feedback = float(props.get("feedbackDelay", 0.0))
            now = float(self.time)
            state = self.state.get(comp)
            if not isinstance(state, dict):
                prev_s = u_s
                prev_m = u_m
                t_s = now
                t_m = now
                y_fal = False
                y_tru = False
            else:
                prev_s = bool(state["prev_s"])
                prev_m = bool(state["prev_m"])
                t_s = float(state["t_s"])
                t_m = float(state["t_m"])
                y_fal = bool(state["yLocFal"])
                y_tru = bool(state["yLocTru"])
            if u_s != prev_s:
                t_s = now
            if u_m != prev_m:
                t_m = now
            # Verify once either the feedback+debounce or debounce timer lapsed.
            fb_done = now >= t_s + feedback + debounce - _TIME_EPS
            deb_done = now >= t_m + debounce - _TIME_EPS
            if fb_done or deb_done:
                stable = now >= t_m + debounce - _TIME_EPS
                if not stable:
                    y_fal = True
                    y_tru = True
                elif u_s == u_m:
                    y_fal = False
                    y_tru = False
                elif u_s:
                    y_fal = True
                    y_tru = False
                else:
                    y_fal = False
                    y_tru = True
            values[_slot(comp, "yLocFal")] = y_fal
            values[_slot(comp, "yLocTru")] = y_tru
            deferred[comp] = {
                "prev_s": u_s,
                "prev_m": u_m,
                "t_s": t_s,
                "t_m": t_m,
                "yLocFal": y_fal,
                "yLocTru": y_tru,
            }
            return y_fal
        if kit_type == "cdlSim:OnCounter":
            # Buildings OBC OnCounter.js: rising trigger increments; rising reset → y_start.
            trigger = bool(values.get(_slot(comp, "in"), False))
            reset = bool(values.get(_slot(comp, "reset"), False))
            y_start = int(round(float(props.get("y_start", 0))))
            state = self.state.get(comp)
            if not isinstance(state, dict):
                y = y_start
                prev_trigger = False
                prev_reset = False
            else:
                y = int(state["y"])
                prev_trigger = bool(state["prev_trigger"])
                prev_reset = bool(state["prev_reset"])
            if reset and not prev_reset:
                y = y_start
            elif trigger and not prev_trigger:
                y = y + 1
            deferred[comp] = {
                "y": y,
                "prev_trigger": trigger,
                "prev_reset": reset,
            }
            return float(y)
        if kit_type == "cdlSim:TimeTable":
            return time_table_value(props, self.time)
        if kit_type in ("cdlSim:PeriodicTimeTable", "cdlSim:PeriodicBooleanTimeTable"):
            # Buildings OBC Integers/Logical.Sources.TimeTable (period wrap).
            # Multi-column tables write y1..ynout; ``out`` / primary return is y1.
            rows = props.get("table", "[[0, 0]]")
            if isinstance(rows, str):
                rows = json.loads(rows)
            period = float(props.get("period", 1.0))
            scale = float(props.get("timeScale", 1.0))
            as_bool = kit_type == "cdlSim:PeriodicBooleanTimeTable" or bool(
                props.get("asBoolean", False)
            )
            nout = int(props.get("nout", max(0, len(rows[0]) - 1) if rows else 0))
            if period <= 0 or not rows or nout < 1:
                return False if as_bool else 0.0
            stamps = [float(r[0]) * scale for r in rows]
            if stamps and stamps[-1] >= period:
                stamps[-1] = period - 1e-6
            t_s = ((float(self.time) % period) + period) % period
            idx = 0
            for i, ti in enumerate(stamps):
                if t_s >= ti - 1e-6:
                    idx = i
            row = rows[idx]
            for col in range(1, nout + 1):
                raw = float(row[col]) if col < len(row) else 0.0
                if as_bool:
                    values[_slot(comp, f"y{col}")] = bool(raw > 0)
                else:
                    values[_slot(comp, f"y{col}")] = float(round(raw))
            y0 = values[_slot(comp, "y1")]
            values[_slot(comp, "out")] = y0
            return y0
        if kit_type == "cdlSim:TriggeredMax":
            u = float(values.get(_slot(comp, "in"), 0.0))
            trigger = bool(values.get(_slot(comp, "trigger"), False))
            state = self.state.get(comp)
            if not isinstance(state, dict):
                y = u
                prev_trigger = False
            else:
                y = float(state["y"])
                prev_trigger = bool(state["prev_trigger"])
                if trigger and not prev_trigger:
                    y = max(y, abs(u))
            deferred[comp] = {"y": y, "prev_trigger": trigger}
            return y
        if kit_type == "cdlSim:TriggeredMovingMean":
            u = float(values.get(_slot(comp, "in"), 0.0))
            trigger = bool(values.get(_slot(comp, "trigger"), False))
            n = max(1, int(round(float(props.get("n", 1)))))
            state = self.state.get(comp)
            if not isinstance(state, dict):
                samples = [u]
                prev_trigger = False
                y = u
            else:
                samples = list(state["samples"])
                prev_trigger = bool(state["prev_trigger"])
                y = float(state["y"])
                if trigger and not prev_trigger:
                    samples.append(u)
                    if len(samples) > n:
                        samples = samples[-n:]
                    y = sum(samples) / len(samples)
            deferred[comp] = {
                "samples": samples,
                "prev_trigger": trigger,
                "y": y,
            }
            return y
        if kit_type == "cdlSim:SampleTrigger":
            period = float(props.get("period", 1.0))
            if period <= 0:
                return False
            shift = float(props.get("shift", 0.0))
            phase = ((self.time - shift) % period + period) % period
            return phase < dt_step
        if kit_type == "cdlSim:IntegratorWithReset":
            y = float(self.state.get(comp, props.get("y_start", 0.0)))
            trigger = bool(values.get(_slot(comp, "inB"), False))
            prev_trig = self.state.get(f"{comp}#trig")
            if prev_trig is not None and trigger and not prev_trig:
                y = float(values.get(_slot(comp, "inC"), 0.0))
            u = float(values.get(_slot(comp, "inA"), 0.0))
            k = float(props.get("k", 1.0))
            if abs(self.time - self.t0) > 1e-12:
                y += k * u * dt_step
            numeric_next[comp] = y
            deferred[f"{comp}#trig"] = trigger
            return y
        if kit_type in (
            "kitControl:Psychrometric",
            "cdlSim:WetBulb_TDryBulPhi",
            "cdlSim:DewPoint_TDryBulPhi",
            "cdlSim:SpecificEnthalpy_TDryBulPhi",
        ):
            t_dry = float(
                values.get(
                    _slot(comp, "inTemp"),
                    values.get(_slot(comp, "TDryBul"), 273.15),
                )
            )
            phi = float(
                values.get(
                    _slot(comp, "inHumidity"),
                    values.get(_slot(comp, "phi"), 0.0),
                )
            )
            uni_con = float(props.get("uniCon", 1.0))
            t_wet = wet_bulb_tdrybul_phi(t_dry, phi, uni_con=uni_con)
            t_dew = dew_point_tdrybul_phi(t_dry, phi)
            enthalpy = specific_enthalpy_tdrybul_phi(t_dry, phi)
            values[_slot(comp, "TWetBul")] = t_wet
            values[_slot(comp, "outWetBulbTemp")] = t_wet
            values[_slot(comp, "TDewPoi")] = t_dew
            values[_slot(comp, "outDewPoint")] = t_dew
            values[_slot(comp, "h")] = enthalpy
            values[_slot(comp, "outEnthalpy")] = enthalpy
            if kit_type == "cdlSim:DewPoint_TDryBulPhi":
                return t_dew
            if kit_type == "cdlSim:SpecificEnthalpy_TDryBulPhi":
                return enthalpy
            return t_wet
        if kit_type == "cdlSim:TimeSuppression":
            # Hold the previous output during combinational settling. The
            # official step runs once after links propagate (see evaluate).
            state = self.state.get(comp)
            y = bool(state.y) if isinstance(state, TimeSuppressionState) else True
            values[_slot(comp, "yAftSup")] = y
            return y
        if kit_type == "cdlSim:LimitSlewRate":
            raw = values.get(_slot(comp, "inA"), values.get(_slot(comp, "in"), 0.0))
            u = float(raw)
            if comp not in self.state:
                y = u
            else:
                y = float(self.state[comp])
                if bool(props.get("enable", True)):
                    raise_rate = float(props.get("raisingSlewRate", 1.0))
                    fall_rate = float(
                        props.get("fallingSlewRate", -raise_rate)
                    )
                    td = float(props.get("Td", raise_rate * 10))
                    thr = (u - y) / td
                    thr = max(float(fall_rate), min(float(raise_rate), thr))
                    y += thr * dt_step
            numeric_next[comp] = y
            return y
        if kit_type == "kitControl:NumericConst":
            return float(values.get(_slot(comp, "out"), float(props.get("value", 0.0))))
        if kit_type == "kitControl:BooleanConst":
            return bool(values.get(_slot(comp, "out"), bool(props.get("value", False))))
        if kit_type == "kitControl:Add":
            return sum(
                float(values.get(_slot(comp, slot), 0.0))
                for slot in ("inA", "inB", "inC", "inD")
            )
        if kit_type == "kitControl:Subtract":
            return float(values.get(_slot(comp, "inA"), 0.0)) - float(
                values.get(_slot(comp, "inB"), 0.0)
            )
        if kit_type == "kitControl:Multiply":
            product = float(values.get(_slot(comp, "inA"), 1.0)) * float(
                values.get(_slot(comp, "inB"), 1.0)
            )
            for extra in self._extra_inputs(comp, values, 1.0):
                product *= float(extra)
            return product
        if kit_type == "kitControl:Divide":
            denom = float(values.get(_slot(comp, "inB"), 1.0))
            if denom == 0.0:
                return 0.0
            return float(values.get(_slot(comp, "inA"), 0.0)) / denom
        if kit_type == "kitControl:GreaterThan":
            return float(values.get(_slot(comp, "inA"), 0.0)) > float(
                values.get(_slot(comp, "inB"), 0.0)
            )
        if kit_type == "kitControl:GreaterThanEqual":
            return float(values.get(_slot(comp, "inA"), 0.0)) >= float(
                values.get(_slot(comp, "inB"), 0.0)
            )
        if kit_type == "kitControl:LessThan":
            return float(values.get(_slot(comp, "inA"), 0.0)) < float(
                values.get(_slot(comp, "inB"), 0.0)
            )
        if kit_type == "kitControl:LessThanEqual":
            return float(values.get(_slot(comp, "inA"), 0.0)) <= float(
                values.get(_slot(comp, "inB"), 0.0)
            )
        if kit_type == "kitControl:Equal":
            return float(values.get(_slot(comp, "inA"), 0.0)) == float(
                values.get(_slot(comp, "inB"), 0.0)
            )
        if kit_type == "kitControl:NotEqual":
            return float(values.get(_slot(comp, "inA"), 0.0)) != float(
                values.get(_slot(comp, "inB"), 0.0)
            )
        if kit_type in ("kitControl:And", "kitControl:Or", "kitControl:Xor"):
            # The kitControl guide's tables: And is true when every input is,
            # Or when any is, Xor when an odd number are.
            flags = [
                bool(values.get(_slot(comp, "inA"), False)),
                bool(values.get(_slot(comp, "inB"), False)),
                *(bool(v) for v in self._extra_inputs(comp, values, False)),
            ]
            if kit_type == "kitControl:And":
                return all(flags)
            if kit_type == "kitControl:Or":
                return any(flags)
            return sum(flags) % 2 == 1
        if kit_type == "kitControl:Not":
            return not bool(values.get(_slot(comp, "in"), False))
        if kit_type == "kitControl:AbsValue":
            return abs(float(values.get(_slot(comp, "inA"), 0.0)))
        unary = {
            "kitControl:Sine": math.sin,
            "kitControl:Cosine": math.cos,
            "kitControl:Tangent": math.tan,
            "kitControl:ArcSine": math.asin,
            "kitControl:ArcCosine": math.acos,
            "kitControl:ArcTangent": math.atan,
            "kitControl:Exponential": math.exp,
            "kitControl:LogNatural": math.log,
            "kitControl:LogBase10": math.log10,
            "kitControl:SquareRoot": math.sqrt,
        }
        if kit_type in unary:
            u = float(values.get(_slot(comp, "inA"), 0.0))
            if kit_type in ("kitControl:ArcSine", "kitControl:ArcCosine"):
                u = max(-1.0, min(1.0, u))
            if kit_type == "kitControl:SquareRoot":
                u = max(0.0, u)
            if kit_type in ("kitControl:LogNatural", "kitControl:LogBase10") and u <= 0.0:
                return -math.inf
            try:
                return float(unary[kit_type](u))
            except OverflowError:
                return math.inf
        if kit_type == "kitControl:ArcTangent2":
            u1 = float(values.get(_slot(comp, "inA"), 0.0))
            u2 = float(values.get(_slot(comp, "inB"), 0.0))
            return math.atan2(u1, u2)
        if kit_type == "cdlSim:CivilTime":
            return float(self.time)
        if kit_type == "cdlSim:CalendarTime":
            # Buildings OBC CalendarTime.js — UTC fields from sim time + zerTim offset.
            zer = str(props.get("zerTim", "UnixTimeStamp")).rsplit(".", 1)[-1]
            year_ref = int(round(float(props.get("yearRef", 2016))))
            offset = float(props.get("offset", 0.0))
            if zer in ("UnixTimeStamp", "UnixTimeStampGMT"):
                tim_off = 0.0
            elif zer == "Custom":
                tim_off = datetime(year_ref, 1, 1, tzinfo=timezone.utc).timestamp()
            elif zer.startswith("NY") and zer[2:].isdigit():
                tim_off = datetime(int(zer[2:]), 1, 1, tzinfo=timezone.utc).timestamp()
            else:
                # Ordinal NY2010.. style leftovers: treat unknown as unix.
                tim_off = 0.0
            date = datetime.fromtimestamp(
                float(self.time) + offset + tim_off, tz=timezone.utc
            )
            week_day = date.isoweekday()  # Mon=1 .. Sun=7 (matches OBC remap of getUTCDay)
            values[_slot(comp, "year")] = float(date.year)
            values[_slot(comp, "month")] = float(date.month)
            values[_slot(comp, "day")] = float(date.day)
            values[_slot(comp, "hour")] = float(date.hour)
            values[_slot(comp, "minute")] = (
                float(date.minute)
                + float(date.second) / 60.0
                + float(date.microsecond) / 60_000_000.0
            )
            values[_slot(comp, "weekDay")] = float(week_day)
            return float(date.year)
        if kit_type == "cdlSim:Derivative":
            state = self.state.get(comp)
            y = float(state.y) if isinstance(state, DerivativeState) else 0.0
            return y
        if kit_type == "kitControl:Modulus":
            denom = float(values.get(_slot(comp, "inB"), 1.0))
            if denom == 0.0:
                # kitControl guide: "If the inB value is 0, the output is NaN."
                return math.nan
            return float(values.get(_slot(comp, "inA"), 0.0)) % denom
        if kit_type in ("kitControl:Average", "kitControl:Maximum", "kitControl:Minimum"):
            # inC and inD count when they are linked (the guide's "valid inputs").
            numbers = [
                float(values.get(_slot(comp, "inA"), 0.0)),
                float(values.get(_slot(comp, "inB"), 0.0)),
                *(float(v) for v in self._extra_inputs(comp, values, 0.0)),
            ]
            if kit_type == "kitControl:Average":
                return sum(numbers) / len(numbers)
            return max(numbers) if kit_type == "kitControl:Maximum" else min(numbers)
        if kit_type == "control:NumericWritable":
            default = float(props.get("defaultValue", props.get("value", 0.0)))
            return float(values.get(_slot(comp, "out"), default))
        if kit_type == "control:BooleanWritable":
            default = bool(props.get("defaultValue", props.get("value", False)))
            return bool(values.get(_slot(comp, "out"), default))
        if kit_type == "control:StringWritable":
            default = str(props.get("defaultValue", props.get("value", "")))
            return values.get(_slot(comp, "out"), default)
        if kit_type == "kitControl:Reset":
            u = float(values.get(_slot(comp, "inA"), 0.0))
            x1 = float(
                values.get(
                    _slot(comp, "inputLowLimit"),
                    props.get("inputLowLimit", 0.0),
                )
            )
            x2 = float(
                values.get(
                    _slot(comp, "inputHighLimit"),
                    props.get("inputHighLimit", 1.0),
                )
            )
            f1 = float(
                values.get(
                    _slot(comp, "outputLowLimit"),
                    props.get("outputLowLimit", 0.0),
                )
            )
            f2 = float(
                values.get(
                    _slot(comp, "outputHighLimit"),
                    props.get("outputHighLimit", 1.0),
                )
            )
            if x2 == x1:
                return f1
            lo, hi = (x1, x2) if x1 <= x2 else (x2, x1)
            x_lim = min(max(u, lo), hi)
            return f1 + (f2 - f1) * (x_lim - x1) / (x2 - x1)
        if kit_type == "kitControl:NumericSwitch":
            flag = bool(values.get(_slot(comp, "inSwitch"), False))
            raw = values.get(_slot(comp, "inTrue" if flag else "inFalse"), 0.0)
            if isinstance(raw, bool):
                return raw
            return float(raw)
        if kit_type == "kitControl:BooleanSwitch":
            flag = bool(values.get(_slot(comp, "inSwitch"), False))
            return bool(values.get(_slot(comp, "inTrue" if flag else "inFalse"), False))
        if kit_type in ("kitControl:NumericSelect", "kitControl:BooleanSelect"):
            # select 1 = inA (the importer clamps the index to 1..nin first).
            # Station-checked for NumericSelect and BooleanSelect (1 = inA).
            # which the kitControl guide says differs only in its input type.
            n = int(float(props.get("numberValues", 10)))
            idx = int(round(float(values.get(_slot(comp, "select"), 1.0))))
            idx = min(max(idx, 1), n, 10)
            slot = _slot(comp, "in" + "ABCDEFGHIJ"[idx - 1])
            if kit_type == "kitControl:BooleanSelect":
                return bool(values.get(slot, False))
            return float(values.get(slot, 0.0))
        if kit_type == "kitControl:NumericDelay":
            return self._numeric_delay(comp, props, values, numeric_next, deferred)
        if kit_type == "kitControl:LoopPoint":
            return self._loop_point(comp, props, values, deferred)
        if kit_type == "kitControl:OneShot":
            # CDL edge(u): true for the one step where ``in`` rises. ``pre_in``
            # seeds pre(u) (CDL ``pre_u_start``).
            u = bool(values.get(_slot(comp, "in"), False))
            prev = bool(self.state.get(f"{comp}#in", props.get("pre_in", False)))
            deferred[f"{comp}#in"] = u
            if not props.get("timed"):
                return u and not prev
            # Timed pulse: out stays true for ``time`` (ms) after a rising in.
            fired = self.time if (u and not prev) else self.state.get(f"{comp}#fire")
            deferred[f"{comp}#fire"] = fired
            hold = _rel_seconds(props.get("time", 0))
            return fired is not None and self.time < fired + hold - _TIME_EPS
        if kit_type == "kitControl:BooleanDelay":
            return self._boolean_delay(comp, props, values, deferred)
        if kit_type == "kitControl:NumericLatch":
            # Hold the previous sample during settling. Rising-edge capture
            # happens once after the relaxer finishes (see evaluate).
            held = self.state.get(comp)
            if held is None:
                return float(props.get("out", props.get("defaultValue", 0.0)))
            return float(held)
        # A type with no model is a source only when its out is a constant or the
        # caller supplied it for this evaluate; a carried value is not enough.
        key = _slot(comp, "out")
        if key in values and (comp in self._supplied or key in self.constants):
            return values[key]
        raise NotImplementedError(f"Timed simulation does not implement {kit_type!r} ({comp})")

    def _numeric_delay(
        self,
        comp: str,
        props: dict[str, Any],
        values: dict[SlotKey, float | bool],
        numeric_next: dict[str, float],
        deferred: dict[str, Any],
    ) -> float:
        """kitControl NumericDelay as the guide describes it: a soft ramp.

        Every Update Time, ``out`` moves toward ``in`` by at most Max Step Size.
        An Update Time of zero or less passes nothing to ``out``. The guide does
        not give the default Update Time or the value of ``out`` before the
        first update, so a block without ``updateTime`` is refused and ``out``
        starts at 0 (or the ``out`` property).
        """
        if "updateTime" not in props:
            raise NotImplementedError(
                f"Timed simulation of 'kitControl:NumericDelay' ({comp}) needs updateTime: "
                "the kitControl guide does not give the stock default"
            )
        out = float(self.state.get(comp, _number(props.get("out"), 0.0)))
        update = _rel_seconds(props["updateTime"])
        if update <= 0:
            return out
        step = abs(_number(props.get("maxStepSize"), 0.0))
        last = float(self.state.get(f"{comp}#upd", self.t0))
        due = int(math.floor((self.time - last) / update + _TIME_EPS))
        if due > 0:
            u = float(values.get(_slot(comp, "in"), 0.0))
            for _ in range(due):
                out += max(-step, min(step, u - out))
            last += due * update
        numeric_next[comp] = out
        deferred[f"{comp}#upd"] = last
        return out

    def _loop_point(
        self,
        comp: str,
        props: dict[str, Any],
        values: dict[SlotKey, float | bool],
        deferred: dict[str, Any],
    ) -> float:
        """kitControl LoopPoint, PI only, from the kitControl guide.

        ``ES = PV - setpt``, ``out = KP * (ES + KI * ErrorSum)`` for Direct
        action and the negative for Reverse, ``KI`` in repeats per minute,
        ``out`` limited to Minimum and Maximum Output (stock 0 and 100). The
        guide says windup is prevented by limiting ErrorSum from those limits;
        here the integral part of ``out`` is held inside them, which matches
        the one owner station reading there is (a Direct loop held at its
        minimum responds at once when the error changes sign; see
        ``examples/station_checks/README.md`` section A). Reverse action and
        written limits were station-checked 2026-12-12.

        ErrorSum advances by the simulation step, not by Execute Time. A loop
        with a derivative constant or ``loopEnable`` false is refused: the
        guide does not give enough to model them. ``bias`` is not written by
        the builder, so it is ignored here.
        """
        kd = _number(props.get("derivativeConstant"), 0.0)
        enable = values.get(_slot(comp, "loopEnable"), props.get("loopEnable", True))
        if isinstance(enable, dict):
            enable = enable.get("value", True)
        unmodeled = (
            "a derivative constant" if kd else
            "loopEnable false (Disable Action)" if not enable else ""
        )
        if unmodeled:
            raise NotImplementedError(
                f"Timed simulation of 'kitControl:LoopPoint' ({comp}) does not model {unmodeled}"
            )
        kp = _number(props.get("proportionalConstant"), 0.0)
        ki = _number(props.get("integralConstant"), 0.0)
        lo = _number(props.get("minimumOutput"), 0.0)
        hi = _number(props.get("maximumOutput"), 100.0)
        action = props.get("loopAction", "direct")
        if isinstance(action, dict):
            action = action.get("value", "direct")
        sign = -1.0 if str(action).strip().lower() == "reverse" else 1.0
        pv = float(
            values.get(_slot(comp, "controlledVariable"), _number(props.get("controlledVariable"), 0.0))
        )
        sp = float(values.get(_slot(comp, "setpoint"), _number(props.get("setpoint"), 0.0)))
        es = pv - sp
        error_sum = float(self.state.get(f"{comp}#sum", 0.0))
        if abs(self.time - self.t0) > 1e-12:
            error_sum += es * max(self.last_dt, 0.0) / 60.0
        gain = sign * kp * ki
        if gain:
            a, b = lo / gain, hi / gain
            error_sum = max(min(a, b), min(max(a, b), error_sum))
        deferred[f"{comp}#sum"] = error_sum
        return max(lo, min(hi, sign * kp * (es + ki * error_sum)))


    def _boolean_delay(
        self,
        comp: str,
        props: dict[str, Any],
        values: dict[SlotKey, float | bool],
        deferred: dict[str, Any],
    ) -> bool:
        """kitControl BooleanDelay: ``in`` reaches ``out`` after On/Off Delay.

        Each delay counts from the last change of ``in``. ``pass_initial``
        starts with ``out = in``. The TrueDelay cold-start lowering does not
        set it; a start-up OneShot hold carries that case on the wire.
        """
        u = bool(values.get(_slot(comp, "in"), False))
        on = _rel_seconds(props.get("onDelay", 0))
        off = _rel_seconds(props.get("offDelay", 0))
        if f"{comp}#in" in self.state:
            prev = bool(self.state[f"{comp}#in"])
            changed_at = float(self.state[f"{comp}#chg"])
            prev_out = bool(self.state[f"{comp}#out"])
        elif props.get("pass_initial"):
            prev, changed_at, prev_out = u, float("-inf"), u
        else:
            prev, changed_at, prev_out = False, self.t0, False
        if u != prev:
            changed_at = self.time
        elapsed = self.time - changed_at
        if u:
            out = prev_out or elapsed >= on - _TIME_EPS
        else:
            out = prev_out and elapsed < off - _TIME_EPS
        deferred[f"{comp}#in"] = u
        deferred[f"{comp}#chg"] = changed_at
        deferred[f"{comp}#out"] = out
        return out

    @staticmethod
    def _strongly_connected_components(
        order: list[str], adj: dict[str, list[str]]
    ) -> dict[str, int]:
        """Tarjan SCC (iterative, deterministic in *order*)."""
        index_of: dict[str, int] = {}
        low: dict[str, int] = {}
        on_stack: set[str] = set()
        stack: list[str] = []
        comp_of: dict[str, int] = {}
        counter = 0
        n_comp = 0
        for root in order:
            if root in index_of:
                continue
            work: list[tuple[str, int]] = [(root, 0)]
            while work:
                node, i = work.pop()
                if i == 0:
                    index_of[node] = low[node] = counter
                    counter += 1
                    stack.append(node)
                    on_stack.add(node)
                succ = adj.get(node, [])
                recurse = False
                while i < len(succ):
                    w = succ[i]
                    i += 1
                    if w not in index_of:
                        work.append((node, i))
                        work.append((w, 0))
                        recurse = True
                        break
                    if w in on_stack:
                        low[node] = min(low[node], index_of[w])
                if recurse:
                    continue
                if low[node] == index_of[node]:
                    while True:
                        w = stack.pop()
                        on_stack.discard(w)
                        comp_of[w] = n_comp
                        if w == node:
                            break
                    n_comp += 1
                if work:
                    parent = work[-1][0]
                    low[parent] = min(low[parent], low[node])
        return comp_of

    def _evaluation_order(self, kit_blocks: dict[str, str]) -> list[str]:
        """Blocks in condensation-graph order: upstream SCCs before downstream ones.

        Within each SCC, members keep builder declaration order. Evaluating
        upstream blocks first means a downstream feedback loop does not latch
        a transient from inputs that have not been updated this step.
        """
        if self._order is not None and len(self._order) == len(kit_blocks):
            return self._order
        names = list(kit_blocks)
        adj: dict[str, list[str]] = {n: [] for n in names}
        self._out_links = {n: [] for n in names}
        for src, src_slot, tgt, tgt_slot in self.links:
            if src in self._out_links:
                self._out_links[src].append((src_slot, tgt, tgt_slot))
            if src in adj and tgt in adj:
                adj[src].append(tgt)
        comp_of = self._strongly_connected_components(names, adj)
        groups: dict[int, list[str]] = {}
        for name in names:
            groups.setdefault(comp_of[name], []).append(name)
        g_in = {g: 0 for g in groups}
        g_adj: dict[int, list[int]] = {g: [] for g in groups}
        for u in names:
            for v in adj.get(u, []):
                gu, gv = comp_of[u], comp_of[v]
                if gu == gv:
                    continue
                g_adj[gu].append(gv)
                g_in[gv] += 1
        first = {g: min(names.index(m) for m in members) for g, members in groups.items()}
        ready = sorted((g for g, d in g_in.items() if d == 0), key=first.get)
        seen: set[int] = set()
        order: list[str] = []
        while ready:
            g = ready.pop(0)
            if g in seen:
                continue
            seen.add(g)
            order.extend(groups[g])
            for gv in g_adj.get(g, ()):
                g_in[gv] -= 1
                if g_in[gv] == 0:
                    ready.append(gv)
            ready.sort(key=first.get)
        self._order = order
        return order

    def _propagate_all(self, values: dict[SlotKey, float | bool]) -> None:
        for src, src_slot, tgt, tgt_slot in self.links:
            src_key = _slot(src, src_slot)
            if src_key in values:
                values[_slot(tgt, tgt_slot)] = values[src_key]

    def _settle(
        self,
        values: dict[SlotKey, float | bool],
        kit_blocks: dict[str, str],
        numeric_next: dict[str, float],
        deferred: dict[str, Any],
        *,
        pinned: dict[str, float | bool] | None = None,
    ) -> None:
        """Relax combinational blocks; ``pinned`` outputs are held fixed."""
        pinned = pinned or {}
        order = self._evaluation_order(kit_blocks)
        for _ in range(max(1, len(kit_blocks) * 4)):
            before = dict(values)
            self._propagate_all(values)
            apply_writable_priorities(values, self.links, self.block_types)
            for comp in order:
                if comp in pinned:
                    out = pinned[comp]
                else:
                    out = self._eval_block(comp, kit_blocks[comp], values, numeric_next, deferred)
                values[_slot(comp, "out")] = out
                for src_slot, tgt, tgt_slot in self._out_links.get(comp, ()):
                    src_key = _slot(comp, src_slot)
                    if src_key in values:
                        values[_slot(tgt, tgt_slot)] = values[src_key]
            self._propagate_all(values)
            apply_writable_priorities(values, self.links, self.block_types)
            if slots_settled(before, values):
                break  # a full pass changed nothing: settled
        else:
            raise unsettled_error(before, values, self.links, "Timed simulation")

    def _capture_time_suppressions(
        self,
        values: dict[SlotKey, float | bool],
        deferred: dict[str, Any],
    ) -> None:
        """Advance each TimeSuppression block once after inputs have settled."""
        for comp, kit_type in self.block_types.items():
            if kit_type != "cdlSim:TimeSuppression":
                continue
            props = self.block_properties.get(comp, {})
            state = self.state.get(comp)
            if isinstance(state, TimeSuppressionState):
                state = replace(state)  # a copy: a failed evaluate leaves self.state alone
            else:
                state = state_from_props(props)
            t_set = float(
                values.get(_slot(comp, "inA"), values.get(_slot(comp, "TSet"), 0.0))
            )
            t_zon = float(
                values.get(_slot(comp, "inB"), values.get(_slot(comp, "TZon"), 0.0))
            )
            y = state.step(t_set, t_zon, self.time, self.last_dt)
            values[_slot(comp, "out")] = y
            values[_slot(comp, "yAftSup")] = y
            deferred[comp] = state

    def _capture_numeric_latches(
        self,
        values: dict[SlotKey, float | bool],
        numeric_next: dict[str, float],
        deferred: dict[str, Any],
    ) -> None:
        """Sample each NumericLatch input once after combinational settling."""
        for comp, kit_type in self.block_types.items():
            if kit_type != "kitControl:NumericLatch":
                continue
            props = self.block_properties.get(comp, {})
            clock = bool(values.get(_slot(comp, "clock"), False))
            clk_key = f"{comp}#clk"
            if clk_key in self.state:
                prev_clock = bool(self.state[clk_key])
            else:
                # Modelica ``when trigger`` does not fire at initialization even
                # when ``trigger`` starts true (CDL TriggeredSampler).
                prev_clock = clock if props.get("skip_initial_edge") else False
            held = self.state.get(comp)
            if held is None:
                y = float(props.get("out", props.get("defaultValue", 0.0)))
            else:
                y = float(held)
            if clock and not prev_clock:
                y = float(values.get(_slot(comp, "in"), y))
            values[_slot(comp, "out")] = y
            numeric_next[comp] = y
            deferred[f"{comp}#clk"] = clock


    def _capture_derivatives(
        self,
        values: dict[SlotKey, float | bool],
        deferred: dict[str, Any],
    ) -> None:
        """Advance each official Derivative once after inputs have settled."""
        for comp, kit_type in self.block_types.items():
            if kit_type != "cdlSim:Derivative":
                continue
            props = self.block_properties.get(comp, {})
            state = self.state.get(comp)
            if isinstance(state, DerivativeState):
                state = replace(state)  # a copy: a failed evaluate leaves self.state alone
            else:
                state = derivative_state_from_props(props)
            u = float(values.get(_slot(comp, "inA"), 0.0))
            k = float(values.get(_slot(comp, "inB"), props.get("k", 1.0)))
            t_const = float(values.get(_slot(comp, "inC"), props.get("T", 0.01)))
            y = state.step(u, k, t_const, self.last_dt)
            values[_slot(comp, "out")] = y
            deferred[comp] = state

def timed_graph_from_builder(builder) -> TimedSimulationGraph:
    block_types = {name: data["type"] for name, data in builder._components.items()}
    block_types.update(getattr(builder, "_sim_types", {}))
    block_properties = {
        name: dict(data.get("properties") or {}) for name, data in builder._components.items()
    }
    for name, props in getattr(builder, "_sim_properties", {}).items():
        merged = dict(block_properties.get(name, {}))
        merged.update(props)
        block_properties[name] = merged
    constants: dict[SlotKey, float | bool] = {}
    for name, data in builder._components.items():
        if data["type"] == "kitControl:NumericConst":
            props = data.get("properties", {})
            val = props.get("value", props.get("out", 0.0))
            constants[_slot(name, "out")] = float(val)
        if data["type"] == "kitControl:BooleanConst":
            props = data.get("properties", {})
            constants[_slot(name, "out")] = bool(props.get("value", False))
        if data["type"] == "control:NumericWritable":
            props = data.get("properties", {})
            constants[_slot(name, "out")] = float(props.get("defaultValue", 0.0))
        if data["type"] == "control:BooleanWritable":
            props = data.get("properties", {})
            constants[_slot(name, "out")] = bool(props.get("defaultValue", False))
    links = [
        (link["source_name"], link["source_slot"], link["target_name"], link["target_slot"])
        for link in builder._links
    ]
    return TimedSimulationGraph(
        block_types=block_types,
        block_properties=block_properties,
        links=links,
        constants=constants,
        output_aliases=dict(getattr(builder, "_cdl_output_alias", {})),
    )