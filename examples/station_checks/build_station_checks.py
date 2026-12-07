#!/usr/bin/env python3
"""Generate Workbench station-behavior check .bog files under bogs/."""

from __future__ import annotations

import argparse
from collections.abc import Callable
from pathlib import Path

from bog_builder import BogFolderBuilder
from bog_builder.cdl.compose import install_pid_loop

BOG_NAMES = (
    "pid_scaling",
    "pid_reset",
    "startup_oneshot_delay",
    "sample_trigger",
    "leadlag_reltime",
    "latch_pulse",
    "boolean_select",
)

# Disjoint handle namespaces so multiple .bog files can coexist in one station folder.
HANDLE_STRIDE = 0x1000
HANDLE_BASE_BY_NAME = {name: index * HANDLE_STRIDE for index, name in enumerate(BOG_NAMES)}

ROOT_FOLDER_BY_NAME = {
    "pid_scaling": "pid_scaling_check",
    "pid_reset": "pid_reset_check",
    "startup_oneshot_delay": "startup_oneshot_delay_check",
    "sample_trigger": "sample_trigger_check",
    "leadlag_reltime": "leadlag_reltime_check",
    "latch_pulse": "latch_pulse_check",
    "boolean_select": "boolean_select_check",
}

# CDL parameters of the loops that PyBog lowers in pid_scaling. yMin/yMax are
# LoopPoint's stock 0 to 100 so each loop can be compared with a stock reference.
PID_SCALING_CDL = {"k": 1.0, "Ti": 60.0, "yMin": 0.0, "yMax": 100.0}
# The same controller with the CDL default limits (yMin = 0, yMax = 1).
PID_LIMIT_CDL = {"k": 1.0, "Ti": 60.0, "reverseActing": False}
# Reference loops are set by hand, not converted: 1 repeat per minute.
PID_REFERENCE_KP = 1.0
PID_REFERENCE_KI = 1.0
PID_SETPOINT = 15.0
PID_CONTROLLED_VARIABLE = 20.0


def _p(prefix: str, name: str) -> str:
    return f"{prefix}{name}" if prefix else name


def populate_pid_scaling(builder: BogFolderBuilder, *, prefix: str = "") -> None:
    cv, sp = _p(prefix, "cv"), _p(prefix, "sp")
    builder.add_numeric_writable(sp, default_value=PID_SETPOINT, precision=2)
    builder.add_numeric_writable(cv, default_value=PID_CONTROLLED_VARIABLE, precision=2)

    def reference(name: str, *, swapped: bool = False) -> None:
        builder.add_loop_point(
            name,
            properties={
                "controlledVariable": {"value": PID_SETPOINT if swapped else PID_CONTROLLED_VARIABLE},
                "setpoint": {"value": PID_CONTROLLED_VARIABLE if swapped else PID_SETPOINT},
                "proportionalConstant": {"value": PID_REFERENCE_KP},
                "integralConstant": {"value": PID_REFERENCE_KI},
                "loopEnable": {"value": True},
            },
        )
        builder.add_link(cv, "out", name, "setpoint" if swapped else "controlledVariable")
        builder.add_link(sp, "out", name, "controlledVariable" if swapped else "setpoint")

    def lowered(name: str, cdl_parameters: dict) -> None:
        install_pid_loop(builder, name, cdl_parameters)
        builder.add_link(cv, "out", name, "controlledVariable")
        builder.add_link(sp, "out", name, "setpoint")

    def monitor(loop: str, point: str) -> None:
        builder.add_numeric_writable(_p(prefix, point), precision=4)
        builder.add_link(loop, "out", _p(prefix, point), "in16")

    # Direct pair: output rises while cv is above sp.
    lp_pybog = _p(prefix, "LoopPoint_Pybog_IC")
    lp_unit = _p(prefix, "LoopPoint_Unit_IC")
    lowered(lp_pybog, {**PID_SCALING_CDL, "reverseActing": False})
    reference(lp_unit)
    monitor(lp_pybog, "out_pybog_integral")
    monitor(lp_unit, "out_unit_integral_ref")

    # Reverse pair: output rises while cv is below sp. The reference is a stock
    # Direct loop with cv and sp swapped, so it does not use loopAction.
    lp_reverse = _p(prefix, "LoopPoint_Pybog_Reverse")
    lp_swapped = _p(prefix, "LoopPoint_Swapped_Ref")
    lowered(lp_reverse, {**PID_SCALING_CDL, "reverseActing": True})
    reference(lp_swapped, swapped=True)
    monitor(lp_reverse, "out_pybog_reverse")
    monitor(lp_swapped, "out_swapped_ref")

    lp_limit = _p(prefix, "LoopPoint_Pybog_Limit")
    lowered(lp_limit, PID_LIMIT_CDL)
    monitor(lp_limit, "out_pybog_limit")


