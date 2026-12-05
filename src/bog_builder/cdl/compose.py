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
    """Schmitt-style hysteresis from comparisons + boolean latch (approximate)."""
    u_low = float(parameters.get("uLow", 0.0))
    u_high = float(parameters.get("uHigh", 1.0))
    builder.add_numeric_const(f"{block_id}__lo", value=u_low)
    builder.add_numeric_const(f"{block_id}__hi", value=u_high)
    builder.add_greater_than(f"{block_id}__gt")
    builder.add_less_than(f"{block_id}__lt")
    builder.add_not(f"{block_id}__ge_lo")
    builder.add_or(f"{block_id}__set")
    builder.add_boolean_latch(f"{block_id}__mem")
    builder.add_link(f"{block_id}__hi", "out", f"{block_id}__gt", "inB")
    builder.add_link(f"{block_id}__lo", "out", f"{block_id}__lt", "inB")
    builder.add_link(f"{block_id}__lt", "out", f"{block_id}__ge_lo", "in")
    builder.add_link(f"{block_id}__gt", "out", f"{block_id}__set", "inA")
    builder.add_link(f"{block_id}__mem", "out", f"{block_id}__set", "inB")
    builder.add_link(f"{block_id}__set", "out", f"{block_id}__mem", "in")
    builder.add_link(f"{block_id}__gt", "out", f"{block_id}__mem", "clock")
    return f"{block_id}__mem"


def install_edge(builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]) -> str:
    del parameters
    builder.add_one_shot(block_id)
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
    del parameters
    builder.add_not(f"{block_id}__n")
    builder.add_one_shot(block_id)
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