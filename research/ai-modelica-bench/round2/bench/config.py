"""Round 2 benchmark task metadata (re-exported by driver_gen and score_r2)."""

from __future__ import annotations

TASK_IDS: tuple[str, ...] = ("T1", "T2", "T3", "T4", "T5", "T6", "T7")

BLOCK: dict[str, str] = {
    "T1": "DuctStaticTrimRespond",
    "T2": "ZoneSupplyTemperature",
    "T3": "SetpointTimeSuppression",
    "T4": "EconomizerDamperEnable",
    "T5": "ChillerStageUp",
    "T6": "EconomizerOutdoorAirCutoff",
    "T7": "LeadLagPumps",
}

BENCH_META: dict[str, dict[str, float | str]] = {
    "T1": {"bench": "T1DuctStaticTrimRespondBench", "stop": 10800.0, "intervals": 1080},
    "T2": {"bench": "T2ZoneSupplyTemperatureBench", "stop": 7200.0, "intervals": 720},
    "T3": {"bench": "T3SetpointTimeSuppressionBench", "stop": 5400.0, "intervals": 540},
    "T4": {"bench": "T4EconomizerDamperEnableBench", "stop": 7200.0, "intervals": 720},
    "T5": {"bench": "T5ChillerStageUpBench", "stop": 14400.0, "intervals": 1440},
    "T6": {"bench": "T6EconomizerOutdoorAirCutoffBench", "stop": 60.0, "intervals": 6},
    "T7": {"bench": "T7LeadLagPumpsBench", "stop": 1200.0, "intervals": 120},
}

PACKAGE = "AIBenchR2"