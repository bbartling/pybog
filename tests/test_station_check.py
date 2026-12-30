"""Live station-check helpers (mock server only in CI)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from bog_builder.requirements import check_trace, compare_output_traces, load_requirements
from bog_builder.station.check_runner import StationCheckPlan, run_station_check
from bog_builder.station.manifest import load_station_manifest
from bog_builder.station.mock_server import MOCK_PASSWORD, MockStationServer

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "station_check"
REQ = FIXTURES / "zone_cooling_requirements.json"
REF = FIXTURES / "zone_cooling_reference.csv"
MANIFEST = FIXTURES / "zone_cooling_station_manifest.json"


def test_zone_cooling_reference_passes_requirements():
    requirements = load_requirements(REQ)
    result = check_trace(requirements, REF, "seq.yCool")
    assert result["status"] == "PASS"


def test_compare_output_traces_requires_match():
    requirements = load_requirements(REQ)
    same = compare_output_traces(requirements, REF, REF)
    assert same["status"] == "PASS"


def test_compare_output_traces_detects_divergence(tmp_path: Path):
    requirements = load_requirements(REQ)
    bad = tmp_path / "bad.csv"
    bad.write_text(
        "time,seq.TZon,seq.yCool\n0.5,75,0\n1.5,79,0\n2.5,77,1\n3.5,75,0\n",
        encoding="utf-8",
    )
    result = compare_output_traces(requirements, REF, bad)
    assert result["status"] == "FAIL"
    assert result["failures"]


def test_station_manifest_loads():
    manifest = load_station_manifest(MANIFEST)
    assert manifest["parent"] == "/Config/PyBogBench"
    assert "seq.TZon" in manifest["inputs"]


def test_station_check_dry_run_json():
    plan = StationCheckPlan(
        throwaway_station="",
        host="localhost",
        port=443,
        verify_tls=False,
        build_dir=None,
        archive=Path("sample.bog"),
        requirements_path=REQ,
        reference_csv=REF,
        manifest_path=MANIFEST,
        evidence_path=Path("out.json"),
        dry_run=True,
    )
    evidence = run_station_check(plan, prompt_password=False)
    assert evidence["station_behavior_verified"] == "NOT RUN"
    assert evidence["dry_run"] is True


def test_cli_station_check_dry_run():
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "bog_builder.cli",
            "station-check",
            "--requirements",
            str(REQ),
            "--reference-csv",
            str(REF),
            "--manifest",
            str(MANIFEST),
            "--bog",
            "sample.bog",
        ],
        capture_output=True,
        text=True,
        cwd=Path(__file__).resolve().parents[1],
    )
    assert proc.returncode == 0
    payload = json.loads(proc.stdout)
    assert payload["dry_run"] is True
    assert "seq.TZon" in payload["inputs"]


def test_mock_station_login_and_read():
    server = MockStationServer(password=MOCK_PASSWORD)
    try:
        port = server.start()
        assert port > 0
        station, box = server.connect()
        assert station.base.endswith(str(port))
        server.state.set_value("/Config/PyBogBench/ZoneCoolingThermostat/yCool/out/value", "true")
        value, status = box.read_out("/Config/PyBogBench/ZoneCoolingThermostat/yCool")
        assert str(value).lower() == "true"
        box.close()
    finally:
        server.stop()


def test_mock_station_requires_login_before_box():
    from bog_builder.station.client import BoxError, Station

    server = MockStationServer()
    try:
        server.start()
        station = Station("127.0.0.1", server.port, verify_tls=False)
        with pytest.raises(BoxError):
            station.open_box()
    finally:
        server.stop()