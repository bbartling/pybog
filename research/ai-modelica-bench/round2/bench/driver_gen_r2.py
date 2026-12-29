"""Generate Round 2 OpenModelica bench models (shared stimulus with reference runs)."""

from __future__ import annotations

from pathlib import Path

from config import BENCH_META, BLOCK, PACKAGE
import trajectories_r2 as traj

from bench.driver_gen import _bool_tt, _int_tt, _real_tt  # noqa: E402  (parent ai-modelica-bench)


def write_bench(task: str, destination: Path) -> Path:
    meta = BENCH_META[task]
    block = BLOCK[task]
    name = str(meta["bench"])
    pkg = PACKAGE

    if task == "T1":
        dev, nreq = traj.t1_duct_static(float(meta["stop"]))
        body = _bool_tt("uDevSta_src", dev) + ";\n" + _int_tt("nReq_src", nreq)
        connects = "  connect(uDevSta_src.y[1], dut.uDevSta);\n  connect(nReq_src.y[1], dut.nReq);\n"
        dut = f"  {pkg}.{block} dut;\n"
    elif task == "T2":
        uhea, ucoo, thea, tcoo = traj.t2_zone_supply(float(meta["stop"]))
        body = (
            _real_tt("uHea_src", uhea)
            + ";\n"
            + _real_tt("uCoo_src", ucoo)
            + ";\n"
            + _real_tt("THeaSet_src", thea, unit="K")
            + ";\n"
            + _real_tt("TCooSet_src", tcoo, unit="K")
        )
        connects = (
            "  connect(uHea_src.y[1], dut.uHea);\n"
            "  connect(uCoo_src.y[1], dut.uCoo);\n"
            "  connect(THeaSet_src.y[1], dut.THeaSet);\n"
            "  connect(TCooSet_src.y[1], dut.TCooSet);\n"
        )
        dut = f"  {pkg}.{block} dut;\n"
    elif task == "T3":
        tset, tzon = traj.t3_setpoint_suppression(float(meta["stop"]))
        body = _real_tt("TSet_src", tset, unit="K") + ";\n" + _real_tt("TZon_src", tzon, unit="K")
        connects = "  connect(TSet_src.y[1], dut.TSet);\n  connect(TZon_src.y[1], dut.TZon);\n"
        dut = f"  {pkg}.{block} dut;\n"
    elif task == "T4":
        t_out, _h_out, t_cut, _h_cut, u_fan, u_fre, u_od_min, u_od_max, u_rd_max, u_rd_min, u_rd_phy = (
            traj.t4_economizer_enable(float(meta["stop"]))
        )
        body = (
            _real_tt("TOut_src", t_out, unit="K")
            + ";\n"
            + _real_tt("TOutCut_src", t_cut, unit="K")
            + ";\n"
            + _bool_tt("u1SupFan_src", u_fan)
            + ";\n"
            + _int_tt("uFreProSta_src", u_fre)
            + ";\n"
            + _real_tt("uOutDam_min_src", u_od_min)
            + ";\n"
            + _real_tt("uOutDam_max_src", u_od_max)
            + ";\n"
            + _real_tt("uRetDam_max_src", u_rd_max)
            + ";\n"
            + _real_tt("uRetDam_min_src", u_rd_min)
            + ";\n"
            + _real_tt("uRetDamPhy_max_src", u_rd_phy)
        )
        connects = (
            "  connect(TOut_src.y[1], dut.TOut);\n"
            "  connect(TOutCut_src.y[1], dut.TOutCut);\n"
            "  connect(u1SupFan_src.y[1], dut.u1SupFan);\n"
            "  connect(uFreProSta_src.y[1], dut.uFreProSta);\n"
            "  connect(uOutDam_min_src.y[1], dut.uOutDam_min);\n"
            "  connect(uOutDam_max_src.y[1], dut.uOutDam_max);\n"
            "  connect(uRetDam_max_src.y[1], dut.uRetDam_max);\n"
            "  connect(uRetDam_min_src.y[1], dut.uRetDam_min);\n"
            "  connect(uRetDamPhy_max_src.y[1], dut.uRetDamPhy_max);\n"
        )
        dut = f"  {pkg}.{block} dut;\n"
    elif task == "T5":
        u_ava, u_stage, u_ope, u_sta_up, t_set, dp_set, t_sup, dp_loc, u_pla = traj.t5_chiller_stage_up(
            float(meta["stop"])
        )
        body = (
            _bool_tt("uAvaCur_src", u_ava)
            + ";\n"
            + _int_tt("uStage_src", u_stage)
            + ";\n"
            + _real_tt("uOpe_src", u_ope)
            + ";\n"
            + _real_tt("uStaUp_src", u_sta_up)
            + ";\n"
            + _real_tt("TChiWatSupSet_src", t_set, unit="K")
            + ";\n"
            + _real_tt("dpChiWatSet_src", dp_set)
            + ";\n"
            + _real_tt("TChiWatSup_src", t_sup, unit="K")
            + ";\n"
            + _real_tt("dpChiWat_src", dp_loc)
            + ";\n"
            + _bool_tt("uPla_src", u_pla)
        )
        connects = (
            "  connect(uAvaCur_src.y[1], dut.uAvaCur);\n"
            "  connect(uStage_src.y[1], dut.u);\n"
            "  connect(uOpe_src.y[1], dut.uOpe);\n"
            "  connect(uStaUp_src.y[1], dut.uStaUp);\n"
            "  connect(TChiWatSupSet_src.y[1], dut.TChiWatSupSet);\n"
            "  connect(dpChiWatSet_src.y[1], dut.dpChiWatSet_local);\n"
            "  connect(TChiWatSup_src.y[1], dut.TChiWatSup);\n"
            "  connect(dpChiWat_src.y[1], dut.dpChiWat_local);\n"
            "  connect(uPla_src.y[1], dut.uPla);\n"
        )
        dut = f"  {pkg}.{block} dut;\n"
    elif task == "T6":
        body = ""
        connects = ""
        dut = f"  {pkg}.{block} dut;\n"
    elif task == "T7":
        ena, f1, f2 = traj.t7_lead_lag(float(meta["stop"]))
        body = _bool_tt("uEna_src", ena) + ";\n" + _bool_tt("uFau1_src", f1) + ";\n" + _bool_tt("uFau2_src", f2)
        connects = (
            "  connect(uEna_src.y[1], dut.uEna);\n"
            "  connect(uFau1_src.y[1], dut.uFau1);\n"
            "  connect(uFau2_src.y[1], dut.uFau2);\n"
        )
        dut = f"  {pkg}.{block} dut(final leadInterval=120.0);\n"
    else:
        raise KeyError(task)

    stim = f"{body};\n" if body else ""
    text = (
        f"within {pkg};\n"
        f"model {name}\n"
        f"{dut}"
        f"{stim}"
        f"equation\n"
        f"{connects}"
        f"end {name};\n"
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(text, encoding="utf-8")
    return destination