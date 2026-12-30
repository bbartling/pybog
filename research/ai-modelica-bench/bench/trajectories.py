"""Deterministic stimulus trajectories for the benchmark (seeded, documented in task specs)."""

from __future__ import annotations

import random


def _seed(tag: int) -> random.Random:
    return random.Random(tag)


def t1_duct_static(
    stop: float = 10800.0,
) -> tuple[list[tuple[float, bool]], list[tuple[float, int]]]:
    dev: list[tuple[float, bool]] = [(0.0, False), (600.0, True)]
    nreq: list[tuple[float, int]] = [(0.0, 0), (2400.0, 4), (4200.0, 0), (6000.0, 7), (8400.0, 1)]
    dev.append((stop, True))
    nreq.append((stop, nreq[-1][1]))
    return dev, nreq


def t2_zone_supply(
    stop: float = 7200.0,
) -> tuple[
    list[tuple[float, float]],
    list[tuple[float, float]],
    list[tuple[float, float]],
    list[tuple[float, float]],
]:
    u_hea: list[tuple[float, float]] = [(0.0, 0.0), (1800.0, 0.35), (3600.0, 0.0), (5400.0, 0.72)]
    u_coo: list[tuple[float, float]] = [(0.0, 0.0), (900.0, 0.0), (2700.0, 0.55), (4500.0, 0.2), (6300.0, 0.88)]
    t_hea: list[tuple[float, float]] = [(0.0, 294.15), (stop, 293.15)]
    t_coo: list[tuple[float, float]] = [(0.0, 297.15), (stop, 298.65)]
    for series in (u_hea, u_coo, t_hea, t_coo):
        series.append((stop, series[-1][1]))
    return u_hea, u_coo, t_hea, t_coo


def t3_setpoint_suppression(stop: float = 5400.0) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
    t_set: list[tuple[float, float]] = [
        (0.0, 297.15),
        (600.0, 297.15),
        (1200.0, 299.65),
        (3600.0, 299.65),
        (4200.0, 295.15),
    ]
    t_zon: list[tuple[float, float]] = [(0.0, 296.5), (stop, 296.8)]
    t_set.append((stop, t_set[-1][1]))
    t_zon.append((stop, t_zon[-1][1]))
    return t_set, t_zon


def t4_economizer_enable(
    stop: float = 7200.0,
) -> tuple[
    list[tuple[float, float]],
    list[tuple[float, float]],
    list[tuple[float, float]],
    list[tuple[float, float]],
    list[tuple[float, bool]],
    list[tuple[float, int]],
    list[tuple[float, float]],
    list[tuple[float, float]],
    list[tuple[float, float]],
    list[tuple[float, float]],
    list[tuple[float, float]],
]:
    t_out: list[tuple[float, float]] = [
        (0.0, 280.15),
        (900.0, 285.15),
        (2400.0, 291.15),
        (4200.0, 278.15),
        (6000.0, 293.15),
    ]
    h_out: list[tuple[float, float]] = [(0.0, 45e3)]
    t_cut: list[tuple[float, float]] = [(0.0, 291.15)]
    h_cut: list[tuple[float, float]] = [(0.0, 55e3)]
    u_fan: list[tuple[float, bool]] = [(0.0, True)]
    u_fre: list[tuple[float, int]] = [(0.0, 0)]
    u_od_min: list[tuple[float, float]] = [(0.0, 0.15)]
    u_od_max: list[tuple[float, float]] = [(0.0, 1.0)]
    u_rd_max: list[tuple[float, float]] = [(0.0, 1.0)]
    u_rd_min: list[tuple[float, float]] = [(0.0, 0.0)]
    u_rd_phy_max: list[tuple[float, float]] = [(0.0, 1.0)]
    for lst in (t_out, h_out, t_cut, h_cut, u_fre, u_od_min, u_od_max, u_rd_max, u_rd_min, u_rd_phy_max):
        lst.append((stop, lst[-1][1]))
    u_fan.append((stop, True))
    return t_out, h_out, t_cut, h_cut, u_fan, u_fre, u_od_min, u_od_max, u_rd_max, u_rd_min, u_rd_phy_max


def t5_chiller_stage_up(
    stop: float = 14400.0,
) -> tuple[
    list[tuple[float, bool]],
    list[tuple[float, int]],
    list[tuple[float, float]],
    list[tuple[float, float]],
    list[tuple[float, float]],
    list[tuple[float, float]],
    list[tuple[float, float]],
    list[tuple[float, float]],
    list[tuple[float, bool]],
]:
    rng = _seed(0xA1B2005)
    u_ava: list[tuple[float, bool]] = [(0.0, True)]
    u_stage: list[tuple[float, int]] = [(0.0, 0)]
    u_ope: list[tuple[float, float]] = [(0.0, 0.2), (300.0, 0.85)]
    u_sta_up: list[tuple[float, float]] = [(0.0, 0.8)]
    t_sup_set: list[tuple[float, float]] = [(0.0, 273.15 + 14.0)]
    dp_set: list[tuple[float, float]] = [(0.0, 65 * 6895.0)]
    t_sup_series: list[tuple[float, float]] = [(0.0, 273.15 + 16.0), (600.0, 273.15 + 17.5), (1800.0, 273.15 + 13.0)]
    dp_series: list[tuple[float, float]] = [(0.0, 63 * 6895.0), (600.0, 61 * 6895.0), (1800.0, 66 * 6895.0)]
    u_pla: list[tuple[float, bool]] = [(0.0, False), (300.0, True)]
    t_loop = 1800.0
    while t_loop < stop:
        t_loop += 900.0
        if t_loop > stop:
            break
        t_sup_series.append((t_loop, 273.15 + 14.0 + rng.uniform(-2, 3)))
        dp_series.append((t_loop, (62 + rng.uniform(-2, 2)) * 6895.0))
        u_ope.append((t_loop, max(0.72, min(0.98, 0.85 + rng.uniform(-0.08, 0.08)))))
    for lst in (u_ava, u_stage, u_ope, u_sta_up, t_sup_set, dp_set, t_sup_series, dp_series, u_pla):
        lst.append((stop, lst[-1][1]))
    return u_ava, u_stage, u_ope, u_sta_up, t_sup_set, dp_set, t_sup_series, dp_series, u_pla


def t7_lead_lag(stop: float = 1200.0) -> tuple[
    list[tuple[float, bool]],
    list[tuple[float, bool]],
    list[tuple[float, bool]],
]:
    return (
        [(0.0, True), (stop, True)],
        [(0.0, False), (400.0, False), (700.0, True), (900.0, False), (stop, False)],
        [(0.0, False), (500.0, True), (600.0, False), (stop, False)],
    )


def to_reals_table(points: list[tuple[float, float]]) -> str:
    rows = ";".join(f"{t},{v}" for t, v in points)
    return f"table=[{rows}]"


def to_logical_table(points: list[tuple[float, bool]]) -> str:
    rows = ";".join(f"{t},{1 if v else 0}" for t, v in points)
    return f"table=[{rows}]"