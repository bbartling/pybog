"""Requirement checks use the requirement file, not a generated archive."""

from pathlib import Path

from bog_builder.requirements import check_trace, load_requirements

REPO = Path(__file__).resolve().parents[1]
REQ = REPO / "examples" / "cdl_bogs" / "making_cdl" / "requirements" / "exhaust_fan_enable.json"


def test_requirement_file_has_independent_cases():
    requirements = load_requirements(REQ)
    assert requirements["class"] == "PyBogExamples.ExhaustFanEnable"
    assert any(case["yFan"] is True for case in requirements["cases"])
    assert any(case["yFan"] is False for case in requirements["cases"])


def test_trace_mismatch_fails(tmp_path: Path):
    requirements = load_requirements(REQ)
    trace = tmp_path / "trace.csv"
    trace.write_text("time,seq.yFan,seq.TZon,seq.uOcc\n0.5,1,75,1\n", encoding="utf-8")
    result = check_trace(requirements, trace, "seq.yFan")
    assert result["status"] == "FAIL"
    assert result["failures"]
