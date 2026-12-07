#!/usr/bin/env python3
"""Generate Workbench station-behavior check .bog files under bogs/."""

from __future__ import annotations

import argparse
from pathlib import Path

from bog_builder import BogFolderBuilder

BOG_NAMES = (
    "pid_scaling",
    "pid_reset",
    "startup_oneshot_delay",
    "sample_trigger",
    "leadlag_reltime",
    "latch_pulse",
    "boolean_select",
)

_PYBOG_PID_K = 1.0
_PYBOG_PID_TI_S = 60.0
_PYBOG_INTEGRAL = _PYBOG_PID_K / _PYBOG_PID_TI_S


def _bog_path(out_dir: Path, name: str) -> Path:
    return out_dir / f"{name}.bog"


def build_pid_scaling(out_dir: Path) -> Path:
    builder = BogFolderBuilder("pid_scaling_check", debug=False)
    builder.add_numeric_writable("sp", default_value=15.0, precision=2)
    builder.add_numeric_writable("cv", default_value=10.0, precision=2)
    builder.add_numeric_writable("out_pybog_integral", precision=4)
    builder.add_numeric_writable("out_unit_integral_ref", precision=4)

    lp_common = {
        "controlledVariable": {"value": 10.0},
        "setpoint": {"value": 15.0},
        "proportionalConstant": {"value": _PYBOG_PID_K},
        "loopEnable": {"value": True},
    }
    builder.add_loop_point(
        "LoopPoint_Pybog_IC",
        properties={**lp_common, "integralConstant": {"value": _PYBOG_INTEGRAL}},
    )
    builder.add_loop_point(
        "LoopPoint_Unit_IC",
        properties={**lp_common, "integralConstant": {"value": 1.0}},
    )

    for lp in ("LoopPoint_Pybog_IC", "LoopPoint_Unit_IC"):
        builder.add_link("cv", "out", lp, "controlledVariable")
        builder.add_link("sp", "out", lp, "setpoint")
    builder.add_link("LoopPoint_Pybog_IC", "out", "out_pybog_integral", "in16")
    builder.add_link("LoopPoint_Unit_IC", "out", "out_unit_integral_ref", "in16")

    path = _bog_path(out_dir, "pid_scaling")
    builder.save(str(path))
    return path


def build_pid_reset(out_dir: Path) -> Path:
    builder = BogFolderBuilder("pid_reset_check", debug=False)
    builder.add_numeric_writable("cv", default_value=31.42, precision=2)
    builder.add_numeric_writable("sp", default_value=15.0, precision=2)
    builder.add_boolean_writable("reset_int", default_value=False)
    builder.add_numeric_writable("loop_out", precision=4)

    builder.add_loop_point(
        "LoopPoint",
        properties={
            "controlledVariable": {"value": 31.42},
            "setpoint": {"value": 15.0},
            "proportionalConstant": {"value": 1.0},
            "integralConstant": {"value": 0.1},
            "loopEnable": {"value": True},
        },
        actions={"resetIntegral": {}},
    )
    builder.add_link("cv", "out", "LoopPoint", "controlledVariable")
    builder.add_link("sp", "out", "LoopPoint", "setpoint")
    builder.add_link("reset_int", "out", "LoopPoint", "resetIntegral")
    builder.add_link("LoopPoint", "out", "loop_out", "in16")

    path = _bog_path(out_dir, "pid_reset")
    builder.save(str(path))
    return path


def build_startup_oneshot_delay(out_dir: Path) -> Path:
    builder = BogFolderBuilder("startup_oneshot_delay_check", debug=False)
    # Fallback TRUE at station start (see boolean writable serialization).
    builder.add_boolean_writable("start_signal", default_value=True)
    builder.add_boolean_writable("out_one_shot", default_value=False)
    builder.add_boolean_writable("out_boolean_delay", default_value=False)

    builder.add_one_shot("Start_OneShot")
    builder.add_boolean_delay(
        "Start_BooleanDelay",
        on_delay="3000",
        off_delay="3000",
    )

    builder.add_link("start_signal", "out", "Start_OneShot", "in")
    builder.add_link("start_signal", "out", "Start_BooleanDelay", "in")
    builder.add_link("Start_OneShot", "out", "out_one_shot", "in16")
    builder.add_link("Start_BooleanDelay", "out", "out_boolean_delay", "in16")

    path = _bog_path(out_dir, "startup_oneshot_delay")
    builder.save(str(path))
    return path


