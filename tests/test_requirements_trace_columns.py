"""Engineering-mode trace column resolution (#139)."""

from pathlib import Path

from bog_builder.engineering import controller_connectors_from_init
from bog_builder.requirements import check_trace


def _fan_requirements(**overrides):
    base = {
        "class": "Fan",
        "outputs": ["yFan"],
        "cases": [{"time": 0, "yFan": True}],
    }
    base.update(overrides)
    return base


def test_rejects_unrelated_expected_column(tmp_path: Path):
    trace = tmp_path / "trace.csv"
    trace.write_text("time,expected.yFan,seq.yFan\n0,1,0\n", encoding="utf-8")
    req = _fan_requirements(outputs=["expected.yFan"])
    result = check_trace(
        req,
        trace,
        "expected.yFan",
        engineering_mode=True,
        driver="seq",
        controller_outputs=frozenset({"yFan"}),
        controller_inputs=frozenset({"uIn"}),
    )
    assert result["status"] == "FAIL"
    assert "driver" in result["diagnostics"]


def test_ambiguous_columns_rejected(tmp_path: Path):
    trace = tmp_path / "trace.csv"
    trace.write_text("time,expected.yFan,seq.yFan\n0,1,0\n", encoding="utf-8")
    req = _fan_requirements(outputs=["yFan"])
    result = check_trace(
        req,
        trace,
        "seq.yFan",
        engineering_mode=True,
        driver="seq",
        controller_outputs=frozenset({"yFan"}),
        controller_inputs=frozenset(),
    )
    assert result["status"] == "FAIL"
    assert "ambiguous" in result["diagnostics"]


def test_wrong_seq_output_fails_not_false_pass(tmp_path: Path):
    trace = tmp_path / "trace.csv"
    trace.write_text("time,seq.yFan\n0,0\n", encoding="utf-8")
    req = _fan_requirements(outputs=["yFan"])
    result = check_trace(
        req,
        trace,
        "seq.yFan",
        engineering_mode=True,
        driver="seq",
        controller_outputs=frozenset({"yFan"}),
        controller_inputs=frozenset(),
    )
    assert result["status"] == "FAIL"
    assert result["failures"]


def test_correct_seq_output_passes(tmp_path: Path):
    trace = tmp_path / "trace.csv"
    trace.write_text("time,seq.yFan\n0,1\n", encoding="utf-8")
    req = _fan_requirements()
    result = check_trace(
        req,
        trace,
        "seq.yFan",
        engineering_mode=True,
        driver="seq",
        controller_outputs=frozenset({"yFan"}),
        controller_inputs=frozenset(),
    )
    assert result["status"] == "PASS"


def test_custom_driver_prefix(tmp_path: Path):
    trace = tmp_path / "trace.csv"
    trace.write_text("time,unitA.yFan\n0,1\n", encoding="utf-8")
    req = _fan_requirements()
    result = check_trace(
        req,
        trace,
        "unitA.yFan",
        engineering_mode=True,
        driver="unitA",
        controller_outputs=frozenset({"yFan"}),
        controller_inputs=frozenset(),
    )
    assert result["status"] == "PASS"


def test_controller_connectors_from_init_xml(tmp_path: Path):
    init = tmp_path / "PyBogExamples.ExhaustFanEnable_init.xml"
    init.write_text(
        """
        <ModelVariables>
          <ScalarVariable name="TZon" causality="input"><Real/></ScalarVariable>
          <ScalarVariable name="uOcc" causality="input"><Boolean/></ScalarVariable>
          <ScalarVariable name="yFan" causality="output"><Boolean/></ScalarVariable>
        </ModelVariables>
        """,
        encoding="utf-8",
    )
    got = controller_connectors_from_init(tmp_path, "PyBogExamples.ExhaustFanEnable")
    assert got["outputs"] == frozenset({"yFan"})
    assert got["inputs"] == frozenset({"TZon", "uOcc"})