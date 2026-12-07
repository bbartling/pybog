"""Time-stepped CDL offline simulator for LBNL validation replay."""

from __future__ import annotations

import json
import math
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from bog_builder.cdl.derivative import DerivativeState
from bog_builder.cdl.derivative import state_from_props as derivative_state_from_props
from bog_builder.cdl.psychrometrics import (
    dew_point_tdrybul_phi,
    specific_enthalpy_tdrybul_phi,
    wet_bulb_tdrybul_phi,
)
from bog_builder.cdl.simulator import apply_writable_priorities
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
        values: dict[SlotKey, float | bool] = dict(self.carried)
        values.update(self.constants)
        if external:
            for name, value in external.items():
                values[_slot(name, "out")] = value

        kit_blocks = dict(self.block_types)
        hysteresis_next: dict[str, bool] = {}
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
                    hysteresis_next,
                    numeric_next,
                    deferred,
                    pinned={**quiet, **seeds},
                )
        self._settle(values, kit_blocks, hysteresis_next, numeric_next, deferred)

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
            self._settle(
                values, kit_blocks, hysteresis_next, numeric_next, deferred, pinned=pinned
            )

        for comp, y in hysteresis_next.items():
            self.state[comp] = y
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
        hysteresis_next: dict[str, bool],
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
        if kit_type == "cdlSim:GreaterHysteresis":
            u1 = float(values.get(_slot(comp, "inA"), 0.0))
            u2 = float(values.get(_slot(comp, "inB"), 0.0))
            h = float(props.get("h", 0.0))
            prev = bool(self.state.get(comp, props.get("pre_y_start", False)))
            y = (not prev and u1 > u2) or (prev and u1 > u2 - h)
            hysteresis_next[comp] = y
            return y
        if kit_type == "cdlSim:LessHysteresis":
            u1 = float(values.get(_slot(comp, "inA"), 0.0))
            u2 = float(values.get(_slot(comp, "inB"), 0.0))
            h = float(props.get("h", 0.0))
            prev = bool(self.state.get(comp, props.get("pre_y_start", False)))
            y = (not prev and u1 < u2) or (prev and u1 < u2 + h)
            hysteresis_next[comp] = y
            return y
        if kit_type == "cdlSim:TimeTable":
            return time_table_value(props, self.time)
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
            return float(values.get(_slot(comp, "inA"), 1.0)) * float(
                values.get(_slot(comp, "inB"), 1.0)
            )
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
        if kit_type == "kitControl:And":
            return bool(values.get(_slot(comp, "inA"), False)) and bool(
                values.get(_slot(comp, "inB"), False)
            )
        if kit_type == "kitControl:Or":
            return bool(values.get(_slot(comp, "inA"), False)) or bool(
                values.get(_slot(comp, "inB"), False)
            )
        if kit_type == "kitControl:Xor":
            return bool(values.get(_slot(comp, "inA"), False)) ^ bool(
                values.get(_slot(comp, "inB"), False)
            )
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
        if kit_type == "cdlSim:Derivative":
            state = self.state.get(comp)
            y = float(state.y) if isinstance(state, DerivativeState) else 0.0
            return y
        if kit_type == "kitControl:Modulus":
            denom = float(values.get(_slot(comp, "inB"), 1.0))
            if denom == 0.0:
                return 0.0
            return float(values.get(_slot(comp, "inA"), 0.0)) % denom
        if kit_type == "kitControl:Average":
            return (
                float(values.get(_slot(comp, "inA"), 0.0))
                + float(values.get(_slot(comp, "inB"), 0.0))
            ) / 2.0
        if kit_type == "kitControl:Maximum":
            return max(
                float(values.get(_slot(comp, "inA"), 0.0)),
                float(values.get(_slot(comp, "inB"), 0.0)),
            )
        if kit_type == "kitControl:Minimum":
            return min(
                float(values.get(_slot(comp, "inA"), 0.0)),
                float(values.get(_slot(comp, "inB"), 0.0)),
            )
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
        if kit_type == "kitControl:NumericSelect":
            # select 1 = inA (the importer clamps the index to 1..nin first).
            n = int(float(props.get("numberValues", 10)))
            idx = int(round(float(values.get(_slot(comp, "select"), 1.0))))
            idx = min(max(idx, 1), n, 10)
            return float(values.get(_slot(comp, "in" + "ABCDEFGHIJ"[idx - 1]), 0.0))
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
        if _slot(comp, "out") in values:
            return values[_slot(comp, "out")]
        raise NotImplementedError(f"Timed simulation does not implement {kit_type!r} ({comp})")


    def _boolean_delay(
        self,
        comp: str,
        props: dict[str, Any],
        values: dict[SlotKey, float | bool],
        deferred: dict[str, Any],
    ) -> bool:
        """kitControl BooleanDelay: ``in`` reaches ``out`` after On/Off Delay.

        Each delay counts from the last change of ``in``. ``pass_initial``
        (CDL TrueDelay ``delayOnInit=false``) starts with ``out = in``.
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
        hysteresis_next: dict[str, bool],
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
                    out = self._eval_block(
                        comp, kit_blocks[comp], values, hysteresis_next, numeric_next, deferred
                    )
                values[_slot(comp, "out")] = out
                for src_slot, tgt, tgt_slot in self._out_links.get(comp, ()):
                    src_key = _slot(comp, src_slot)
                    if src_key in values:
                        values[_slot(tgt, tgt_slot)] = values[src_key]
            self._propagate_all(values)
            apply_writable_priorities(values, self.links, self.block_types)
            if values == before:
                break  # a full pass changed nothing: settled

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
            if not isinstance(state, TimeSuppressionState):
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
            if not isinstance(state, DerivativeState):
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