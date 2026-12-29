"""AI Modelica bench reference trajectory cache keys."""

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
_BENCH = REPO / "research" / "ai-modelica-bench"
if str(_BENCH) not in sys.path:
    sys.path.insert(0, str(_BENCH))

from bench.score import reference_trajectory_cache_key  # noqa: E402

REFERENCE = REPO / "research" / "ai-modelica-bench" / "reference"


def test_cache_key_changes_when_reference_source_changes(tmp_path: Path):
    ref = tmp_path / "reference"
    aibench = ref / "AIBench"
    aibench.mkdir(parents=True)
    block = aibench / "CoolingEnable.mo"
    block.write_text("model CoolingEnable\nend CoolingEnable;\n", encoding="utf-8")
    key_a = reference_trajectory_cache_key(ref, "T1")
    block.write_text("model CoolingEnable\n  parameter Real k=1;\nend CoolingEnable;\n", encoding="utf-8")
    key_b = reference_trajectory_cache_key(ref, "T1")
    assert key_a != key_b
    assert key_a.startswith("T1:")
    assert key_b.startswith("T1:")


def test_stable_key_for_pinned_reference():
    key = reference_trajectory_cache_key(REFERENCE, "T1")
    assert key == reference_trajectory_cache_key(REFERENCE, "T1")
    assert len(key.split(":", 1)[1]) == 64