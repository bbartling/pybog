"""OpenModelica TimeTable sources for Round 2 bench models."""

from __future__ import annotations

from trajectories_r2 import to_logical_table, to_reals_table

SMOOTH = "Buildings.Controls.OBC.CDL.Types.Smoothness.ConstantSegments"
EXTRAP = "Buildings.Controls.OBC.CDL.Types.Extrapolation.HoldLastPoint"


def _period(points: list[tuple[float, float]]) -> float:
    return max(p[0] for p in points) + 1.0


def real_tt(name: str, points: list[tuple[float, float]], unit: str = "") -> str:
    table = to_reals_table(points)
    return (
        f"  Buildings.Controls.OBC.CDL.Reals.Sources.TimeTable {name}(\n"
        f"    {table},\n"
        f"    smoothness={SMOOTH},\n"
        f"    extrapolation={EXTRAP})"
    )


def bool_tt(name: str, points: list[tuple[float, bool]]) -> str:
    table = to_logical_table(points)
    period = _period([(p[0], float(p[1])) for p in points])
    return (
        f"  Buildings.Controls.OBC.CDL.Logical.Sources.TimeTable {name}(\n"
        f"    {table},\n"
        f"  final period={period})"
    )


def int_tt(name: str, points: list[tuple[float, int]]) -> str:
    rows = ";".join(f"{t},{v}" for t, v in points)
    period = _period([(p[0], float(p[1])) for p in points])
    return (
        f"  Buildings.Controls.OBC.CDL.Integers.Sources.TimeTable {name}(\n"
        f"    table=[{rows}],\n"
        f"  final period={period})"
    )