def populate_pid_reset(builder: BogFolderBuilder, *, prefix: str = "") -> None:
    builder.add_numeric_writable(_p(prefix, "cv"), default_value=31.42, precision=2)
    builder.add_numeric_writable(_p(prefix, "sp"), default_value=15.0, precision=2)
    builder.add_boolean_writable(_p(prefix, "reset_int"), default_value=False)
    builder.add_numeric_writable(_p(prefix, "loop_out"), precision=4)

    lp = _p(prefix, "LoopPoint")
    builder.add_loop_point(
        lp,
        properties={
            "controlledVariable": {"value": 31.42},
            "setpoint": {"value": 15.0},
            "proportionalConstant": {"value": 1.0},
            "integralConstant": {"value": 0.1},
            "loopEnable": {"value": True},
        },
        actions={"resetIntegral": {}},
    )
    builder.add_link(_p(prefix, "cv"), "out", lp, "controlledVariable")
    builder.add_link(_p(prefix, "sp"), "out", lp, "setpoint")
    builder.add_link(_p(prefix, "reset_int"), "out", lp, "resetIntegral")
    builder.add_link(lp, "out", _p(prefix, "loop_out"), "in16")


def populate_startup_oneshot_delay(builder: BogFolderBuilder, *, prefix: str = "") -> None:
    builder.add_boolean_writable(_p(prefix, "start_signal"), default_value=True)
    builder.add_boolean_writable(_p(prefix, "out_one_shot"), default_value=False)
    builder.add_boolean_writable(_p(prefix, "out_boolean_delay"), default_value=False)

    one_shot = _p(prefix, "Start_OneShot")
    delay = _p(prefix, "Start_BooleanDelay")
    builder.add_one_shot(one_shot)
    builder.add_boolean_delay(delay, on_delay="3000", off_delay="3000")

    sig = _p(prefix, "start_signal")
    builder.add_link(sig, "out", one_shot, "in")
    builder.add_link(sig, "out", delay, "in")
    builder.add_link(one_shot, "out", _p(prefix, "out_one_shot"), "in16")
    builder.add_link(delay, "out", _p(prefix, "out_boolean_delay"), "in16")


def populate_sample_trigger(builder: BogFolderBuilder, *, prefix: str = "") -> None:
    builder.add_numeric_writable(_p(prefix, "pulse_count"), default_value=0.0, precision=0)
    builder.add_boolean_writable(_p(prefix, "last_pulse"), default_value=False)

    period = _p(prefix, "Sample_Period_10s")
    pulse = _p(prefix, "Sample_Pulse")
    counter = _p(prefix, "Pulse_Counter")
    builder.add_multi_vibrator(period, period_ms="10000")
    builder.add_one_shot(pulse)
    builder.add_counter(counter, count_increment=1.0)

    builder.add_link(period, "out", pulse, "in")
    builder.add_link(pulse, "out", counter, "countUp")
    builder.add_link(pulse, "out", _p(prefix, "last_pulse"), "in16")
    builder.add_link(counter, "out", _p(prefix, "pulse_count"), "in16")


def populate_leadlag_reltime(builder: BogFolderBuilder, *, prefix: str = "") -> None:
    builder.add_boolean_writable(_p(prefix, "enable_in"), default_value=True)
    builder.add_boolean_writable(_p(prefix, "feedback_in"), default_value=False)
    builder.add_boolean_writable(_p(prefix, "leadlag_out_a"), default_value=False)

    leadlag = _p(prefix, "LeadLag_RelTime_Probe")
    # outA..outD are used in examples/lead_lag_runtime_block_playground.py (golden XML).
    builder.add_lead_lag_runtime(
        leadlag,
        properties={
            "numberOutputs": 4,
            "maxRuntime": "90000",
            "feedbackDelay": "1000",
        },
    )
    builder.add_link(_p(prefix, "enable_in"), "out", leadlag, "in")
    builder.add_link(_p(prefix, "feedback_in"), "out", leadlag, "feedback")
    builder.add_link(leadlag, "outA", _p(prefix, "leadlag_out_a"), "in16")


