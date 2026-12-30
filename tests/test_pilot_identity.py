import json
from pathlib import Path

import pytest

from bog_builder import engineering as e
from bog_builder.requirements import check_trace, load_requirements


def test_comment_cannot_select_wrong_driver():
    for wrong in ["// P.A seq;", "/* P.A seq; */", '"P.A seq;"']:
        assert not e.driver_instantiates(
            f"within P; model D {wrong}\n Q.A seq; end D;", "P.A", "seq"
        )


def test_no_driver_shadowing(tmp_path):
    target = tmp_path / "A.mo"
    target.write_text("block A end A;")
    other = tmp_path / "other.mo"
    other.write_text("block A end A; // different source")
    with pytest.raises(ValueError, match="conflicting"):
        e._copy_once(other, target)
    assert target.read_text() == "block A end A;"


def test_input_identity(tmp_path):
    f = tmp_path / "req.json"
    f.write_text(
        json.dumps(
            {"class": "A", "observe": ["seq.T"], "cases": [{"time": 0, "T": 75, "yFan": True}]}
        )
    )
    trace = tmp_path / "sim.csv"
    trace.write_text("time,unrelated.T,seq.yFan\n0,75,1\n")
    assert check_trace(load_requirements(f), trace, "seq.yFan")["status"] == "FAIL"


def test_project_never_writable(tmp_path):
    with pytest.raises(ValueError):
        e.plan_container_paths([], tmp_path / "build", cwd=tmp_path)


def test_no_implicit_latest(monkeypatch):
    for image in ["ghcr.io/org/image", "ghcr.io/org/image:latest"]:
        monkeypatch.setenv("PYBOG_TOOLCHAIN_IMAGE", image)
        with pytest.raises(ValueError):
            e.image_reference()


def test_failed_library_load_never_passes():
    assert not e._omc_clean("Error: Failed to load package Modelica\ncompleted successfully")
    assert not e._omc_clean("PYBOG_LOAD_FAILED Buildings")


def test_agent_and_station_parse_docs_exist():
    root = Path(__file__).parents[1]
    assert (root / "AGENTS.md").is_file()
    assert (root / "docs" / "station-parse-check.md").is_file()
