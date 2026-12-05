"""Composite CDL blocks built from kitControl primitives."""

from __future__ import annotations

from typing import Any

from bog_builder import BogFolderBuilder


def install_gain(builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]) -> str:
    """CDL Gain → Multiply + NumericConst scale; returns the output block id."""
    k = float(parameters.get("k", 1.0))
    const_id = f"{block_id}__k"
    builder.add_numeric_const(const_id, value=k)
    builder.add_multiply(block_id)
    builder.add_link(const_id, "out", block_id, "inB")
    return block_id


def install_limiter(
    builder: BogFolderBuilder, block_id: str, parameters: dict[str, Any]
) -> str:
    """CDL Limiter → Maximum(u, uMin) then Minimum(., uMax). Returns output block id."""
    u_min = float(parameters.get("uMin", 0.0))
    u_max = float(parameters.get("uMax", 1.0))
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
    """CDL Line → kitControl:Reset (linear interpolation schedule)."""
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
    """CDL PID / LimPID-style block → LoopPoint (approximate)."""
    props: dict[str, Any] = {}
    if "k" in parameters:
        props["proportionalConstant"] = float(parameters["k"])
    if "Ti" in parameters:
        ti = float(parameters["Ti"])
        if ti > 0 and "k" in parameters:
            props["integralConstant"] = float(parameters["k"]) / ti
    builder.add_loop_point(block_id, properties=props or None)
    return block_id