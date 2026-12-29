"""Generate OpenModelica bench models with seeded trajectories."""

from __future__ import annotations

from pathlib import Path

from bench import trajectories as traj

SMOOTH = "Buildings.Controls.OBC.CDL.Types.Smoothness.ConstantSegments"
EXTRAP = "Buildings.Controls.OBC.CDL.Types.Extrapolation.HoldLastPoint"


def _period(points: list[tuple[float, float]]) -> float:
    return max(p[0] for p in points) + 1.0


def _real_tt(name: str, points: list[tuple[float, float]], unit: str = "") -> str:
    table = traj.to_reals_table(points)
    u = f', quantity="Temperature"' if unit == "K" else ""
    return (
        f"  Buildings.Controls.OBC.CDL.Reals.Sources.TimeTable {name}(\n"
        f"    {table},\n"
        f"    smoothness={SMOOTH},\n"
        f"    extrapolation={EXTRAP})"
    )


def _bool_tt(name: str, points: list[tuple[float, bool]]) -> str:
    table = traj.to_logical_table(points)
    period = _period([(p[0], float(p[1])) for p in points])
    return (
        f"  Buildings.Controls.OBC.CDL.Logical.Sources.TimeTable {name}(\n"
        f"    {table},\n"
        f"  final period={period})"
    )


def _int_tt(name: str, points: list[tuple[float, int]]) -> str:
    rows = ";".join(f"{t},{v}" for t, v in points)
    period = _period([(p[0], float(p[1])) for p in points])
    return (
        f"  Buildings.Controls.OBC.CDL.Integers.Sources.TimeTable {name}(\n"
        f"    table=[{rows}],\n"
        f"  final period={period})"
    )


BENCH_META: dict[str, dict[str, float | str]] = {
    "T1": {"bench": "T1CoolingEnableBench", "stop": 7200, "intervals": 720},
    "T2": {"bench": "T2PumpMinOnOffBench", "stop": 3600, "intervals": 360},
    "T3": {"bench": "T3DuctStaticTrimRespondBench", "stop": 10800, "intervals": 1080},
    "T4": {"bench": "T4SupplyAirTempResetBench", "stop": 7200, "intervals": 720},
    "T5": {"bench": "T5ChillerStaging2Bench", "stop": 14400, "intervals": 1440},
    "T6": {"bench": "T6LeadLagPumpsBench", "stop": 1200, "intervals": 120},
}

BLOCK: dict[str, str] = {
    "T1": "CoolingEnable",
    "T2": "PumpMinOnOff",
    "T3": "DuctStaticTrimRespond",
    "T4": "SupplyAirTempReset",
    "T5": "ChillerStaging2",
    "T6": "LeadLagPumps",
}


def write_bench(task: str, destination: Path) -> Path:
    meta = BENCH_META[task]
    block = BLOCK[task]
    name = str(meta["bench"])
    if task == "T1":
        body = _real_tt("TOut_src", traj.t1_tout())
        connects = "  connect(TOut_src.y[1], dut.TOut);\n"
        extra = ""
    elif task == "T2":
        body = _bool_tt("uReq_src", traj.t2_ureq())
        connects = "  connect(uReq_src.y[1], dut.uReq);\n"
        extra = ""
    elif task == "T3":
        dev, nreq = traj.t3_inputs()
        body = _bool_tt("uDevSta_src", dev) + ";\n" + _int_tt("nReq_src", nreq)
        connects = "  connect(uDevSta_src.y[1], dut.uDevSta);\n  connect(nReq_src.y[1], dut.nReq);\n"
        extra = ""
    elif task == "T4":
        tout, dem = traj.t4_inputs()
        body = _real_tt("TOut_src", tout) + ";\n" + _real_tt("uCooDem_src", dem)
        connects = "  connect(TOut_src.y[1], dut.TOut);\n  connect(uCooDem_src.y[1], dut.uCooDem);\n"
        extra = ""
    elif task == "T5":
        ena, plr = traj.t5_inputs()
        body = _bool_tt("uEna_src", ena) + ";\n" + _real_tt("uPlr_src", plr)
        connects = "  connect(uEna_src.y[1], dut.uEna);\n  connect(uPlr_src.y[1], dut.uPlr);\n"
        extra = ""
    elif task == "T6":
        ena, f1, f2 = traj.t6_inputs()
        body = (
            _bool_tt("uEna_src", ena)
            + ";\n"
            + _bool_tt("uFau1_src", f1)
            + ";\n"
            + _bool_tt("uFau2_src", f2)
        )
        connects = (
            "  connect(uEna_src.y[1], dut.uEna);\n"
            "  connect(uFau1_src.y[1], dut.uFau1);\n"
            "  connect(uFau2_src.y[1], dut.uFau2);\n"
        )
        extra = ""
    else:
        raise KeyError(task)

    dut_mod = f"  AIBench.{block} dut(final leadInterval=120.0);\n" if task == "T6" else f"  AIBench.{block} dut;\n"
    text = (
        f"within AIBench;\n"
        f"model {name}\n"
        f"{dut_mod}"
        f"{body};\n"
        f"equation\n"
        f"{connects}"
        f"{extra}"
        f"end {name};\n"
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(text, encoding="utf-8")
    return destination