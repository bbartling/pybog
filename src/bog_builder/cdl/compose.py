"""Composite CDL blocks built from kitControl primitives."""

from __future__ import annotations

from typing import Any

from bog_builder import BogFolderBuilder

SECONDS_PER_MINUTE = 60.0


def install_gain(builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]) -> str:
    k = float(parameters.get("k", 1.0))
    const_id = f"{block_id}__k"
    builder.add_numeric_const(const_id, value=k)
    builder.add_multiply(block_id)
    builder.add_link(const_id, "out", block_id, "inB")
    return block_id


def install_limiter(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    u_min = float(parameters.get("uMin", parameters.get("yMin", 0.0)))
    u_max = float(parameters.get("uMax", parameters.get("yMax", 1.0)))
    c_min = f"{block_id}__uMin"
    c_max = f"{block_id}__uMax"
    max_id = f"{block_id}__max"
    min_id = f"{block_id}__min"
    builder.add_numeric_const(c_min, value=u_min)
    builder.add_numeric_const(c_max, value=u_max)
    builder.add_maximum(max_id)
    builder.add_minimum(min_id)
    builder.add_link(c_min, "out", max_id, "inB")
    builder.add_link(max_id, "out", min_id, "inA")
    builder.add_link(c_max, "out", min_id, "inB")
    return min_id


def install_extractor(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    """CDL ``Routing.RealExtractor``/``IntegerExtractor``: ``y = u[index]``.

    CDL takes the element with the nearest valid index when ``index`` is out of
    range, so the index is clamped to ``1..nin`` (Maximum/Minimum) before the
    NumericSelect ``select`` slot (1 selects ``inA``).
    """
    nin = int(parameters.get("nin", 1))
    if not 1 <= nin <= len(NUMERIC_SELECT_INPUTS):
        raise ValueError(
            f"{block_id}: nin={nin} needs more than the "
            f"{len(NUMERIC_SELECT_INPUTS)} inputs of a NumericSelect"
        )
    clamp = install_limiter(builder, f"{block_id}__index", {"uMin": 1.0, "uMax": float(nin)})
    builder.add_numeric_select(block_id)
    builder.add_link(clamp, "out", block_id, "select")
    return block_id


def install_boolean_extractor(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    """CDL ``Routing.BooleanExtractor``: ``y = u[index]`` with ``index`` clamped to ``1..nin``.

    Same index clamp as :func:`install_extractor`, then a BooleanSelect. The
    kitControl guide says the select components differ only in the type of
    their inputs; that ``select`` 1 picks ``inA`` on a BooleanSelect has not
    been checked on a station (export policy marks the block undemonstrated).
    """
    nin = int(parameters.get("nin", 1))
    if not 1 <= nin <= len(NUMERIC_SELECT_INPUTS):
        raise ValueError(
            f"{block_id}: nin={nin} needs more than the "
            f"{len(NUMERIC_SELECT_INPUTS)} inputs of a BooleanSelect"
        )
    clamp = install_limiter(builder, f"{block_id}__index", {"uMin": 1.0, "uMax": float(nin)})
    builder.add_boolean_select(block_id)
    builder.add_link(clamp, "out", block_id, "select")
    return block_id


#: NumericSelect value inputs in select order (select 1 = inA).
NUMERIC_SELECT_INPUTS = tuple(f"in{c}" for c in "ABCDEFGHIJ")


def install_line_reset(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    props = {
        "inputLowLimit": float(parameters.get("x1", 0.0)),
        "inputHighLimit": float(parameters.get("x2", 1.0)),
        "outputLowLimit": float(parameters.get("f1", 0.0)),
        "outputHighLimit": float(parameters.get("f2", 1.0)),
    }
    builder.add_reset(block_id, properties=props)
    return block_id


def loop_point_properties(parameters: dict[str, Any]) -> dict[str, Any]:
    """LoopPoint properties for the parameters of a CDL PID.

    The CDL controller is ``y = k/r * (e + 1/Ti * integral(e))`` limited to
    ``[yMin, yMax]``, with ``Ti`` in seconds and ``e = u_s - u_m`` when
    ``reverseActing`` (the default), ``u_m - u_s`` otherwise. The kitControl
    guide gives LoopPoint as ``KP * (ES + KI * ErrorSum)`` with ``ES = PV - setpt``
    for direct action, negated for reverse, and ``KI`` in repeats per minute.

    - ``proportionalConstant = k / r``: output units per unit of error, with no
      percent-of-span scaling.
    - ``integralConstant = 60 / Ti``: ``KP`` already multiplies the integral
      term, so ``k`` is not in it, and a minute is 60 s.
    - ``loopAction``: ``reverseActing=true`` is LoopPoint Reverse (the output
      rises as the measurement falls below the set point), ``false`` is Direct.
    - ``minimumOutput = yMin`` and ``maximumOutput = yMax`` unscaled, so ``out``
      stays in the units the CDL blocks downstream expect (0 to 1 by default)
      instead of LoopPoint's stock 0 to 100.

    A document only carries the parameters that differ from the class
    defaults, so a missing parameter means the CDL default (``k = 1``,
    ``Ti = 0.5``, ``r = 1``, ``yMin = 0``, ``yMax = 1``, ``reverseActing = true``).
    """
    k = float(parameters.get("k", 1.0))
    ti = float(parameters.get("Ti", 0.5))
    r = float(parameters.get("r", 1.0))
    y_min = float(parameters.get("yMin", 0.0))
    y_max = float(parameters.get("yMax", 1.0))
    ctype = str(parameters.get("controllerType", "PI")).rsplit(".", 1)[-1] or "PI"
    if not r > 0:
        raise ValueError(f"PID r ({r}) must be > 0")
    if not y_max > y_min:
        raise ValueError(f"PID yMax ({y_max}) must be > yMin ({y_min})")
    if ctype in ("PI", "PID") and not ti > 0:
        raise ValueError(
            f"PID Ti ({ti}) must be > 0 for controllerType={ctype} "
            "(integralConstant = 60/Ti)"
        )
    reverse = truthy_param(parameters.get("reverseActing", True))
    props: dict[str, Any] = {
        "proportionalConstant": k / r,
        "loopAction": "reverse" if reverse else "direct",
        "minimumOutput": y_min,
        "maximumOutput": y_max,
    }
    if ti > 0:
        props["integralConstant"] = SECONDS_PER_MINUTE / ti
    return props


def install_pid_loop(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    """CDL PID as a stock LoopPoint; see :func:`loop_point_properties`."""
    builder.add_loop_point(block_id, properties=loop_point_properties(parameters))
    return block_id


def install_lim_pid(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    """PID followed by output limiter (CDL LimPID-style)."""
    pid_id = f"{block_id}__pid"
    install_pid_loop(builder, pid_id, parameters)
    lim_out = install_limiter(builder, block_id, parameters)
    builder.add_link(pid_id, "out", f"{block_id}__max", "inA")
    return lim_out


def install_boolean_to_real(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    y_false = float(parameters.get("realFalse", 0.0))
    y_true = float(parameters.get("realTrue", 1.0))
    builder.add_numeric_const(f"{block_id}__false", value=y_false)
    builder.add_numeric_const(f"{block_id}__true", value=y_true)
    builder.add_numeric_switch(block_id)
    builder.add_link(f"{block_id}__true", "out", block_id, "inTrue")
    builder.add_link(f"{block_id}__false", "out", block_id, "inFalse")
    return block_id


def install_real_to_boolean(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    threshold = float(parameters.get("threshold", 0.5))
    builder.add_numeric_const(f"{block_id}__thr", value=threshold)
    builder.add_greater_than(block_id)
    builder.add_link(f"{block_id}__thr", "out", block_id, "inB")
    return block_id


def install_hysteresis(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    """CDL ``Reals.Hysteresis`` as a stock set/hold feedback loop.

    ``y = (u > uHigh) or (pre(y) and u >= uLow)``, which equals the CDL
    ``not pre(y) and u > uHigh or pre(y) and u >= uLow`` because
    ``uHigh > uLow``::

        __gt   = GreaterThan(u, uHigh)        set path
        __ge_lo = Not(LessThan(u, uLow))      reset path (false below uLow)
        __hold = And(y, __ge_lo)              keeps y inside the deadband
        y = __set = Or(__gt, __hold)

    The loop's memory is the ``out`` of ``__set``/``__hold``. A station starts
    those at false, so only ``pre_y_start=false`` is carried by the archive;
    ``pre_y_start`` is recorded as the offline seed ``pre_out`` and the export
    policy flags a ``true`` value.
    """
    u_low = float(parameters.get("uLow", 0.0))
    u_high = float(parameters.get("uHigh", 1.0))
    if not u_high > u_low:
        raise ValueError(f"Hysteresis {block_id!r}: uHigh ({u_high}) must be > uLow ({u_low})")
    builder.add_numeric_const(f"{block_id}__lo", value=u_low)
    builder.add_numeric_const(f"{block_id}__hi", value=u_high)
    builder.add_greater_than(f"{block_id}__gt")
    builder.add_less_than(f"{block_id}__lt")
    builder.add_not(f"{block_id}__ge_lo")
    builder.add_and(f"{block_id}__hold")
    builder.add_or(f"{block_id}__set")
    builder.add_link(f"{block_id}__hi", "out", f"{block_id}__gt", "inB")
    builder.add_link(f"{block_id}__lo", "out", f"{block_id}__lt", "inB")
    builder.add_link(f"{block_id}__lt", "out", f"{block_id}__ge_lo", "in")
    builder.add_link(f"{block_id}__gt", "out", f"{block_id}__set", "inA")
    builder.add_link(f"{block_id}__hold", "out", f"{block_id}__set", "inB")
    builder.add_link(f"{block_id}__set", "out", f"{block_id}__hold", "inA")
    builder.add_link(f"{block_id}__ge_lo", "out", f"{block_id}__hold", "inB")
    builder._sim_properties[f"{block_id}__set"] = {
        "pre_out": truthy_param(parameters.get("pre_y_start", False))
    }
    return f"{block_id}__set"


def _ms(seconds: Any) -> int:
    """Seconds as the integer milliseconds a ``b:RelTime`` slot stores."""
    value = float(seconds)
    if value < 0:
        raise ValueError(f"time must not be negative, got {value}")
    return int(round(value * 1000.0))


def true_delay_ms(parameters: dict[str, Any]) -> int:
    """Integer On Delay for TrueDelay, or raise when Niagara cannot represent it.

    ``b:RelTime`` stores whole milliseconds. A positive ``delayTime`` that rounds
    to 0 ms cannot be exported exactly.
    """
    delay_s = float(parameters.get("delayTime", 0.0))
    delay = _ms(delay_s)
    if delay_s > 0 and delay < 1:
        raise ValueError(
            f"TrueDelay delayTime={delay_s} s is below Niagara RelTime resolution "
            "(1 ms); exact On Delay cannot be represented"
        )
    return delay


def true_delay_uses_coldstart(parameters: dict[str, Any]) -> bool:
    """Whether ``delayOnInit=false`` needs the start-up OneShot hold."""
    return not truthy_param(parameters.get("delayOnInit", False)) and true_delay_ms(
        parameters
    ) > 0


def install_true_delay(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    """CDL ``Logical.TrueDelay``.

    ``delayOnInit=true`` is a stock BooleanDelay (``On Delay = delayTime``,
    ``Off Delay = 0``): a true input at start is delayed, a later rise waits
    ``delayTime``, and a fall passes at once.

    ``delayOnInit=false`` (the CDL default) with a positive delay uses the
    cold-start bypass station-checked 2026-12-13
    (``wb-punchlist-w-truedelay-coldstart``). Stock BooleanDelay alone delays a
    true-at-enable input. The bypass ORs that delay with a hold armed by a
    station-start OneShot, so ``u`` true at enable passes immediately and a
    later rise still waits. A zero delay needs no bypass. The same millisecond
    decision drives both the installer and the importer port map.
    """
    delay = true_delay_ms(parameters)
    if true_delay_uses_coldstart(parameters):
        return _install_true_delay_coldstart(builder, block_id, delay)
    builder.add_boolean_delay(block_id, on_delay=delay, off_delay=0)
    return block_id


def _install_true_delay_coldstart(
    builder: BogFolderBuilder, block_id: str, delay_ms: int
) -> str:
    """``y = Or(BooleanDelay(u), init_hold)`` with a one-scan start-up sample.

    CDL ``delayOnInit=false`` passes only the value present at initialization.
    ``init_hold = Or(And(OneShot(true), u), And(init_hold, u))`` with a **1 ms**
    OneShot so the set window is one execution cycle: ``u`` true at enable
    arms the hold; a rise after that window still waits On Delay. A long
    OneShot would let a late rise during the pulse skip the delay.
    """
    const = f"{block_id}__start"
    shot = f"{block_id}__shot"
    set_init = f"{block_id}__setInit"
    hold_and = f"{block_id}__holdAnd"
    hold = f"{block_id}__hold"
    delayed = f"{block_id}__td"
    out = f"{block_id}__y"
    builder.add_boolean_const(const, value=True)
    # 1 ms: arm only at enable. Default OneShot duration would keep ``set_init``
    # live and let a later rise of ``u`` bypass On Delay (Codex review).
    builder.add_one_shot(shot, properties={"time": 1})
    builder.add_and(set_init)
    builder.add_and(hold_and)
    builder.add_or(hold)
    builder.add_boolean_delay(delayed, on_delay=delay_ms, off_delay=0)
    builder.add_or(out)
    builder.add_link(const, "out", shot, "in")
    builder.add_link(shot, "out", set_init, "inA")
    builder.add_link(set_init, "out", hold, "inA")
    builder.add_link(hold, "out", hold_and, "inA")
    builder.add_link(hold_and, "out", hold, "inB")
    builder.add_link(delayed, "out", out, "inA")
    builder.add_link(hold, "out", out, "inB")
    # Stock ``time`` is on the block; mark it timed so offline matches RelTime.
    builder._sim_properties[shot] = {"timed": True}
    return out


def install_timer_passed(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    """CDL ``Logical.Timer`` ``passed`` output as a stock BooleanDelay.

    ``passed`` turns true once ``u`` has been true for ``t`` seconds (counted
    from the start when ``u`` starts true) and false as soon as ``u`` falls:
    BooleanDelay with ``On Delay = t`` and ``Off Delay = 0``. Sequences that
    also need the elapsed-time output ``y`` use :func:`install_timer` instead.
    """
    builder.add_boolean_delay(block_id, on_delay=_ms(parameters.get("t", 0.0)), off_delay=0)
    return block_id


def install_timer(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    """CDL ``Logical.Timer`` offline ``cdlSim:Timer`` (``y`` + ``passed``)."""
    builder.add_cdl_timer(block_id, t=float(parameters.get("t", 0.0)))
    return block_id


def install_true_false_hold(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    """CDL ``Logical.TrueFalseHold`` from stock OneShot, Not, And and Or blocks.

    CDL holds ``y`` for ``trueHoldDuration`` after it turns true and for
    ``falseHoldDuration`` after it turns false, otherwise ``y = u``::

        __truHol = OneShot(y, time=trueHoldDuration)        true-hold window
        __falHol = OneShot(Not(y), time=falseHoldDuration)  false-hold window
        __pass   = And(u, Not(__falHol))
        y = block_id = Or(__truHol, __pass)

    Only one window can be open at a time (each starts on an edge of ``y``), so
    ``y`` keeps its value while a window is open and follows ``u`` otherwise.
    CDL starts the matching window at time zero (``pre(y) = u``); a OneShot
    fires on a false-to-true change of ``in``, and whether a station start
    counts as one has not been demonstrated, so the export policy flags it.
    """
    t_true = float(parameters.get("trueHoldDuration", 0.0))
    t_false = float(parameters.get("falseHoldDuration", t_true))
    tru, fal = f"{block_id}__truHol", f"{block_id}__falHol"
    builder.add_one_shot(tru, properties={"time": _ms(t_true)})
    builder.add_not(f"{block_id}__notY")
    builder.add_one_shot(fal, properties={"time": _ms(t_false)})
    builder.add_not(f"{block_id}__notFalHol")
    builder.add_and(f"{block_id}__pass")
    builder.add_or(block_id)
    builder.add_link(block_id, "out", tru, "in")
    builder.add_link(block_id, "out", f"{block_id}__notY", "in")
    builder.add_link(f"{block_id}__notY", "out", fal, "in")
    builder.add_link(fal, "out", f"{block_id}__notFalHol", "in")
    builder.add_link(f"{block_id}__notFalHol", "out", f"{block_id}__pass", "inB")
    builder.add_link(tru, "out", block_id, "inA")
    builder.add_link(f"{block_id}__pass", "out", block_id, "inB")
    for name in (tru, fal):
        builder._sim_properties[name] = {"timed": True}
    return block_id


def install_latch(builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]) -> str:
    """CDL ``Logical.Latch`` as a stock set/clear feedback loop.

    CDL (v14) sets ``y = not clr and u`` at start and again whenever ``u`` or
    ``clr`` rises, and holds ``y`` otherwise. That is
    ``y = not clr and (rising(u) or pre(y))``::

        __edge    = OneShot(u)                           rising edge of u
        __clrRise = OneShot(clr)
        __arm     = And(And(__clrRise, u), clr)          only while clr is true and u is high
        __sticky  = Or(__arm, And(__sticky, u))          hold until u falls after such a clr pulse
        __blkSet  = And(__edge, clr)                     edge overlapped clr high
        __blk     = Or(__blkSet, And(__blk, __edge))     for the rest of this u OneShot pulse
        __setReq  = And(__edge, Not(__sticky), Not(__blk))
        __notClr  = Not(clr)
        __hold    = Or(__setReq, y)
        y = block_id = And(__notClr, __hold)

    ``__arm`` is true only when ``clr``, ``u``, and a ``clr`` edge coincide, and
    ``__sticky`` stays true until ``u`` falls. ``__blk`` marks a ``u`` OneShot
    pulse that saw ``clr`` high and blocks ``__setReq`` until that pulse ends, so
    ``y`` cannot rise when ``clr`` falls on the tail of an old ``u`` edge. Offline
    the edge detectors are one-step pulses (CDL ``edge()``).
    """
    edge = f"{block_id}__edge"
    clr_rise = f"{block_id}__clrRise"
    arm_u = f"{block_id}__armU"
    arm = f"{block_id}__arm"
    sticky_hold = f"{block_id}__stickyHold"
    sticky = f"{block_id}__sticky"
    blk_set = f"{block_id}__blkSet"
    blk_hold = f"{block_id}__blkHold"
    blk = f"{block_id}__blk"
    set_req = f"{block_id}__setReq"
    not_sticky = f"{block_id}__notSticky"
    not_blk = f"{block_id}__notBlk"
    gate_sticky = f"{block_id}__gateSticky"
    builder.add_cdl_edge(edge, pre_u_start=False)
    builder.add_cdl_edge(clr_rise, pre_u_start=False)
    builder.add_and(arm_u)
    builder.add_and(arm)
    builder.add_and(sticky_hold)
    builder.add_or(sticky)
    builder.add_and(blk_set)
    builder.add_and(blk_hold)
    builder.add_or(blk)
    builder.add_not(not_sticky)
    builder.add_not(not_blk)
    builder.add_and(gate_sticky)
    builder.add_and(set_req)
    builder.add_not(f"{block_id}__notClr")
    builder.add_or(f"{block_id}__hold")
    builder.add_and(block_id)
    builder.add_link(clr_rise, "out", arm_u, "inA")
    builder.add_link(arm_u, "out", arm, "inA")
    builder.add_link(arm, "out", sticky, "inA")
    builder.add_link(sticky, "out", sticky_hold, "inA")
    builder.add_link(sticky_hold, "out", sticky, "inB")
    builder.add_link(edge, "out", blk_set, "inA")
    builder.add_link(blk_set, "out", blk, "inA")
    builder.add_link(blk, "out", blk_hold, "inA")
    builder.add_link(edge, "out", blk_hold, "inB")
    builder.add_link(blk_hold, "out", blk, "inB")
    builder.add_link(edge, "out", set_req, "inA")
    builder.add_link(sticky, "out", not_sticky, "in")
    builder.add_link(not_sticky, "out", gate_sticky, "inA")
    builder.add_link(blk, "out", not_blk, "in")
    builder.add_link(not_blk, "out", gate_sticky, "inB")
    builder.add_link(gate_sticky, "out", set_req, "inB")
    builder.add_link(set_req, "out", f"{block_id}__hold", "inA")
    builder.add_link(block_id, "out", f"{block_id}__hold", "inB")
    builder.add_link(f"{block_id}__notClr", "out", block_id, "inA")
    builder.add_link(f"{block_id}__hold", "out", block_id, "inB")
    return block_id


_TRUE_TEXT = frozenset({"true", "1", "yes"})
_FALSE_TEXT = frozenset({"false", "0", "no"})


def truthy_param(raw: Any) -> bool:
    """A Boolean parameter, which a document may carry as ``true``/``false`` text.

    Text that is not a Boolean literal is an unresolved reference or an
    expression, and is refused instead of being read as ``False``.
    """
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, int | float) and raw in (0, 1):
        return bool(raw)
    if isinstance(raw, str):
        text = raw.strip().lower()
        if text in _TRUE_TEXT:
            return True
        if text in _FALSE_TEXT:
            return False
    raise ValueError(f"not a Boolean value: {raw!r} (expected true or false)")


def _pre_u_start(parameters: dict[str, Any]) -> bool:
    return truthy_param(parameters.get("pre_u_start", False))


def install_edge(builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]) -> str:
    builder.add_cdl_edge(block_id, pre_u_start=_pre_u_start(parameters))
    return block_id


def install_change(builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]) -> str:
    """Logical.Change: rising OneShot(u) OR rising OneShot(not u)."""
    pre = _pre_u_start(parameters)
    builder.add_cdl_edge(f"{block_id}__r", pre_u_start=pre)
    builder.add_not(f"{block_id}__n")
    builder.add_cdl_edge(f"{block_id}__f", pre_u_start=not pre)
    builder.add_or(block_id)
    builder.add_link(f"{block_id}__n", "out", f"{block_id}__f", "in")
    builder.add_link(f"{block_id}__r", "out", block_id, "inA")
    builder.add_link(f"{block_id}__f", "out", block_id, "inB")
    return block_id


def install_triggered_sampler(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    builder.add_cdl_triggered_sampler(
        block_id, y_start=float(parameters.get("y_start", 0.0))
    )
    return block_id


def install_sampler(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    """CDL ``Discrete.Sampler`` / ``ZeroOrderHold`` as SampleTrigger + NumericLatch.

    Stock archive: MultiVibrator → OneShot clocking a NumericLatch (same shape as
    rewriting Sampler to TriggeredSampler driven by SampleTrigger; see #88).
    Offline replay uses ``cdlSim:SampleTrigger`` timing. Unlike TriggeredSampler,
    CDL Sampler samples at initialization, so ``skip_initial_edge`` is false.
    """
    period = float(parameters.get("samplePeriod", 0.1))
    if period <= 0:
        raise ValueError(f"{block_id}: samplePeriod must be positive, got {period}")
    shift = float(parameters.get("shift", 0.0))
    y_start = float(parameters.get("y_start", 0.0))
    trig = f"{block_id}__trig"
    builder.add_cdl_sample_trigger(trig, period=period, shift=shift)
    builder.add_numeric_latch(block_id)
    builder._sim_properties[block_id] = {
        "out": y_start,
        "skip_initial_edge": False,
    }
    builder.add_link(trig, "out", block_id, "clock")
    return block_id


def install_limit_slew_rate(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    """LimitSlewRate as stock kitControl:NumericDelay plus offline CDL semantics."""
    raise_rate = float(parameters.get("raisingSlewRate", 0.1))
    fall_rate = parameters.get("fallingSlewRate")
    td = parameters.get("Td")
    builder.add_cdl_limit_slew_rate(
        block_id,
        raising_slew_rate=raise_rate,
        falling_slew_rate=float(fall_rate) if fall_rate is not None else None,
        td=float(td) if td is not None else None,
        enable=truthy_param(parameters.get("enable", True)),
    )
    return block_id


def install_ramp(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    """CDL ``Reals.Ramp``: ``y`` follows ``u`` at a limited rate while ``active``, else ``y = u``.

    ``{block_id}__lim`` is a NumericDelay that moves toward ``u`` by at most
    ``raisingSlewRate`` every second (Update Time 1 s); ``block_id`` is a
    NumericSwitch that passes it while ``active`` is true and ``u`` otherwise.
    The delay is not restarted from ``u`` when ``active`` rises, and
    ``fallingSlewRate`` and ``Td`` are not written (export policy marks the
    block undemonstrated).
    """
    step = abs(float(parameters.get("step", parameters.get("raisingSlewRate", 0.01))))
    lim = f"{block_id}__lim"
    builder.add_numeric_delay(lim, update_time="1000", max_step_size=step)
    builder.add_numeric_switch(block_id)
    builder.add_link(lim, "out", block_id, "inTrue")
    return block_id


def install_trim_and_respond(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    """G36-style trim/respond accumulator (approximate, one-shot trim per pulse)."""
    sp_trim = float(parameters.get("SPtrim", parameters.get("trim", -0.02)))
    sp_res = float(parameters.get("SPres", parameters.get("res", 0.04)))
    sp_res_max = float(parameters.get("SPResMax", parameters.get("resMax", 0.08)))
    ignore = float(parameters.get("ignore", parameters.get("Ignore", 1.0)))
    sp_min = float(parameters.get("SPmin", parameters.get("yMin", 0.4)))
    sp_max = float(parameters.get("SPmax", parameters.get("yMax", 1.25)))

    builder.add_numeric_const(f"{block_id}__trim", value=sp_trim)
    builder.add_numeric_const(f"{block_id}__pres", value=sp_res)
    builder.add_numeric_const(f"{block_id}__res_max", value=sp_res_max)
    builder.add_numeric_const(f"{block_id}__ign", value=ignore)
    builder.add_numeric_const(f"{block_id}__spmin", value=sp_min)
    builder.add_numeric_const(f"{block_id}__spmax", value=sp_max)

    builder.add_greater_than(f"{block_id}__is_resp")
    builder.add_subtract(f"{block_id}__excess")
    builder.add_multiply(f"{block_id}__prop")
    builder.add_minimum(f"{block_id}__cap")
    builder.add_numeric_switch(f"{block_id}__adj")

    builder.add_numeric_latch(f"{block_id}__state")
    builder.add_add(f"{block_id}__add")
    builder.add_minimum(f"{block_id}__hi")
    builder.add_maximum(f"{block_id}__out")

    builder.add_link(f"{block_id}__ign", "out", f"{block_id}__is_resp", "inB")
    builder.add_link(f"{block_id}__ign", "out", f"{block_id}__excess", "inB")
    builder.add_link(f"{block_id}__excess", "out", f"{block_id}__prop", "inA")
    builder.add_link(f"{block_id}__pres", "out", f"{block_id}__prop", "inB")
    builder.add_link(f"{block_id}__prop", "out", f"{block_id}__cap", "inA")
    builder.add_link(f"{block_id}__res_max", "out", f"{block_id}__cap", "inB")
    builder.add_link(f"{block_id}__is_resp", "out", f"{block_id}__adj", "inSwitch")
    builder.add_link(f"{block_id}__cap", "out", f"{block_id}__adj", "inTrue")
    builder.add_link(f"{block_id}__trim", "out", f"{block_id}__adj", "inFalse")
    builder.add_link(f"{block_id}__state", "out", f"{block_id}__add", "inA")
    builder.add_link(f"{block_id}__adj", "out", f"{block_id}__add", "inB")
    builder.add_link(f"{block_id}__add", "out", f"{block_id}__hi", "inA")
    builder.add_link(f"{block_id}__spmax", "out", f"{block_id}__hi", "inB")
    builder.add_link(f"{block_id}__hi", "out", f"{block_id}__out", "inA")
    builder.add_link(f"{block_id}__spmin", "out", f"{block_id}__out", "inB")
    builder.add_link(f"{block_id}__out", "out", f"{block_id}__state", "in")
    return f"{block_id}__out"


def install_nand(builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]) -> str:
    del parameters
    builder.add_and(f"{block_id}__and")
    builder.add_not(block_id)
    builder.add_link(f"{block_id}__and", "out", block_id, "in")
    return block_id


def install_nor(builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]) -> str:
    del parameters
    builder.add_or(f"{block_id}__or")
    builder.add_not(block_id)
    builder.add_link(f"{block_id}__or", "out", block_id, "in")
    return block_id


def install_falling_edge(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    builder.add_not(f"{block_id}__n")
    builder.add_cdl_edge(block_id, pre_u_start=not _pre_u_start(parameters))
    builder.add_link(f"{block_id}__n", "out", block_id, "in")
    return block_id


def install_integer_to_real(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    return install_gain(builder, block_id, {**parameters, "k": float(parameters.get("k", 1.0))})


def install_integrator_with_reset(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    k = float(parameters.get("k", 1.0))
    y_start = float(parameters.get("y_start", parameters.get("yStart", 0.0)))
    builder.add_cdl_integrator_with_reset(block_id, k=k, y_start=y_start)
    return block_id


def install_sample_trigger(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    builder.add_cdl_sample_trigger(
        block_id,
        period=float(parameters.get("period", 1.0)),
        shift=float(parameters.get("shift", 0.0)),
    )
    return block_id


def install_multi_and(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    nin = int(parameters.get("nin", 1))
    if nin <= 0:
        builder.add_boolean_const(block_id, value=False)
        return block_id
    if nin == 1:
        builder.add_and(f"{block_id}__pas")
        return f"{block_id}__pas"
    for i in range(nin - 1):
        builder.add_and(f"{block_id}__and{i}")
        if i > 0:
            builder.add_link(f"{block_id}__and{i - 1}", "out", f"{block_id}__and{i}", "inA")
    return f"{block_id}__and{nin - 2}"


def install_multi_or(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    nin = int(parameters.get("nin", 0))
    if nin <= 0:
        builder.add_boolean_const(block_id, value=False)
        return block_id
    if nin == 1:
        builder.add_or(f"{block_id}__pas")
        return f"{block_id}__pas"
    for i in range(nin - 1):
        builder.add_or(f"{block_id}__or{i}")
        if i > 0:
            builder.add_link(f"{block_id}__or{i - 1}", "out", f"{block_id}__or{i}", "inA")
    return f"{block_id}__or{nin - 2}"


def install_derivative(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    builder.add_cdl_derivative(
        block_id,
        y_start=float(parameters.get("y_start", 0.0)),
        k=float(parameters.get("k", 1.0)),
    )
    return block_id


def install_civil_time(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    builder.add_cdl_civil_time(block_id)
    return block_id


def install_ramp_source(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    builder.add_cdl_ramp_source(
        block_id,
        height=float(parameters.get("height", 1.0)),
        duration=float(parameters.get("duration", 1.0)),
        offset=float(parameters.get("offset", 0.0)),
        start_time=float(parameters.get("startTime", 0.0)),
    )
    return block_id


def install_sin_source(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    builder.add_cdl_sin_source(
        block_id,
        amplitude=float(parameters.get("amplitude", 1.0)),
        freq_hz=float(parameters.get("freqHz", 1.0)),
        phase=float(parameters.get("phase", 0.0)),
        offset=float(parameters.get("offset", 0.0)),
        start_time=float(parameters.get("startTime", 0.0)),
    )
    return block_id


def install_pulse_source(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    builder.add_cdl_pulse_source(
        block_id,
        width=float(parameters.get("width", 0.5)),
        period=float(parameters.get("period", 1.0)),
        shift=float(parameters.get("shift", 0.0)),
    )
    return block_id


def install_numeric_pulse_source(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    """CDL ``Reals.Sources.Pulse`` / ``Integers.Sources.Pulse`` offline."""
    builder.add_cdl_numeric_pulse_source(
        block_id,
        amplitude=float(parameters.get("amplitude", 1.0)),
        width=float(parameters.get("width", 0.5)),
        period=float(parameters.get("period", 1.0)),
        shift=float(parameters.get("shift", 0.0)),
        offset=float(parameters.get("offset", 0.0)),
    )
    return block_id


def install_integer_change(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    """CDL ``Integers.Change``: offline ``cdlSim:IntegerChange`` (y / up / down)."""
    builder.add_cdl_integer_change(
        block_id,
        pre_u_start=int(round(float(parameters.get("pre_u_start", 0)))),
    )
    return block_id


def install_moving_average(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    """CDL ``Reals.MovingAverage``: offline ``cdlSim:MovingAverage``."""
    builder.add_cdl_moving_average(
        block_id,
        delta=float(parameters.get("delta", 0.0)),
    )
    return block_id


def install_timer_accumulating(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    """CDL ``Logical.TimerAccumulating``: offline ``cdlSim:TimerAccumulating``."""
    builder.add_cdl_timer_accumulating(
        block_id,
        t=float(parameters.get("t", 0.0)),
    )
    return block_id


def install_on_counter(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    """CDL ``Integers.OnCounter``: offline ``cdlSim:OnCounter``."""
    builder.add_cdl_on_counter(
        block_id,
        y_start=int(round(float(parameters.get("y_start", 0)))),
    )
    return block_id


def install_toggle(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    """CDL ``Logical.Toggle``: offline ``cdlSim:Toggle``."""
    del parameters  # no parameters
    builder.add_cdl_toggle(block_id)
    return block_id


def install_stage(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    """CDL ``Integers.Stage``: offline ``cdlSim:Stage``."""
    n = int(round(float(parameters.get("n", 1))))
    if n < 1:
        raise ValueError(f"{block_id}: Integers.Stage needs n >= 1, got {n}")
    h_default = 0.02 / n
    builder.add_cdl_stage(
        block_id,
        n=n,
        hold_duration=float(parameters.get("holdDuration", 0.0)),
        h=float(parameters.get("h", h_default)),
        pre_y_start=int(round(float(parameters.get("pre_y_start", 0)))),
    )
    return block_id


def install_sun_rise_set(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    """CDL ``Utilities.SunRiseSet``: offline ``cdlSim:SunRiseSet``."""
    builder.add_cdl_sun_rise_set(
        block_id,
        lat=float(parameters.get("lat", 0.0)),
        lon=float(parameters.get("lon", 0.0)),
        tim_zon=float(parameters.get("timZon", 0.0)),
    )
    return block_id


def install_sort(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    """CDL ``Reals.Sort``: offline ``cdlSim:Sort`` (nin ≤ 10)."""
    nin = int(round(float(parameters.get("nin", 1))))
    if not 1 <= nin <= len(NUMERIC_SELECT_INPUTS):
        raise ValueError(
            f"{block_id}: Reals.Sort nin={nin} exceeds the "
            f"{len(NUMERIC_SELECT_INPUTS)}-input offline cap"
        )
    ascending = parameters.get("ascending", True)
    if hasattr(ascending, "name"):
        ascending = ascending.name
    if isinstance(ascending, str):
        ascending = ascending.rsplit(".", 1)[-1].lower() not in ("false", "0")
    builder.add_cdl_sort(block_id, nin=nin, ascending=bool(ascending))
    return block_id


def install_variable_pulse(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    """CDL ``Logical.VariablePulse``: offline ``cdlSim:VariablePulse``."""
    period = float(parameters.get("period", 1.0))
    if period <= 0:
        raise ValueError(f"{block_id}: VariablePulse period must be > 0, got {period}")
    min_hold = float(parameters.get("minTruFalHol", 0.01 * period))
    builder.add_cdl_variable_pulse(
        block_id,
        period=period,
        delta_u=float(parameters.get("deltaU", 0.01)),
        min_tru_fal_hol=min_hold,
    )
    return block_id


def install_proof(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    """CDL ``Logical.Proof``: offline ``cdlSim:Proof``."""
    builder.add_cdl_proof(
        block_id,
        debounce=float(parameters.get("debounce", 0.0)),
        feedback_delay=float(parameters.get("feedbackDelay", 0.0)),
    )
    return block_id


def install_wetbulb_tdrybul_phi(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    builder.add_cdl_psychrometric(
        block_id,
        sim_type="cdlSim:WetBulb_TDryBulPhi",
        uni_con=float(parameters.get("uniCon", 1.0)),
    )
    return block_id


def install_dewpoint_tdrybul_phi(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    builder.add_cdl_psychrometric(
        block_id,
        sim_type="cdlSim:DewPoint_TDryBulPhi",
        uni_con=float(parameters.get("uniCon", 1.0)),
    )
    return block_id


def install_specific_enthalpy_tdrybul_phi(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    builder.add_cdl_psychrometric(
        block_id,
        sim_type="cdlSim:SpecificEnthalpy_TDryBulPhi",
        uni_con=float(parameters.get("uniCon", 1.0)),
    )
    return block_id


def install_time_suppression(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    builder.add_cdl_time_suppression(
        block_id,
        cha_rat=float(parameters.get("chaRat", 540.0)),
        dt_hys=float(parameters.get("dTHys", 0.25)),
        max_tim=float(parameters.get("maxTim", 1800.0)),
        sample_period=float(parameters.get("samplePeriod", 120.0)),
    )
    return block_id


def _gain_list(k: Any, nin: int) -> list[float]:
    if isinstance(k, list):
        return [float(x) for x in k]
    return [float(k)] * nin


def install_multisum(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    nin = int(parameters.get("nin", 1))
    gains = _gain_list(parameters.get("k", 1.0), nin)
    if nin <= 0:
        builder.add_numeric_const(f"{block_id}__zero", value=0.0)
        return f"{block_id}__zero"
    terms: list[str] = []
    for i in range(nin):
        mul_id = f"{block_id}__mul{i}"
        k_id = f"{block_id}__k{i}"
        builder.add_numeric_const(k_id, value=gains[i] if i < len(gains) else 1.0)
        builder.add_multiply(mul_id)
        builder.add_link(k_id, "out", mul_id, "inB")
        terms.append(mul_id)
    acc = terms[0]
    for i in range(1, len(terms)):
        add_id = f"{block_id}__add{i}"
        builder.add_add(add_id)
        builder.add_link(acc, "out", add_id, "inA")
        builder.add_link(terms[i], "out", add_id, "inB")
        acc = add_id
    return acc


def _matrix_k(parameters: dict[str, Any], block_id: str) -> list[list[float]]:
    # v14 CDL default is identity(2); do not invent a 1×1 [[1]].
    raw = parameters.get("K", parameters.get("k", [[1.0, 0.0], [0.0, 1.0]]))
    if not isinstance(raw, (list, tuple)) or not raw:
        raise ValueError(f"{block_id}: K must be a non-empty matrix")
    rows: list[list[float]] = []
    width: int | None = None
    for i, row in enumerate(raw):
        if not isinstance(row, (list, tuple)) or not row:
            raise ValueError(f"{block_id}: K[{i}] must be a non-empty row")
        vals = [float(x) for x in row]
        if width is None:
            width = len(vals)
        elif len(vals) != width:
            raise ValueError(
                f"{block_id}: K rows must share length {width}, row {i} has {len(vals)}"
            )
        rows.append(vals)
    return rows


def install_matrix_gain(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    """CDL ``Reals.MatrixGain``: one MultiSum-style row per output ``y[i] = K[i]·u``."""
    k = _matrix_k(parameters, block_id)
    nout = len(k)
    nin = len(k[0])
    row_outs: list[str] = []
    for r in range(nout):
        row_id = f"{block_id}__r{r}"
        if nin == 1:
            k_id = f"{row_id}__k0"
            mul_id = f"{row_id}__mul0"
            builder.add_numeric_const(k_id, value=k[r][0])
            builder.add_multiply(mul_id)
            builder.add_link(k_id, "out", mul_id, "inB")
            row_outs.append(mul_id)
            continue
        terms: list[str] = []
        for c in range(nin):
            mul_id = f"{row_id}__mul{c}"
            k_id = f"{row_id}__k{c}"
            builder.add_numeric_const(k_id, value=k[r][c])
            builder.add_multiply(mul_id)
            builder.add_link(k_id, "out", mul_id, "inB")
            terms.append(mul_id)
        acc = terms[0]
        for i in range(1, len(terms)):
            add_id = f"{row_id}__add{i}"
            builder.add_add(add_id)
            builder.add_link(acc, "out", add_id, "inA")
            builder.add_link(terms[i], "out", add_id, "inB")
            acc = add_id
        row_outs.append(acc)
    return row_outs[0]


def install_add_parameter(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    """``y = u + p`` as stock Add with a NumericConst on ``inB``."""
    builder.add_numeric_const(f"{block_id}__p", value=float(parameters.get("p", 0.0)))
    builder.add_add(block_id)
    builder.add_link(f"{block_id}__p", "out", block_id, "inB")
    return block_id


_THRESHOLD_ADDERS = {
    "greater": "add_greater_than",
    "greater_equal": "add_greater_than_equal",
    "less": "add_less_than",
    "less_equal": "add_less_than_equal",
}


def install_compare_hysteresis(
    builder: BogFolderBuilder,
    block_id: str,
    parameters: dict[str, Any],
    op: str,
    *,
    threshold: float | None = None,
) -> str:
    """CDL ``Greater``/``Less`` (or ``*Threshold``) with ``h > 0`` as a stock loop.

    The CDL equations are::

        Greater: y = not pre(y) and u1 > u2 or pre(y) and u1 > u2 - h
        Less:    y = not pre(y) and u1 < u2 or pre(y) and u1 < u2 + h

    The band test ``u1 > u2 - h`` is implied by ``u1 > u2``, so both equal
    ``y = (u1 op u2) or (pre(y) and u1 op u2 -/+ h)``, built from stock blocks::

        block_id = GreaterThan/LessThan(u1, u2)          set path
        __band   = GreaterThan/LessThan(u1, __shift)     __shift = u2 -/+ h
        __hold   = And(y, __band)
        y = __set = Or(block_id, __hold)

    With a ``threshold`` (``GreaterThreshold``/``LessThreshold``) ``u2`` and the
    shifted band edge are NumericConst blocks (``__t`` and ``__shift``).
    Like ``install_hysteresis`` the loop memory starts false on a station, so
    ``pre_y_start=true`` is recorded only as the offline seed and the export
    policy flags it.
    """
    if op not in ("greater", "less"):
        raise ValueError(f"compare hysteresis op must be greater or less, not {op!r}")
    h = float(parameters.get("h", 0.0))
    if not h > 0:
        raise ValueError(f"{block_id!r}: hysteresis h must be > 0, got {h}")
    compare = builder.add_greater_than if op == "greater" else builder.add_less_than
    compare(block_id)
    compare(f"{block_id}__band")
    if threshold is not None:
        edge = threshold - h if op == "greater" else threshold + h
        builder.add_numeric_const(f"{block_id}__t", value=threshold)
        builder.add_numeric_const(f"{block_id}__shift", value=edge)
        builder.add_link(f"{block_id}__t", "out", block_id, "inB")
    else:
        builder.add_numeric_const(f"{block_id}__h", value=h)
        if op == "greater":
            builder.add_subtract(f"{block_id}__shift")
        else:
            builder.add_add(f"{block_id}__shift")
        builder.add_link(f"{block_id}__h", "out", f"{block_id}__shift", "inB")
    builder.add_link(f"{block_id}__shift", "out", f"{block_id}__band", "inB")
    builder.add_and(f"{block_id}__hold")
    builder.add_or(f"{block_id}__set")
    builder.add_link(block_id, "out", f"{block_id}__set", "inA")
    builder.add_link(f"{block_id}__hold", "out", f"{block_id}__set", "inB")
    builder.add_link(f"{block_id}__set", "out", f"{block_id}__hold", "inA")
    builder.add_link(f"{block_id}__band", "out", f"{block_id}__hold", "inB")
    builder._sim_properties[f"{block_id}__set"] = {
        "pre_out": truthy_param(parameters.get("pre_y_start", False))
    }
    return f"{block_id}__set"


def _install_threshold(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any], op: str
) -> str:
    """Compare ``u`` with parameter ``t``; CDL hysteresis ``h`` as a stock loop."""
    t = float(parameters.get("t", 0.0))
    h = float(parameters.get("h", 0.0))
    if h >= 1e-10 and op in ("greater", "less"):
        return install_compare_hysteresis(builder, block_id, parameters, op, threshold=t)
    builder.add_numeric_const(f"{block_id}__t", value=t)
    getattr(builder, _THRESHOLD_ADDERS[op])(block_id)
    builder.add_link(f"{block_id}__t", "out", block_id, "inB")
    return block_id


def install_greater_threshold(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    return _install_threshold(builder, block_id, parameters, "greater")


def install_greater_equal_threshold(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    return _install_threshold(builder, block_id, parameters, "greater_equal")


def install_less_threshold(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    return _install_threshold(builder, block_id, parameters, "less")


def install_less_equal_threshold(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    return _install_threshold(builder, block_id, parameters, "less_equal")


def _install_multi_extreme(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any], kind: str
) -> str:
    add = builder.add_maximum if kind == "max" else builder.add_minimum
    nin = int(parameters.get("nin", 1))
    if nin <= 1:
        add(f"{block_id}__pas")
        return f"{block_id}__pas"
    for i in range(nin - 1):
        add(f"{block_id}__{kind}{i}")
        if i > 0:
            builder.add_link(f"{block_id}__{kind}{i - 1}", "out", f"{block_id}__{kind}{i}", "inA")
    return f"{block_id}__{kind}{nin - 2}"


def install_multi_max(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    """CDL ``Reals.MultiMax`` as a chain of stock Maximum blocks."""
    return _install_multi_extreme(builder, block_id, parameters, "max")


def install_multi_min(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    """CDL ``Reals.MultiMin`` as a chain of stock Minimum blocks."""
    return _install_multi_extreme(builder, block_id, parameters, "min")


def round_scale(parameters: dict[str, Any]) -> float | None:
    """Scale factor ``10**n`` for ``Reals.Round``; ``None`` when no scaling is needed."""
    n = int(parameters.get("n", 0))
    return None if n == 0 else 10.0 ** n


def _install_round_half_away(
    builder: BogFolderBuilder, block_id: str, fac: float | None
) -> str:
    """Round half away from zero from stock blocks.

    ``y = sign(a) * (b - mod(b, 1)) / fac`` with ``a = u * fac`` and
    ``b = |a| + 0.5``. ``Modulus`` only sees non-negative inputs, so the result
    does not depend on the sign convention of the remainder.
    """
    p = block_id
    if fac is not None:
        builder.add_numeric_const(f"{p}__fac", value=fac)
        builder.add_multiply(f"{p}__scl")
        builder.add_link(f"{p}__fac", "out", f"{p}__scl", "inB")
    builder.add_abs_value(f"{p}__abs")
    builder.add_numeric_const(f"{p}__half", value=0.5)
    builder.add_add(f"{p}__b")
    builder.add_link(f"{p}__abs", "out", f"{p}__b", "inA")
    builder.add_link(f"{p}__half", "out", f"{p}__b", "inB")
    builder.add_numeric_const(f"{p}__one", value=1.0)
    builder.add_modulus(f"{p}__frac")
    builder.add_link(f"{p}__b", "out", f"{p}__frac", "inA")
    builder.add_link(f"{p}__one", "out", f"{p}__frac", "inB")
    builder.add_subtract(f"{p}__trunc")
    builder.add_link(f"{p}__b", "out", f"{p}__trunc", "inA")
    builder.add_link(f"{p}__frac", "out", f"{p}__trunc", "inB")
    builder.add_numeric_const(f"{p}__zero", value=0.0)
    builder.add_greater_than(f"{p}__pos")
    builder.add_link(f"{p}__zero", "out", f"{p}__pos", "inB")
    builder.add_numeric_const(f"{p}__p1", value=1.0)
    builder.add_numeric_const(f"{p}__m1", value=-1.0)
    builder.add_numeric_switch(f"{p}__sgn")
    builder.add_link(f"{p}__pos", "out", f"{p}__sgn", "inSwitch")
    builder.add_link(f"{p}__p1", "out", f"{p}__sgn", "inTrue")
    builder.add_link(f"{p}__m1", "out", f"{p}__sgn", "inFalse")
    if fac is None:
        builder.add_multiply(block_id)
        builder.add_link(f"{p}__trunc", "out", block_id, "inA")
        builder.add_link(f"{p}__sgn", "out", block_id, "inB")
        return block_id
    builder.add_multiply(f"{p}__sig")
    builder.add_link(f"{p}__trunc", "out", f"{p}__sig", "inA")
    builder.add_link(f"{p}__sgn", "out", f"{p}__sig", "inB")
    builder.add_link(f"{p}__scl", "out", f"{p}__abs", "inA")
    builder.add_link(f"{p}__scl", "out", f"{p}__pos", "inA")
    builder.add_divide(block_id)
    builder.add_link(f"{p}__sig", "out", block_id, "inA")
    builder.add_link(f"{p}__fac", "out", block_id, "inB")
    return block_id


def install_round(builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]) -> str:
    """CDL ``Reals.Round`` (``n`` digits) composed from stock kitControl math."""
    return _install_round_half_away(builder, block_id, round_scale(parameters))


def install_real_to_integer(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    """CDL ``Conversions.RealToInteger``: round half away from zero."""
    del parameters
    return _install_round_half_away(builder, block_id, None)


def install_boolean_to_integer(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    """CDL ``Conversions.BooleanToInteger`` as NumericSwitch over two constants."""
    return install_boolean_to_real(
        builder,
        block_id,
        {
            "realTrue": parameters.get("integerTrue", 1),
            "realFalse": parameters.get("integerFalse", 0),
        },
    )


def _parse_table(value: Any) -> list[list[float]]:
    if isinstance(value, str):
        body = value.strip().strip("[]")
        return [[float(x) for x in row.split(",")] for row in body.split(";") if row.strip()]
    return [[float(x) for x in row] for row in value]


def _enum_tail(value: Any, default: str) -> str:
    return str(value if value is not None else default).rsplit(".", 1)[-1]


def install_calendar_time(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    """CDL ``Reals.Sources.CalendarTime``: offline multi-output calendar fields."""
    zer = parameters.get("zerTim", "UnixTimeStamp")
    if hasattr(zer, "name"):
        zer = zer.name
    zer = str(zer).rsplit(".", 1)[-1]
    builder.add_cdl_calendar_time(
        block_id,
        zer_tim=zer,
        year_ref=int(round(float(parameters.get("yearRef", 2016)))),
        offset=float(parameters.get("offset", 0.0)),
    )
    return block_id


def install_time_table(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    """CDL ``Reals.Sources.TimeTable`` (single output) for offline replay only."""
    import json

    offset = parameters.get("offset", 0.0)
    if isinstance(offset, list):
        offset = offset[0] if offset else 0.0
    builder.add_cdl_time_table(
        block_id,
        table=json.dumps(_parse_table(parameters.get("table", [[0.0, 0.0]]))),
        smoothness=_enum_tail(parameters.get("smoothness"), "LinearSegments"),
        extrapolation=_enum_tail(parameters.get("extrapolation"), "Periodic"),
        offset=float(offset),
        time_scale=float(parameters.get("timeScale", 1.0)),
    )
    return block_id


def install_triggered_max(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    del parameters
    builder.add_cdl_triggered_max(block_id)
    return block_id


def install_triggered_moving_mean(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    builder.add_cdl_triggered_moving_mean(
        block_id, n=int(round(float(parameters.get("n", 1))))
    )
    return block_id


_TABLE_EPS = 1e-10


def _validate_periodic_time_table(
    block_id: str,
    table: list[list[float]],
    *,
    period: float,
    as_boolean: bool,
) -> None:
    """Pinned Buildings v14 Integers/Logical ``Sources.TimeTable`` checks."""
    if period < 1e-6:
        raise ValueError(
            f"Block {block_id!r}: TimeTable period must be >= 1e-6 s, got {period}"
        )
    if abs(table[0][0]) >= _TABLE_EPS:
        raise ValueError(
            f"Block {block_id!r}: TimeTable first timestamp must be 0, got "
            f"table[1,1]={table[0][0]}"
        )
    if not (period - table[-1][0] > _TABLE_EPS):
        raise ValueError(
            f"Block {block_id!r}: TimeTable last timestamp must be smaller than "
            f"period ({period}), got table[{len(table)},1]={table[-1][0]}"
        )
    for i, row in enumerate(table, start=1):
        for j, raw in enumerate(row[1:], start=2):
            value = float(raw)
            if as_boolean:
                if abs(value) >= _TABLE_EPS and abs(value - 1.0) >= _TABLE_EPS:
                    raise ValueError(
                        f"Block {block_id!r}: Table value table[{i}, {j}] = {value} "
                        "does not equal either 0 or 1"
                    )
            elif abs(value - round(value)) >= _TABLE_EPS:
                raise ValueError(
                    f"Block {block_id!r}: Table value table[{i}, {j}] = {value} "
                    "is not an Integer"
                )


def install_periodic_time_table(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    """CDL Integers/Logical ``Sources.TimeTable`` (periodic constant segments).

    ``table`` is ``[[t, y1, y2, ...], ...]``. Every row must have the same width
    (≥ 2). ``nout`` is inferred from the first row. Unsupported ragged tables
    and values that violate the pinned v14 asserts raise before an archive is
    written. Repeated timestamps and period wrap are allowed as upstream.
    """
    import json

    table = _parse_table(parameters.get("table", [[0.0, 0.0]]))
    if not table:
        raise ValueError(f"Block {block_id!r}: TimeTable table must not be empty")
    widths = {len(row) for row in table}
    if len(widths) != 1:
        raise ValueError(
            f"Block {block_id!r}: TimeTable rows must share one width, got {sorted(widths)}"
        )
    nout = len(table[0]) - 1
    if nout < 1:
        raise ValueError(
            f"Block {block_id!r}: TimeTable needs at least one value column "
            f"(got row width {len(table[0])})"
        )
    as_boolean = bool(parameters.get("_as_boolean", False))
    period = float(parameters.get("period", 1.0))
    _validate_periodic_time_table(
        block_id, table, period=period, as_boolean=as_boolean
    )
    builder.add_cdl_periodic_time_table(
        block_id,
        table=json.dumps(table),
        period=period,
        time_scale=float(parameters.get("timeScale", 1.0)),
        as_boolean=as_boolean,
        nout=nout,
    )
    return block_id


def install_integer_time_table(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    return install_periodic_time_table(builder, block_id, {**parameters, "_as_boolean": False})


def install_logical_time_table(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    return install_periodic_time_table(builder, block_id, {**parameters, "_as_boolean": True})

