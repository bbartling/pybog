"""Composite CDL blocks built from kitControl primitives."""

from __future__ import annotations

from typing import Any

from bog_builder import BogFolderBuilder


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


def install_pid_loop(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    props: dict[str, Any] = {}
    k = parameters.get("k")
    if k is not None:
        props["proportionalConstant"] = float(k)
    if "Ti" in parameters:
        ti = float(parameters["Ti"])
        if ti > 0 and k is not None:
            props["integralConstant"] = float(k) / ti
    builder.add_loop_point(block_id, properties=props or None)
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
    y_false = float(parameters.get("yFalse", 0.0))
    y_true = float(parameters.get("yTrue", 1.0))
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
        "pre_out": _truthy_param(parameters.get("pre_y_start", False))
    }
    return f"{block_id}__set"


def _truthy_param(raw: Any) -> bool:
    if isinstance(raw, str):
        return raw.strip().lower() in ("true", "1", "yes")
    return bool(raw)


def _pre_u_start(parameters: dict[str, Any]) -> bool:
    raw = parameters.get("pre_u_start", False)
    if isinstance(raw, str):
        return raw.strip().lower() == "true"
    return bool(raw)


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
        enable=bool(parameters.get("enable", True)),
    )
    return block_id


def install_ramp(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    """Ramp rate limit via NumericDelay maxStepSize (approximate)."""
    step = float(parameters.get("step", parameters.get("raisingSlewRate", 0.01)))
    builder.add_numeric_delay(block_id, properties={"maxStepSize": step})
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


def install_greater_hysteresis(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    builder.add_cdl_greater_hysteresis(
        block_id,
        h=float(parameters.get("h", 1.0)),
        pre_y_start=bool(parameters.get("pre_y_start", False)),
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


def _install_threshold(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any], op: str
) -> str:
    """Compare ``u`` with parameter ``t``; optional CDL hysteresis ``h`` offline."""
    builder.add_numeric_const(f"{block_id}__t", value=float(parameters.get("t", 0.0)))
    h = float(parameters.get("h", 0.0))
    if h >= 1e-10 and op in ("greater", "less"):
        builder.add_cdl_compare_hysteresis(
            block_id, op=op, h=h, pre_y_start=bool(parameters.get("pre_y_start", False))
        )
    else:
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


def install_less_hysteresis(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    """CDL ``Reals.Less`` with ``h > 0``: stock LessThan plus offline hysteresis."""
    builder.add_cdl_compare_hysteresis(
        block_id,
        op="less",
        h=float(parameters.get("h", 0.0)),
        pre_y_start=bool(parameters.get("pre_y_start", False)),
    )
    return block_id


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
            "yTrue": parameters.get("integerTrue", 1),
            "yFalse": parameters.get("integerFalse", 0),
        },
    )


def _parse_table(value: Any) -> list[list[float]]:
    if isinstance(value, str):
        body = value.strip().strip("[]")
        return [[float(x) for x in row.split(",")] for row in body.split(";") if row.strip()]
    return [[float(x) for x in row] for row in value]


def _enum_tail(value: Any, default: str) -> str:
    return str(value if value is not None else default).rsplit(".", 1)[-1]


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

