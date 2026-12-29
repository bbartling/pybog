"""Round 2 behavioral tolerances (S4); uses parent metrics.evaluate_task."""

from __future__ import annotations

from typing import Any

from bench.metrics import evaluate_task  # parent package

TASK_TOLERANCES: dict[str, dict[str, Any]] = {
    "T1": {
        "outputs": ["ySet"],
        "signals": {"ySet": {"type": "real", "span": 333.0, "nrmse_max": 0.02, "max_abs": 5.0}},
    },
    "T2": {
        "outputs": ["TSupHeaEcoSet", "TSupCooSet"],
        "signals": {
            "TSupHeaEcoSet": {"type": "real", "span": 14.0, "nrmse_max": 0.02, "max_abs": 0.35},
            "TSupCooSet": {"type": "real", "span": 14.0, "nrmse_max": 0.02, "max_abs": 0.35},
        },
    },
    "T3": {
        "outputs": ["yAftSup"],
        "signals": {
            "yAftSup": {"type": "discrete", "agreement_min": 0.98, "edge_timing_max": 180.0},
        },
    },
    "T4": {
        "outputs": ["yOutDam_max", "yRetDam_min", "yRetDam_max"],
        "signals": {
            "yOutDam_max": {"type": "real", "span": 1.0, "nrmse_max": 0.03, "max_abs": 0.08},
            "yRetDam_min": {"type": "real", "span": 1.0, "nrmse_max": 0.03, "max_abs": 0.08},
            "yRetDam_max": {"type": "real", "span": 1.0, "nrmse_max": 0.03, "max_abs": 0.08},
        },
    },
    "T5": {
        "outputs": ["yStaUp"],
        "signals": {
            "yStaUp": {"type": "discrete", "agreement_min": 0.97, "edge_timing_max": 120.0},
        },
    },
    "T6": {
        "outputs": ["TCut"],
        "signals": {
            "TCut": {"type": "real", "span": 20.0, "nrmse_max": 0.001, "max_abs": 0.05},
        },
    },
    "T7": {
        "outputs": ["yPum1", "yPum2"],
        "signals": {
            "yPum1": {"type": "discrete", "agreement_min": 0.99, "edge_timing_max": 5.0},
            "yPum2": {"type": "discrete", "agreement_min": 0.99, "edge_timing_max": 5.0},
        },
    },
}

__all__ = ["TASK_TOLERANCES", "evaluate_task"]