"""Requirement checks use the requirement file, not a generated archive."""

from pathlib import Path

from bog_builder.requirements import check_trace, load_requirements

REPO = Path(__file__).resolve().parents[1]
REQ = REPO / "examples" / "cdl_bogs" / "making_cdl" / "requirements" / "zone_cooling_thermostat.json"


def test_requirement_file_has_independent_cases():
    requirements = load_requirements(REQ)
    assert requirements["class"] == "PyBogExamples.ZoneCoolingThermostat"
    assert any(case["yCool"] is True for case in requirements["cases"])
    assert any(case["yCool"] is False for case in requirements["cases"])


def test_trace_mismatch_fails(tmp_path: Path):
    requirements = load_requirements(REQ)
    trace = tmp_path / "trace.csv"
    trace.write_text("time,seq.yCool,seq.TZon\n0.5,1,75\n", encoding="utf-8")
    result = check_trace(requirements, trace, "seq.yCool")
    assert result["status"] == "FAIL"
    assert result["failures"]