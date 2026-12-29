"""Per-output kind, tolerance, unit and expected_key in requirement files."""

import json
from pathlib import Path

import pytest

from bog_builder.requirements import check_trace, load_requirements, validate_requirements

REPO = Path(__file__).resolve().parents[1]
RETURN_FAN = REPO / "examples" / "cdl_bogs" / "making_cdl" / "requirements" / "g36_return_fan.json"


def test_string_outputs_remain_backward_compatible(tmp_path: Path):
    path = tmp_path / "req.json"
    path.write_text(
        json.dumps(
            {
                "class": "Demo",
                "output_kind": "boolean",
                "outputs": ["seq.yA", "seq.yB"],
                "cases": [{"time": 0, "yA": True, "yB": False}],
            }
        ),
        encoding="utf-8",
    )
    spec = load_requirements(path)
    assert spec["outputs"] == ["seq.yA", "seq.yB"]
    assert spec["expected_names"] == ["yA", "yB"]
    assert all(item["kind"] == "boolean" for item in spec["output_specs"])


def test_duplicate_expected_key_rejected(tmp_path: Path):
    payload = {
        "class": "Demo",
        "outputs": [
            {"column": "seq.ySupFan", "expected_key": "yFan", "kind": "boolean"},
            {"column": "seq.yRetFan", "expected_key": "yFan", "kind": "boolean"},
        ],
        "cases": [{"time": 0, "yFan": False}],
    }
    with pytest.raises(ValueError, match="duplicate expected_key"):
        validate_requirements(payload, tmp_path / "req.json")


def test_ahu_return_fan_mixed_tolerances(tmp_path: Path):
    """G36 single-zone AHU return fan: boolean commands vs analog speed."""
    requirements = load_requirements(RETURN_FAN)
    trace = tmp_path / "trace.csv"
    trace.write_text(
        "time,seq.yRetFan,seq.y1RetFan,seq.y1ExhDam,seq.uSupFan_actual,seq.u1SupFan\n"
        "1.5,0.5,1,1,0.6,1\n"
        "3.5,0,0,0,0.2,0\n",
        encoding="utf-8",
    )
    typed = dict(requirements)
    typed["outputs"] = [
        {"column": "seq.y1RetFan", "expected_key": "y1RetFan", "kind": "boolean"},
        {"column": "seq.y1ExhDam", "expected_key": "y1ExhDam", "kind": "boolean"},
        {
            "column": "seq.yRetFan",
            "expected_key": "yRetFan",
            "kind": "real",
            "unit": "1",
            "tolerance": 0.001,
        },
    ]
    typed = validate_requirements(typed, RETURN_FAN)
    typed["cases"] = [requirements["cases"][1], requirements["cases"][3]]
    result = check_trace(typed, trace, "seq.yRetFan")
    assert result["status"] == "PASS"

    bad = tmp_path / "bad.csv"
    bad.write_text(
        "time,seq.yRetFan,seq.y1RetFan,seq.y1ExhDam,seq.uSupFan_actual,seq.u1SupFan\n"
        "1.5,0.9,1,1,0.6,1\n",
        encoding="utf-8",
    )
    fail = check_trace(typed, bad, "seq.yRetFan")
    assert fail["status"] == "FAIL"
    assert fail["failures"][0]["output"] == "yRetFan"