#!/usr/bin/env python3
"""Write CDL-JSON elementary and sequence fixtures under sources/."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "sources"
CDL = "Buildings.Controls.OBC.CDL"


def write(name: str, doc: dict, subdir: str = "elementary") -> None:
    folder = ROOT / subdir
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.json").write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")


def two_in_one_out(
    stem: str,
    cdl_class: str,
    *,
    out_type: str = "real",
    in_type: str | None = None,
    params: dict | None = None,
) -> None:
    # Inputs follow their own type: comparators take reals and return a boolean.
    in_type = in_type or out_type
    doc = {
        "name": stem,
        "inputs": [
            {"name": "u1", "type": in_type, "default": 1.0},
            {"name": "u2", "type": in_type, "default": 2.0},
        ],
        "outputs": [{"name": "y", "type": out_type}],
        "blocks": [{"id": "b1", "class": cdl_class, "parameters": params or {}}],
        "connections": [
            {"from": "u1", "to": "b1.u1"},
            {"from": "u2", "to": "b1.u2"},
            {"from": "b1", "to": "y"},
        ],
    }
    write(stem, doc)


def main() -> None:
    r = f"{CDL}.Reals"
    lo = f"{CDL}.Logical"
    conv = f"{CDL}.Conversions"
    disc = f"{CDL}.Discrete"
    ing = f"{CDL}.Integers"

    two_in_one_out("reals_add", f"{r}.Add")
    write(
        "reals_greater",
        {
            "name": "reals_greater",
            "inputs": [{"name": "u", "type": "real"}],
            "outputs": [{"name": "y", "type": "boolean"}],
            "blocks": [
                {"id": "thr", "class": f"{r}.Sources.Constant", "parameters": {"k": 55.0}},
                {"id": "gt", "class": f"{r}.Greater"},
            ],
            "connections": [
                {"from": "u", "to": "gt.u1"},
                {"from": "thr", "to": "gt.u2"},
                {"from": "gt", "to": "y"},
            ],
        },
    )
    two_in_one_out("logical_and", f"{lo}.And", out_type="boolean")
    two_in_one_out("reals_subtract", f"{r}.Subtract")
    two_in_one_out("reals_multiply", f"{r}.Multiply")
    two_in_one_out("reals_divide", f"{r}.Divide")
    two_in_one_out("reals_max", f"{r}.Max")
    two_in_one_out("reals_min", f"{r}.Min")
    two_in_one_out("reals_modulo", f"{r}.Modulo")
    two_in_one_out("reals_equal", f"{r}.Equal", out_type="boolean", in_type="real")

    write(
        "reals_gain",
        {
            "name": "reals_gain",
            "inputs": [{"name": "u", "type": "real"}],
            "outputs": [{"name": "y", "type": "real"}],
            "blocks": [
                {"id": "g", "class": f"{r}.Gain", "parameters": {"k": 3.0}},
            ],
            "connections": [{"from": "u", "to": "g.u"}, {"from": "g", "to": "y"}],
        },
    )
    write(
        "reals_abs",
        {
            "name": "reals_abs",
            "inputs": [{"name": "u", "type": "real", "default": -2.0}],
            "outputs": [{"name": "y", "type": "real"}],
            "blocks": [{"id": "a", "class": f"{r}.Abs"}],
            "connections": [{"from": "u", "to": "a.u1"}, {"from": "a", "to": "y"}],
        },
    )
    write(
        "reals_average",
        {
            "name": "reals_average",
            "inputs": [
                {"name": "u1", "type": "real", "default": 2.0},
                {"name": "u2", "type": "real", "default": 4.0},
            ],
            "outputs": [{"name": "y", "type": "real"}],
            "blocks": [{"id": "avg", "class": f"{r}.Average"}],
            "connections": [
                {"from": "u1", "to": "avg.u1"},
                {"from": "u2", "to": "avg.u2"},
                {"from": "avg", "to": "y"},
            ],
        },
    )
    write(
        "reals_limiter",
        {
            "name": "reals_limiter",
            "inputs": [{"name": "u", "type": "real", "default": 5.0}],
            "outputs": [{"name": "y", "type": "real"}],
            "blocks": [
                {"id": "lim", "class": f"{r}.Limiter", "parameters": {"uMin": 0.0, "uMax": 10.0}},
            ],
            "connections": [{"from": "u", "to": "lim.u"}, {"from": "lim", "to": "y"}],
        },
    )
    write(
        "reals_line",
        {
            "name": "reals_line",
            "inputs": [{"name": "u", "type": "real", "default": 50.0}],
            "outputs": [{"name": "y", "type": "real"}],
            "blocks": [
                {
                    "id": "ln",
                    "class": f"{r}.Line",
                    "parameters": {"x1": 0.0, "x2": 100.0, "f1": 32.0, "f2": 68.0},
                },
            ],
            "connections": [{"from": "u", "to": "ln.u"}, {"from": "ln", "to": "y"}],
        },
    )
    write(
        "reals_switch",
        {
            "name": "reals_switch",
            "inputs": [
                {"name": "u_true", "type": "real", "default": 10.0},
                {"name": "u_sel", "type": "boolean", "default": True},
                {"name": "u_false", "type": "real", "default": 0.0},
            ],
            "outputs": [{"name": "y", "type": "real"}],
            "blocks": [{"id": "sw", "class": f"{r}.Switch"}],
            "connections": [
                {"from": "u_true", "to": "sw.u1"},
                {"from": "u_sel", "to": "sw.u2"},
                {"from": "u_false", "to": "sw.u3"},
                {"from": "sw", "to": "y"},
            ],
        },
    )
    write(
        "reals_hysteresis",
        {
            "name": "reals_hysteresis",
            "inputs": [{"name": "u", "type": "real", "default": 0.5}],
            "outputs": [{"name": "y", "type": "boolean"}],
            "blocks": [
                {"id": "h", "class": f"{r}.Hysteresis", "parameters": {"uLow": 0.2, "uHigh": 0.8}},
            ],
            "connections": [{"from": "u", "to": "h.u"}, {"from": "h", "to": "y"}],
        },
    )
    write(
        "reals_limit_slew_rate",
        {
            "name": "reals_limit_slew_rate",
            "inputs": [{"name": "u", "type": "real", "default": 0.0}],
            "outputs": [{"name": "y", "type": "real"}],
            "blocks": [
                {"id": "sr", "class": f"{r}.LimitSlewRate", "parameters": {"raisingSlewRate": 0.05}},
            ],
            "connections": [{"from": "u", "to": "sr.u"}, {"from": "sr", "to": "y"}],
        },
    )
    write(
        "reals_pid",
        {
            "name": "reals_pid",
            "inputs": [
                {"name": "y_mea", "type": "real", "default": 55.0},
                {"name": "y_set", "type": "real", "default": 60.0},
            ],
            "outputs": [{"name": "y", "type": "real"}],
            "blocks": [{"id": "pid", "class": f"{r}.PID", "parameters": {"k": 0.5, "Ti": 120.0}}],
            "connections": [
                {"from": "y_mea", "to": "pid.yMea"},
                {"from": "y_set", "to": "pid.ySet"},
                {"from": "pid", "to": "y"},
            ],
        },
    )
    write(
        "reals_lim_pid",
        {
            "name": "reals_lim_pid",
            "inputs": [
                {"name": "y_mea", "type": "real"},
                {"name": "y_set", "type": "real"},
            ],
            "outputs": [{"name": "y", "type": "real"}],
            "blocks": [
                {
                    "id": "lp",
                    "class": f"{r}.LimPID",
                    "parameters": {"k": 0.3, "Ti": 90.0, "yMin": 0.0, "yMax": 100.0},
                },
            ],
            "connections": [
                {"from": "y_mea", "to": "lp.yMea"},
                {"from": "y_set", "to": "lp.ySet"},
                {"from": "lp", "to": "y"},
            ],
        },
    )

    two_in_one_out("logical_or", f"{lo}.Or", out_type="boolean")
    two_in_one_out("logical_xor", f"{lo}.Xor", out_type="boolean")
    write(
        "logical_not",
        {
            "name": "logical_not",
            "inputs": [{"name": "u", "type": "boolean"}],
            "outputs": [{"name": "y", "type": "boolean"}],
            "blocks": [{"id": "n", "class": f"{lo}.Not"}],
            "connections": [{"from": "u", "to": "n.u"}, {"from": "n", "to": "y"}],
        },
    )
    write(
        "logical_switch",
        {
            "name": "logical_switch",
            "inputs": [
                {"name": "u1", "type": "boolean"},
                {"name": "u2", "type": "boolean"},
                {"name": "u3", "type": "boolean"},
            ],
            "outputs": [{"name": "y", "type": "boolean"}],
            "blocks": [{"id": "sw", "class": f"{lo}.Switch"}],
            "connections": [
                {"from": "u1", "to": "sw.u1"},
                {"from": "u2", "to": "sw.u2"},
                {"from": "u3", "to": "sw.u3"},
                {"from": "sw", "to": "y"},
            ],
        },
    )
    write(
        "logical_latch",
        {
            "name": "logical_latch",
            "inputs": [
                {"name": "u", "type": "boolean"},
                {"name": "clk", "type": "boolean"},
            ],
            "outputs": [{"name": "y", "type": "boolean"}],
            "blocks": [{"id": "lat", "class": f"{lo}.Latch"}],
            "connections": [
                {"from": "u", "to": "lat.u"},
                {"from": "clk", "to": "lat.clock"},
                {"from": "lat", "to": "y"},
            ],
        },
    )
    write(
        "logical_timer",
        {
            "name": "logical_timer",
            "inputs": [{"name": "u", "type": "boolean"}],
            "outputs": [{"name": "y", "type": "boolean"}],
            "blocks": [{"id": "t", "class": f"{lo}.Timer", "parameters": {"duration": "30000"}}],
            "connections": [{"from": "u", "to": "t.u"}, {"from": "t", "to": "y"}],
        },
    )
    write(
        "logical_edge",
        {
            "name": "logical_edge",
            "inputs": [{"name": "u", "type": "boolean"}],
            "outputs": [{"name": "y", "type": "boolean"}],
            "blocks": [{"id": "e", "class": f"{lo}.Edge"}],
            "connections": [{"from": "u", "to": "e.u"}, {"from": "e", "to": "y"}],
        },
    )
    two_in_one_out("logical_nand", f"{lo}.Nand", out_type="boolean")

    write(
        "conversion_boolean_to_real",
        {
            "name": "conversion_boolean_to_real",
            "inputs": [{"name": "u", "type": "boolean"}],
            "outputs": [{"name": "y", "type": "real"}],
            "blocks": [{"id": "c", "class": f"{conv}.BooleanToReal"}],
            "connections": [{"from": "u", "to": "c.u"}, {"from": "c", "to": "y"}],
        },
    )
    write(
        "conversion_real_to_boolean",
        {
            "name": "conversion_real_to_boolean",
            "inputs": [{"name": "u", "type": "real", "default": 0.7}],
            "outputs": [{"name": "y", "type": "boolean"}],
            "blocks": [{"id": "c", "class": f"{conv}.RealToBoolean", "parameters": {"threshold": 0.5}}],
            "connections": [{"from": "u", "to": "c.u"}, {"from": "c", "to": "y"}],
        },
    )

    write(
        "logical_falling_edge",
        {
            "name": "logical_falling_edge",
            "inputs": [{"name": "u", "type": "boolean"}],
            "outputs": [{"name": "y", "type": "boolean"}],
            "blocks": [{"id": "e", "class": f"{lo}.FallingEdge"}],
            "connections": [{"from": "u", "to": "e.u"}, {"from": "e", "to": "y"}],
        },
    )
    write(
        "logical_change",
        {
            "name": "logical_change",
            "inputs": [{"name": "u", "type": "boolean"}],
            "outputs": [{"name": "y", "type": "boolean"}],
            "blocks": [{"id": "c", "class": f"{lo}.Change"}],
            "connections": [{"from": "u", "to": "c.u"}, {"from": "c", "to": "y"}],
        },
    )
    write(
        "discrete_triggered_sampler",
        {
            "name": "discrete_triggered_sampler",
            "inputs": [
                {"name": "u", "type": "real"},
                {"name": "trigger", "type": "boolean"},
            ],
            "outputs": [{"name": "y", "type": "real"}],
            "blocks": [
                {"id": "triSam", "class": f"{disc}.TriggeredSampler", "parameters": {"y_start": 0}}
            ],
            "connections": [
                {"from": "u", "to": "triSam.u"},
                {"from": "trigger", "to": "triSam.trigger"},
                {"from": "triSam", "to": "y"},
            ],
        },
    )
    write(
        "discrete_unit_delay",
        {
            "name": "discrete_unit_delay",
            "inputs": [{"name": "u", "type": "real"}],
            "outputs": [{"name": "y", "type": "real"}],
            "blocks": [{"id": "d", "class": f"{disc}.UnitDelay"}],
            "connections": [{"from": "u", "to": "d.u"}, {"from": "d", "to": "y"}],
        },
    )
    write(
        "discrete_zero_order_hold",
        {
            "name": "discrete_zero_order_hold",
            "inputs": [{"name": "u", "type": "real"}],
            "outputs": [{"name": "y", "type": "real"}],
            "blocks": [{"id": "z", "class": f"{disc}.ZeroOrderHold"}],
            "connections": [{"from": "u", "to": "z.u"}, {"from": "z", "to": "y"}],
        },
    )

    write(
        "integers_add",
        {
            "name": "integers_add",
            "inputs": [
                {"name": "u1", "type": "real", "default": 1},
                {"name": "u2", "type": "real", "default": 2},
            ],
            "outputs": [{"name": "y", "type": "real"}],
            "blocks": [{"id": "a", "class": f"{ing}.Add"}],
            "connections": [
                {"from": "u1", "to": "a.u1"},
                {"from": "u2", "to": "a.u2"},
                {"from": "a", "to": "y"},
            ],
        },
    )

    # G36 / HVAC sequences
    write(
        "g36_duct_static_trim_respond",
        {
            "name": "G36_Duct_Static_Trim_Respond",
            "inputs": [
                {"name": "TotalRequests", "type": "real", "default": 0.0},
                {"name": "UpdatePulse", "type": "boolean", "default": False},
            ],
            "outputs": [{"name": "Duct_Static_SP", "type": "real"}],
            "blocks": [
                {
                    "id": "tr",
                    "class": f"{r}.G36.TrimAndRespond",
                    "parameters": {
                        "SPtrim": -0.02,
                        "SPres": 0.04,
                        "SPResMax": 0.08,
                        "ignore": 1.0,
                        "SPmin": 0.4,
                        "SPmax": 1.25,
                    },
                },
            ],
            "connections": [
                {"from": "TotalRequests", "to": "tr.uNumReq"},
                {"from": "UpdatePulse", "to": "tr.uTim"},
                {"from": "tr", "to": "Duct_Static_SP"},
            ],
        },
        subdir="g36",
    )
    write(
        "g36_sat_trim_respond",
        {
            "name": "G36_SAT_Trim_Respond",
            "inputs": [
                {"name": "CoolingRequests", "type": "real", "default": 0.0},
                {"name": "UpdatePulse", "type": "boolean"},
                {"name": "OAT_F", "type": "real", "default": 40.0},
            ],
            "outputs": [{"name": "SAT_Setpoint_F", "type": "real"}],
            "blocks": [
                {
                    "id": "tr",
                    "class": f"{r}.G36.TrimAndRespond",
                    "parameters": {
                        "SPtrim": 0.5,
                        "SPres": -0.25,
                        "SPResMax": -1.0,
                        "ignore": 2.0,
                        "SPmin": 55.0,
                        "SPmax": 65.0,
                    },
                },
                {
                    "id": "oat_line",
                    "class": f"{r}.Line",
                    "parameters": {"x1": 20.0, "x2": 75.0, "f1": 65.0, "f2": 55.0},
                },
            ],
            "connections": [
                {"from": "CoolingRequests", "to": "tr.uNumReq"},
                {"from": "UpdatePulse", "to": "tr.uTim"},
                {"from": "tr", "to": "oat_line.u"},
                {"from": "OAT_F", "to": "oat_line.u"},
                {"from": "oat_line", "to": "SAT_Setpoint_F"},
            ],
        },
        subdir="g36",
    )
    # Fix g36_sat - OAT should drive line only once; tr output should feed line as offset - simplify:
    write(
        "g36_sat_trim_respond",
        {
            "name": "G36_SAT_Trim_Respond",
            "inputs": [
                {"name": "CoolingRequests", "type": "real"},
                {"name": "UpdatePulse", "type": "boolean"},
                {"name": "OAT_F", "type": "real", "default": 40.0},
            ],
            "outputs": [{"name": "SAT_Setpoint_F", "type": "real"}],
            "blocks": [
                {
                    "id": "tr",
                    "class": f"{r}.G36.TrimAndRespond",
                    "parameters": {
                        "SPtrim": 0.25,
                        "SPres": -0.5,
                        "SPResMax": -1.5,
                        "ignore": 2.0,
                        "SPmin": 55.0,
                        "SPmax": 70.0,
                    },
                },
                {
                    "id": "oat_line",
                    "class": f"{r}.Line",
                    "parameters": {"x1": 20.0, "x2": 75.0, "f1": 65.0, "f2": 55.0},
                },
                {"id": "min_sat", "class": f"{r}.Min"},
            ],
            "connections": [
                {"from": "CoolingRequests", "to": "tr.uNumReq"},
                {"from": "UpdatePulse", "to": "tr.uTim"},
                {"from": "OAT_F", "to": "oat_line.u"},
                {"from": "tr", "to": "min_sat.u1"},
                {"from": "oat_line", "to": "min_sat.u2"},
                {"from": "min_sat", "to": "SAT_Setpoint_F"},
            ],
        },
        subdir="g36",
    )

    write(
        "vav_cooling_only",
        {
            "name": "VAV_Cooling_Only",
            "inputs": [
                {"name": "Zone_Temp", "type": "real", "default": 74.0},
                {"name": "Cooling_Setpoint", "type": "real", "default": 72.0},
                {"name": "Damper_Min", "type": "real", "default": 0.3},
                {"name": "Damper_Pos", "type": "real", "default": 0.5},
            ],
            "outputs": [{"name": "Cooling_Call", "type": "boolean"}],
            "blocks": [
                {"id": "gt", "class": f"{r}.Greater"},
                {"id": "ge", "class": f"{r}.GreaterEqual"},
                {"id": "and1", "class": f"{lo}.And"},
            ],
            "connections": [
                {"from": "Zone_Temp", "to": "gt.u1"},
                {"from": "Cooling_Setpoint", "to": "gt.u2"},
                {"from": "Damper_Pos", "to": "ge.u1"},
                {"from": "Damper_Min", "to": "ge.u2"},
                {"from": "gt", "to": "and1.u1"},
                {"from": "ge", "to": "and1.u2"},
                {"from": "and1", "to": "Cooling_Call"},
            ],
        },
        subdir="g36",
    )
    write(
        "vav_reheat_terminal",
        {
            "name": "VAV_Reheat_Terminal",
            "inputs": [
                {"name": "Zone_Temp", "type": "real", "default": 66.0},
                {"name": "Heating_SP", "type": "real", "default": 68.0},
                {"name": "Cooling_Active", "type": "boolean", "default": False},
            ],
            "outputs": [{"name": "Reheat_Enable", "type": "boolean"}],
            "blocks": [
                {"id": "lt", "class": f"{r}.Less"},
                {"id": "ncl", "class": f"{lo}.Not"},
                {"id": "and1", "class": f"{lo}.And"},
            ],
            "connections": [
                {"from": "Zone_Temp", "to": "lt.u1"},
                {"from": "Heating_SP", "to": "lt.u2"},
                {"from": "Cooling_Active", "to": "ncl.u"},
                {"from": "lt", "to": "and1.u1"},
                {"from": "ncl", "to": "and1.u2"},
                {"from": "and1", "to": "Reheat_Enable"},
            ],
        },
        subdir="g36",
    )
    write(
        "single_zone_vav",
        {
            "name": "Single_Zone_VAV",
            "inputs": [
                {"name": "Zone_Temp", "type": "real"},
                {"name": "Occ", "type": "boolean"},
            ],
            "outputs": [{"name": "Damper_Cmd", "type": "real"}],
            "blocks": [
                {"id": "sp_occ", "class": f"{r}.Sources.Constant", "parameters": {"k": 72.0}},
                {"id": "sp_unocc", "class": f"{r}.Sources.Constant", "parameters": {"k": 78.0}},
                {"id": "sel", "class": f"{r}.Switch"},
                {"id": "err", "class": f"{r}.Subtract"},
                {"id": "gain", "class": f"{r}.Gain", "parameters": {"k": 0.1}},
                {"id": "lim", "class": f"{r}.Limiter", "parameters": {"uMin": 0.2, "uMax": 1.0}},
            ],
            "connections": [
                {"from": "Occ", "to": "sel.u2"},
                {"from": "sp_occ", "to": "sel.u1"},
                {"from": "sp_unocc", "to": "sel.u3"},
                {"from": "Zone_Temp", "to": "err.u1"},
                {"from": "sel", "to": "err.u2"},
                {"from": "err", "to": "gain.u"},
                {"from": "gain", "to": "lim.u"},
                {"from": "lim", "to": "Damper_Cmd"},
            ],
        },
        subdir="g36",
    )
    write(
        "economizer_high_limit",
        {
            "name": "Economizer_High_Limit",
            "inputs": [
                {"name": "OAT_F", "type": "real", "default": 65.0},
                {"name": "High_Limit_F", "type": "real", "default": 75.0},
            ],
            "outputs": [{"name": "Economizer_OK", "type": "boolean"}],
            "blocks": [{"id": "lt", "class": f"{r}.Less"}],
            "connections": [
                {"from": "OAT_F", "to": "lt.u1"},
                {"from": "High_Limit_F", "to": "lt.u2"},
                {"from": "lt", "to": "Economizer_OK"},
            ],
        },
        subdir="g36",
    )
    write(
        "plant_enable",
        {
            "name": "Plant_Enable",
            "inputs": [
                {"name": "Enable_Schedule", "type": "boolean"},
                {"name": "Proof_of_Flow", "type": "boolean"},
                {"name": "Alarm", "type": "boolean", "default": False},
            ],
            "outputs": [{"name": "Plant_Enable", "type": "boolean"}],
            "blocks": [
                {"id": "nalm", "class": f"{lo}.Not"},
                {"id": "and1", "class": f"{lo}.And"},
                {"id": "and2", "class": f"{lo}.And"},
            ],
            "connections": [
                {"from": "Alarm", "to": "nalm.u"},
                {"from": "Enable_Schedule", "to": "and1.u1"},
                {"from": "Proof_of_Flow", "to": "and1.u2"},
                {"from": "and1", "to": "and2.u1"},
                {"from": "nalm", "to": "and2.u2"},
                {"from": "and2", "to": "Plant_Enable"},
            ],
        },
        subdir="g36",
    )
    write(
        "chiller_staging",
        {
            "name": "Chiller_Staging",
            "inputs": [
                {"name": "Load_Tons", "type": "real", "default": 250.0},
                {"name": "Chiller_Capacity", "type": "real", "default": 200.0},
            ],
            # Fractional capacity demand in chiller-equivalents, clamped to 1..4.
            # Not a stage count: integer staging needs a ceiling plus an
            # enable/disable (stage-up/stage-down) policy, which this example omits.
            "outputs": [{"name": "Chiller_Capacity_Demand", "type": "real"}],
            "blocks": [
                {"id": "div", "class": f"{r}.Division"},
                {"id": "lim", "class": f"{r}.Limiter", "parameters": {"uMin": 1.0, "uMax": 4.0}},
            ],
            "connections": [
                {"from": "Load_Tons", "to": "div.u1"},
                {"from": "Chiller_Capacity", "to": "div.u2"},
                {"from": "div", "to": "lim.u"},
                {"from": "lim", "to": "Chiller_Capacity_Demand"},
            ],
        },
        subdir="g36",
    )
    write(
        "boiler_staging",
        {
            "name": "Boiler_Staging",
            "inputs": [
                {"name": "Heating_Load", "type": "real", "default": 1500.0},
                {"name": "Boiler_Size", "type": "real", "default": 1000.0},
            ],
            "outputs": [{"name": "Boilers_On", "type": "real"}],
            "blocks": [
                {"id": "div", "class": f"{r}.Division"},
                {"id": "lim", "class": f"{r}.Limiter", "parameters": {"uMin": 1.0, "uMax": 3.0}},
            ],
            "connections": [
                {"from": "Heating_Load", "to": "div.u1"},
                {"from": "Boiler_Size", "to": "div.u2"},
                {"from": "div", "to": "lim.u"},
                {"from": "lim", "to": "Boilers_On"},
            ],
        },
        subdir="g36",
    )
    write(
        "duct_static_oat_reset",
        {
            "name": "G36_Duct_Static_OAT_Reset",
            "inputs": [{"name": "OAT_F", "type": "real", "default": 40.0}],
            "outputs": [{"name": "Duct_Static_SP", "type": "real"}],
            "blocks": [
                {
                    "id": "ln",
                    "class": f"{r}.Line",
                    "parameters": {"x1": 20.0, "x2": 70.0, "f1": 0.15, "f2": 0.05},
                },
            ],
            "connections": [{"from": "OAT_F", "to": "ln.u"}, {"from": "ln", "to": "Duct_Static_SP"}],
        },
        subdir="g36",
    )
    write(
        "economizer_free_cool",
        {
            "name": "Economizer_Free_Cooling",
            "inputs": [
                {"name": "OAT_F", "type": "real"},
                {"name": "RAT_F", "type": "real"},
            ],
            "outputs": [{"name": "Use_Economizer", "type": "boolean"}],
            "blocks": [
                {"id": "delta", "class": f"{r}.Sources.Constant", "parameters": {"k": 3.0}},
                {"id": "sub", "class": f"{r}.Subtract"},
                {"id": "lt", "class": f"{r}.Less"},
            ],
            "connections": [
                {"from": "RAT_F", "to": "sub.u1"},
                {"from": "delta", "to": "sub.u2"},
                {"from": "OAT_F", "to": "lt.u1"},
                {"from": "sub", "to": "lt.u2"},
                {"from": "lt", "to": "Use_Economizer"},
            ],
        },
        subdir="g36",
    )
    write(
        "min_outdoor_air_enable",
        {
            "name": "Min_Outdoor_Air_Enable",
            "inputs": [
                {"name": "Fan_Proof", "type": "boolean"},
                {"name": "Occ_Schedule", "type": "boolean"},
            ],
            "outputs": [{"name": "Min_OA_Damper", "type": "boolean"}],
            "blocks": [{"id": "and1", "class": f"{lo}.And"}],
            "connections": [
                {"from": "Fan_Proof", "to": "and1.u1"},
                {"from": "Occ_Schedule", "to": "and1.u2"},
                {"from": "and1", "to": "Min_OA_Damper"},
            ],
        },
        subdir="g36",
    )
    write(
        "vav_damper_min_flow",
        {
            "name": "VAV_Min_Flow_Enable",
            "inputs": [
                {"name": "Cooling_Request", "type": "boolean"},
                {"name": "Damper_Pos", "type": "real"},
            ],
            "outputs": [{"name": "Min_Flow_Enable", "type": "boolean"}],
            "blocks": [
                {"id": "min_pos", "class": f"{r}.Sources.Constant", "parameters": {"k": 0.3}},
                {"id": "ge", "class": f"{r}.GreaterEqual"},
                {"id": "and1", "class": f"{lo}.And"},
            ],
            "connections": [
                {"from": "Damper_Pos", "to": "ge.u1"},
                {"from": "min_pos", "to": "ge.u2"},
                {"from": "Cooling_Request", "to": "and1.u1"},
                {"from": "ge", "to": "and1.u2"},
                {"from": "and1", "to": "Min_Flow_Enable"},
            ],
        },
        subdir="g36",
    )

    psych = f"{CDL}.Psychrometrics"
    write(
        "psychrometrics_wetbulb",
        {
            "name": "psychrometrics_wetbulb",
            "inputs": [
                {"name": "TDryBul", "type": "real", "default": 302.55},
                {"name": "phi", "type": "real", "default": 0.5},
            ],
            "outputs": [{"name": "TWetBul", "type": "real"}],
            "blocks": [{"id": "wetBulPhi", "class": f"{psych}.WetBulb_TDryBulPhi"}],
            "connections": [
                {"from": "TDryBul", "to": "wetBulPhi.TDryBul"},
                {"from": "phi", "to": "wetBulPhi.phi"},
                {"from": "wetBulPhi.TWetBul", "to": "TWetBul"},
            ],
        },
    )
    write(
        "psychrometrics_dewpoint",
        {
            "name": "psychrometrics_dewpoint",
            "inputs": [
                {"name": "TDryBul", "type": "real", "default": 302.55},
                {"name": "phi", "type": "real", "default": 0.5},
            ],
            "outputs": [{"name": "TDewPoi", "type": "real"}],
            "blocks": [{"id": "dewBulPhi", "class": f"{psych}.DewPoint_TDryBulPhi"}],
            "connections": [
                {"from": "TDryBul", "to": "dewBulPhi.TDryBul"},
                {"from": "phi", "to": "dewBulPhi.phi"},
                {"from": "dewBulPhi.TDewPoi", "to": "TDewPoi"},
            ],
        },
    )
    write(
        "psychrometrics_enthalpy",
        {
            "name": "psychrometrics_enthalpy",
            "inputs": [
                {"name": "TDryBul", "type": "real", "default": 302.55},
                {"name": "phi", "type": "real", "default": 0.5},
            ],
            "outputs": [{"name": "h", "type": "real"}],
            "blocks": [{"id": "hBulPhi", "class": f"{psych}.SpecificEnthalpy_TDryBulPhi"}],
            "connections": [
                {"from": "TDryBul", "to": "hBulPhi.TDryBul"},
                {"from": "phi", "to": "hBulPhi.phi"},
                {"from": "hBulPhi.h", "to": "h"},
            ],
        },
    )
    write(
        "time_suppression",
        {
            "name": "G36_TimeSuppression",
            "inputs": [
                {"name": "TSet", "type": "real", "default": 295.15},
                {"name": "TZon", "type": "real", "default": 298.15},
            ],
            "outputs": [{"name": "yAftSup", "type": "boolean"}],
            "blocks": [
                {
                    "id": "timSup",
                    "class": "Buildings.Controls.OBC.ASHRAE.G36.Generic.TimeSuppression",
                }
            ],
            "connections": [
                {"from": "TSet", "to": "timSup.TSet"},
                {"from": "TZon", "to": "timSup.TZon"},
                {"from": "timSup.yAftSup", "to": "yAftSup"},
            ],
        },
        subdir="g36",
    )

    one_in = [
        ("reals_sin", f"{r}.Sin"),
        ("reals_cos", f"{r}.Cos"),
        ("reals_tan", f"{r}.Tan"),
        ("reals_asin", f"{r}.Asin"),
        ("reals_acos", f"{r}.Acos"),
        ("reals_atan", f"{r}.Atan"),
        ("reals_exp", f"{r}.Exp"),
        ("reals_log", f"{r}.Log"),
        ("reals_log10", f"{r}.Log10"),
        ("reals_sqrt", f"{r}.Sqrt"),
    ]
    for stem, cls in one_in:
        write(
            stem,
            {
                "name": stem,
                "inputs": [{"name": "u", "type": "real", "default": 0.5}],
                "outputs": [{"name": "y", "type": "real"}],
                "blocks": [{"id": "b1", "class": cls}],
                "connections": [{"from": "u", "to": "b1.u"}, {"from": "b1", "to": "y"}],
            },
        )
    write(
        "reals_atan2",
        {
            "name": "reals_atan2",
            "inputs": [
                {"name": "u1", "type": "real", "default": 1.0},
                {"name": "u2", "type": "real", "default": 2.0},
            ],
            "outputs": [{"name": "y", "type": "real"}],
            "blocks": [{"id": "b1", "class": f"{r}.Atan2"}],
            "connections": [
                {"from": "u1", "to": "b1.u1"},
                {"from": "u2", "to": "b1.u2"},
                {"from": "b1", "to": "y"},
            ],
        },
    )
    write(
        "reals_derivative",
        {
            "name": "reals_derivative",
            "inputs": [{"name": "u", "type": "real", "default": 1.0}],
            "outputs": [{"name": "y", "type": "real"}],
            "blocks": [
                {
                    "id": "der1",
                    "class": f"{r}.Derivative",
                    "parameters": {"y_start": 0},
                }
            ],
            "connections": [{"from": "u", "to": "der1.u"}, {"from": "der1", "to": "y"}],
        },
    )
    write(
        "logical_multi_or",
        {
            "name": "logical_multi_or",
            "inputs": [
                {"name": "u1", "type": "boolean", "default": True},
                {"name": "u2", "type": "boolean", "default": False},
            ],
            "outputs": [{"name": "y", "type": "boolean"}],
            "blocks": [
                {"id": "b1", "class": f"{lo}.MultiOr", "parameters": {"nin": 2}}
            ],
            "connections": [
                {"from": "u1", "to": "b1.u1"},
                {"from": "u2", "to": "b1.u2"},
                {"from": "b1", "to": "y"},
            ],
        },
    )

    def one_in(stem: str, cdl_class: str, params: dict, *, out_type: str = "real",
               in_type: str = "real", default: float | bool = 1.0) -> None:
        write(
            stem,
            {
                "name": stem,
                "inputs": [{"name": "u", "type": in_type, "default": default}],
                "outputs": [{"name": "y", "type": out_type}],
                "blocks": [{"id": "b1", "class": cdl_class, "parameters": params}],
                "connections": [{"from": "u", "to": "b1.u"}, {"from": "b1", "to": "y"}],
            },
        )

    one_in("reals_add_parameter", f"{r}.AddParameter", {"p": 0.5})
    one_in("reals_greater_threshold", f"{r}.GreaterThreshold", {"t": 2, "h": 1},
           out_type="boolean")
    one_in("reals_less_threshold", f"{r}.LessThreshold", {"t": 2, "h": 1}, out_type="boolean")
    two_in_one_out("reals_less", f"{r}.Less", out_type="boolean", in_type="real", params={"h": 1})
    one_in("reals_round", f"{r}.Round", {"n": 1}, default=2.46)
    one_in("conversion_real_to_integer", f"{conv}.RealToInteger", {}, default=-2.5)
    one_in("conversion_boolean_to_integer", f"{conv}.BooleanToInteger",
           {"integerTrue": 3, "integerFalse": -1}, in_type="boolean", default=True)
    for stem, cls in (("reals_multi_max", f"{r}.MultiMax"), ("reals_multi_min", f"{r}.MultiMin")):
        write(
            stem,
            {
                "name": stem,
                "inputs": [
                    {"name": f"u{i}", "type": "real", "default": float(i)} for i in (1, 2, 3)
                ],
                "outputs": [{"name": "y", "type": "real"}],
                "blocks": [{"id": "b1", "class": cls, "parameters": {"nin": 3}}],
                "connections": [{"from": f"u{i}", "to": f"b1.u{i}"} for i in (1, 2, 3)]
                + [{"from": "b1", "to": "y"}],
            },
        )
    one_in("integers_abs", f"{ing}.Abs", {}, default=-3.0)
    one_in("integers_add_parameter", f"{ing}.AddParameter", {"p": 5})
    for stem, cls in (
        ("integers_greater_threshold", "GreaterThreshold"),
        ("integers_greater_equal_threshold", "GreaterEqualThreshold"),
        ("integers_less_threshold", "LessThreshold"),
        ("integers_less_equal_threshold", "LessEqualThreshold"),
    ):
        one_in(stem, f"{ing}.{cls}", {"t": 2}, out_type="boolean")
    for stem, cls, out in (
        ("integers_equal", "Equal", "boolean"),
        ("integers_greater_equal", "GreaterEqual", "boolean"),
        ("integers_less", "Less", "boolean"),
        ("integers_less_equal", "LessEqual", "boolean"),
        ("integers_max", "Max", "real"),
        ("integers_min", "Min", "real"),
        ("integers_multiply", "Multiply", "real"),
    ):
        two_in_one_out(stem, f"{ing}.{cls}", out_type=out, in_type="real")
    write(
        "integers_multi_sum",
        {
            "name": "integers_multi_sum",
            "inputs": [{"name": f"u{i}", "type": "real", "default": float(i)} for i in (1, 2, 3)],
            "outputs": [{"name": "y", "type": "real"}],
            "blocks": [{"id": "b1", "class": f"{ing}.MultiSum", "parameters": {"nin": 3}}],
            "connections": [{"from": f"u{i}", "to": f"b1.u{i}"} for i in (1, 2, 3)]
            + [{"from": "b1", "to": "y"}],
        },
    )

    print(f"Wrote fixtures under {ROOT}")


if __name__ == "__main__":
    main()