def populate_latch_pulse(builder: BogFolderBuilder, *, prefix: str = "") -> None:
    builder.add_boolean_writable(_p(prefix, "set_u"), default_value=False)
    builder.add_boolean_writable(_p(prefix, "clear_in"), default_value=False)
    builder.add_boolean_writable(_p(prefix, "out_latch"), default_value=False)
    builder.add_boolean_writable(_p(prefix, "out_one_shot"), default_value=False)

    clear_not = _p(prefix, "clear_not")
    set_gate = _p(prefix, "set_gate")
    set_pulse = _p(prefix, "set_pulse")
    latch = _p(prefix, "Latch")
    builder.add_not(clear_not)
    builder.add_and(set_gate)
    builder.add_one_shot(set_pulse, properties={"time": "3000"})
    builder.add_boolean_latch(latch)

    builder.add_link(_p(prefix, "clear_in"), "out", clear_not, "in")
    builder.add_link(_p(prefix, "set_u"), "out", set_gate, "inA")
    builder.add_link(clear_not, "out", set_gate, "inB")
    builder.add_link(set_gate, "out", latch, "in")
    builder.add_link(_p(prefix, "set_u"), "out", set_pulse, "in")
    builder.add_link(set_pulse, "out", latch, "clock")
    builder.add_link(latch, "out", _p(prefix, "out_latch"), "in16")
    builder.add_link(set_pulse, "out", _p(prefix, "out_one_shot"), "in16")


def populate_boolean_select(builder: BogFolderBuilder, *, prefix: str = "") -> None:
    builder.add_boolean_writable(_p(prefix, "Input_A"), default_value=False)
    builder.add_boolean_writable(_p(prefix, "Input_B"), default_value=True)
    builder.add_boolean_writable(_p(prefix, "Input_C"), default_value=False)
    builder.add_numeric_writable(_p(prefix, "select_value"), default_value=1.0, precision=0)
    builder.add_boolean_writable(_p(prefix, "selected_out"), default_value=False)

    sel = _p(prefix, "Bool_Select")
    builder.add_boolean_select(sel, number_values=3)

    builder.add_link(_p(prefix, "Input_A"), "out", sel, "inA")
    builder.add_link(_p(prefix, "Input_B"), "out", sel, "inB")
    builder.add_link(_p(prefix, "Input_C"), "out", sel, "inC")
    # BooleanSelect.select expects StatusEnum (same as NumericSelect); auto-convert from numeric writable.
    builder.add_link(
        _p(prefix, "select_value"),
        "out",
        sel,
        "select",
        converter_type="conv:StatusNumericToStatusEnum",
    )
    builder.add_link(sel, "out", _p(prefix, "selected_out"), "in16")


_POPULATORS: dict[str, Callable[..., None]] = {
    "pid_scaling": populate_pid_scaling,
    "pid_reset": populate_pid_reset,
    "startup_oneshot_delay": populate_startup_oneshot_delay,
    "sample_trigger": populate_sample_trigger,
    "leadlag_reltime": populate_leadlag_reltime,
    "latch_pulse": populate_latch_pulse,
    "boolean_select": populate_boolean_select,
}


def _bog_path(out_dir: Path, name: str) -> Path:
    return out_dir / f"{name}.bog"


def build_single_check(out_dir: Path, check_name: str) -> Path:
    root = ROOT_FOLDER_BY_NAME[check_name]
    builder = BogFolderBuilder(
        root,
        debug=False,
        handle_base=HANDLE_BASE_BY_NAME[check_name],
        strict_link_validation=True,
    )
    _POPULATORS[check_name](builder)
    path = _bog_path(out_dir, check_name)
    builder.save(str(path))
    return path


def build_combined(out_dir: Path) -> Path:
    builder = BogFolderBuilder("station_checks_all", debug=False, strict_link_validation=True)
    for check_name in BOG_NAMES:
        folder = ROOT_FOLDER_BY_NAME[check_name]
        builder.start_sub_folder(folder)
        _POPULATORS[check_name](builder, prefix=f"{check_name}_")
        builder.end_sub_folder()
    path = out_dir / "station_checks_all.bog"
    builder.save(str(path))
    return path


def build_all(out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = [build_single_check(out_dir, name) for name in BOG_NAMES]
    paths.append(build_combined(out_dir))
    return paths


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
    for path in build_all(args.output_dir):
        print(path)


if __name__ == "__main__":
    main()