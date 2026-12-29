"""Deterministic input trajectories for benchmark simulation (seeded)."""

from __future__ import annotations

import random
from typing import Any


def _seed(tag: int) -> random.Random:
    return random.Random(tag)


def t1_tout(stop: float = 7200.0, step: float = 10.0) -> list[tuple[float, float]]:
    rng = _seed(0xA1B001)
    pts: list[tuple[float, float]] = [(0.0, 288.0)]
    t = 0.0
    while t < stop:
        t += step * (1 + rng.randint(0, 3))
        if t > stop:
            break
        span = 286.0 + rng.random() * 8.0
        pts.append((t, span))
    pts.append((stop, pts[-1][1]))
    return pts


def t2_ureq(stop: float = 3600.0, step: float = 10.0) -> list[tuple[float, bool]]:
    rng = _seed(0xA1B002)
    pts: list[tuple[float, bool]] = [(0.0, False)]
    state = False
    t = 0.0
    while t < stop:
        t += step * rng.randint(2, 12)
        if t > stop:
            break
        if rng.random() < 0.45:
            state = not state
        pts.append((t, state))
    pts.append((stop, pts[-1][1]))
    return pts


def t3_inputs(stop: float = 10800.0, step: float = 10.0) -> tuple[list[tuple[float, bool]], list[tuple[float, int]]]:
    rng = _seed(0xA1B003)
    dev: list[tuple[float, bool]] = [(0.0, False), (600.0, True)]
    nreq: list[tuple[float, int]] = [(0.0, 0)]
    t = 600.0
    n = 0
    while t < stop:
        t += step * rng.randint(6, 18)
        if t > stop:
            break
        if rng.random() < 0.08:
            n = max(0, n + rng.randint(-1, 3))
        nreq.append((t, n))
    nreq.append((stop, nreq[-1][1]))
    dev.append((stop, True))
    return dev, nreq


def t4_inputs(stop: float = 7200.0, step: float = 10.0) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
    rng = _seed(0xA1B004)
    tout: list[tuple[float, float]] = [(0.0, 288.0)]
    dem: list[tuple[float, float]] = [(0.0, 0.0)]
    t = 0.0
    while t < stop:
        t += step * rng.randint(3, 10)
        if t > stop:
            break
        tout.append((t, 287.0 + rng.random() * 8.0))
        dem.append((t, max(0.0, min(1.0, rng.random() ** rng.uniform(0.5, 1.5)))))
    tout.append((stop, tout[-1][1]))
    dem.append((stop, dem[-1][1]))
    return tout, dem


def t5_inputs(stop: float = 14400.0, step: float = 10.0) -> tuple[list[tuple[float, bool]], list[tuple[float, float]]]:
    rng = _seed(0xA1B005)
    ena: list[tuple[float, bool]] = [(0.0, False), (300.0, True)]
    plr: list[tuple[float, float]] = [(0.0, 0.2), (300.0, 0.5)]
    t = 300.0
    level = 0.5
    while t < stop:
        t += step * rng.randint(5, 20)
        if t > stop:
            break
        level = max(0.15, min(0.98, level + rng.uniform(-0.12, 0.12)))
        plr.append((t, level))
    plr.append((stop, plr[-1][1]))
    ena.append((stop, True))
    return ena, plr


def t6_inputs(stop: float = 1200.0) -> tuple[list[tuple[float, bool]], list[tuple[float, bool]], list[tuple[float, bool]]]:
    rng = _seed(0xA1B006)
    ena = [(0.0, True)]
    f1 = [(0.0, False), (400.0, False), (700.0, True), (900.0, False)]
    f2 = [(0.0, False), (500.0, True), (600.0, False)]
    ena.append((stop, True))
    f1.append((stop, f1[-1][1]))
    f2.append((stop, f2[-1][1]))
    return ena, f1, f2


def to_reals_table(points: list[tuple[float, Any]]) -> str:
    rows = ";".join(f"{t},{v}" for t, v in points)
    return f"table=[{rows}]"


def to_logical_table(points: list[tuple[float, bool]]) -> str:
    rows = ";".join(f"{t},{1 if v else 0}" for t, v in points)
    return f"table=[{rows}]"