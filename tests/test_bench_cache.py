"""AI Modelica bench Round 2 reference trajectory cache keys."""

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
_ROUND2_BENCH = REPO / "research" / "ai-modelica-bench" / "round2" / "bench"
if str(_ROUND2_BENCH) not in sys.path:
    sys.path.insert(0, str(_ROUND2_BENCH))

from cache import reference_trajectory_cache_key  # noqa: E402

REFERENCE = REPO / "research" / "ai-modelica-bench" / "round2" / "reference"


def test_cache_key_changes_when_reference_source_changes(tmp_path: Path):
    pkg = tmp_path / "AIBenchR2"
    pkg.mkdir(parents=True)
    block = pkg / "DuctStaticTrimRespond.mo"
    block.write_text("model DuctStaticTrimRespond\nend DuctStaticTrimRespond;\n", encoding="utf-8")
    key_a = reference_trajectory_cache_key(tmp_path, "T1")
    block.write_text(
        "model DuctStaticTrimRespond\n  parameter Real k=1;\nend DuctStaticTrimRespond;\n",
        encoding="utf-8",
    )
    key_b = reference_trajectory_cache_key(tmp_path, "T1")
    assert key_a != key_b
    assert key_a.startswith("T1:")
    assert key_b.startswith("T1:")


def test_stable_key_for_pinned_reference():
    key = reference_trajectory_cache_key(REFERENCE, "T1")
    assert key == reference_trajectory_cache_key(REFERENCE, "T1")
    assert len(key.split(":", 1)[1]) == 64