def build_sample_trigger(out_dir: Path) -> Path:
    """Stock pulse chain for period 10 s; CDL export uses cdlSim:SampleTrigger (not saveable)."""
    builder = BogFolderBuilder("sample_trigger_check", debug=False)
    builder.add_numeric_writable("pulse_count", default_value=0.0, precision=0)
    builder.add_boolean_writable("last_pulse", default_value=False)

    # period 10 s, shift 0 — observable via MultiVibrator + OneShot (stock modules).
    builder.add_multi_vibrator("Sample_Period_10s", period_ms="10000")
    builder.add_one_shot("Sample_Pulse")
    builder.add_counter("Pulse_Counter", count_increment=1.0)

    builder.add_link("Sample_Period_10s", "out", "Sample_Pulse", "in")
    builder.add_link("Sample_Pulse", "out", "Pulse_Counter", "countUp")
    builder.add_link("Sample_Pulse", "out", "last_pulse", "in16")
    builder.add_link("Pulse_Counter", "out", "pulse_count", "in16")

    path = _bog_path(out_dir, "sample_trigger")
    builder.save(str(path))
    return path


def build_leadlag_reltime(out_dir: Path) -> Path:
    builder = BogFolderBuilder("leadlag_reltime_check", debug=False)
    builder.add_boolean_writable("enable_in", default_value=True)
    builder.add_boolean_writable("feedback_in", default_value=False)
    builder.add_boolean_writable("leadlag_out_a", default_value=False)

    builder.add_lead_lag_runtime(
        "LeadLag_RelTime_Probe",
        properties={
            "numberOutputs": 2,
            "maxRuntime": "90000",
            "feedbackDelay": "1000",
        },
    )
    builder.add_link("enable_in", "out", "LeadLag_RelTime_Probe", "in")
    builder.add_link("feedback_in", "out", "LeadLag_RelTime_Probe", "feedback")
    builder.add_link("LeadLag_RelTime_Probe", "outA", "leadlag_out_a", "in16")

    path = _bog_path(out_dir, "leadlag_reltime")
    builder.save(str(path))
    return path


def build_latch_pulse(out_dir: Path) -> Path:
    builder = BogFolderBuilder("latch_pulse_check", debug=False)
    builder.add_boolean_writable("set_u", default_value=False)
    builder.add_boolean_writable("clear_in", default_value=False)
    builder.add_boolean_writable("out_latch", default_value=False)
    builder.add_boolean_writable("out_one_shot", default_value=False)

    builder.add_not("clear_not")
    builder.add_and("set_gate")
    builder.add_one_shot("set_pulse", properties={"time": "3000"})
    builder.add_boolean_latch("Latch")

    builder.add_link("clear_in", "out", "clear_not", "in")
    builder.add_link("set_u", "out", "set_gate", "inA")
    builder.add_link("clear_not", "out", "set_gate", "inB")
    builder.add_link("set_gate", "out", "Latch", "in")
    builder.add_link("set_u", "out", "set_pulse", "in")
    builder.add_link("set_pulse", "out", "Latch", "clock")
    builder.add_link("Latch", "out", "out_latch", "in16")
    builder.add_link("set_pulse", "out", "out_one_shot", "in16")

    path = _bog_path(out_dir, "latch_pulse")
    builder.save(str(path))
    return path


def build_boolean_select(out_dir: Path) -> Path:
    builder = BogFolderBuilder("boolean_select_check", debug=False)
    builder.add_boolean_writable("Input_A", default_value=False)
    builder.add_boolean_writable("Input_B", default_value=True)
    builder.add_boolean_writable("Input_C", default_value=False)
    builder.add_numeric_writable("select_value", default_value=1.0, precision=0)
    builder.add_boolean_writable("selected_out", default_value=False)

    builder.add_boolean_select("Bool_Select", number_values=3)

    builder.add_link("Input_A", "out", "Bool_Select", "inA")
    builder.add_link("Input_B", "out", "Bool_Select", "inB")
    builder.add_link("Input_C", "out", "Bool_Select", "inC")
    builder.add_link("select_value", "out", "Bool_Select", "select")
    builder.add_link("Bool_Select", "out", "selected_out", "in16")

    path = _bog_path(out_dir, "boolean_select")
    builder.save(str(path))
    return path


_BUILDERS = {
    "pid_scaling": build_pid_scaling,
    "pid_reset": build_pid_reset,
    "startup_oneshot_delay": build_startup_oneshot_delay,
    "sample_trigger": build_sample_trigger,
    "leadlag_reltime": build_leadlag_reltime,
    "latch_pulse": build_latch_pulse,
    "boolean_select": build_boolean_select,
}


def build_all(out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    return [_BUILDERS[name](out_dir) for name in BOG_NAMES]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "-o",
        "--output-dir",
        type=Path,
        default=Path(__file__).resolve().parent / "bogs",
        help="Directory for generated .bog files",
    )
    args = parser.parse_args()
    paths = build_all(args.output_dir)
    for path in paths:
        print(path)


if __name__ == "__main__":
    main()