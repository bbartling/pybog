"""Regressions from the toolchain review."""

import importlib.util
import json
import zipfile
from pathlib import Path

import pytest

from bog_builder import test_pack
from bog_builder.engineering import (
    build_sequence,
    export_bog,
    image_reference,
    plan_container_paths,
)
from bog_builder.requirements import check_trace, load_requirements


def test_string_false_and_missing_time_fail(tmp_path: Path):
    requirements = {
        "class": "Demo",
        "cases": [{"time": 999, "yFan": False}],
    }
    trace = tmp_path / "trace.csv"
    trace.write_text("time,seq.yFan\n0,1\n", encoding="utf-8")
    result = check_trace(requirements, trace, "seq.yFan")
    assert result["status"] == "FAIL"
    assert result["failures"][0]["reason"] == "no sample at this time"


def test_requirement_time_outside_stop_time_is_rejected(tmp_path: Path):
    path = tmp_path / "req.json"
    path.write_text(
        json.dumps(
            {
                "class": "Demo",
                "stop_time": 4,
                "cases": [{"time": 9, "yFan": False}],
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="outside the simulation range"):
        load_requirements(path)


def test_case_input_is_checked_when_observe_is_omitted(tmp_path: Path):
    requirements = load_requirements_from(
        tmp_path,
        {
            "class": "Demo",
            "cases": [{"time": 1.0, "TZon": 75, "yFan": False}],
        },
    )
    trace = tmp_path / "trace.csv"
    trace.write_text("time,seq.yFan,seq.TZon\n1.0,0,70\n", encoding="utf-8")
    result = check_trace(requirements, trace, "seq.yFan")
    assert result["status"] == "FAIL"
    assert "TZon" in result["failures"][0]["reason"]


def test_invalid_observed_boolean_fails_without_crashing(tmp_path: Path):
    requirements = {
        "class": "Demo",
        "observe": ["seq.uOcc"],
        "cases": [{"time": 1.0, "uOcc": True, "yFan": False}],
        "expected_names": ["yFan"],
    }
    trace = tmp_path / "trace.csv"
    trace.write_text("time,seq.yFan,seq.uOcc\n1.0,0,maybe\n", encoding="utf-8")
    result = check_trace(requirements, trace, "seq.yFan")
    assert result["status"] == "FAIL"


def load_requirements_from(tmp_path: Path, payload: dict):
    path = tmp_path / "req-observe.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return load_requirements(path)


def test_requirement_rejects_string_boolean(tmp_path: Path):
    path = tmp_path / "req.json"
    path.write_text(
        json.dumps({"class": "Demo", "cases": [{"time": 0, "yFan": "false"}]}),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="true or false"):
        load_requirements(path)


def test_existing_pack_directory_is_not_deleted(tmp_path: Path, monkeypatch):
    destination = tmp_path / "pack"
    destination.mkdir()
    sentinel = destination / "keep.txt"
    sentinel.write_text("keep", encoding="utf-8")
    archive = tmp_path / "missing.bog"
    with pytest.raises(FileExistsError):
        test_pack.generate_test_pack([archive], destination)
    assert sentinel.read_text(encoding="utf-8") == "keep"


def test_pack_preflight_keeps_destination_absent(tmp_path: Path, monkeypatch):
    bogcheck = tmp_path / "bogcheck-src"
    bogcheck.mkdir()
    (bogcheck / "run.ps1").write_text("ok", encoding="utf-8")
    script = tmp_path / "Test-PyBogNiagara.ps1"
    script.write_text("ok", encoding="utf-8")
    monkeypatch.setattr(test_pack, "IMAGE_BOGCHECK", bogcheck)
    monkeypatch.setattr(test_pack, "IMAGE_SCRIPT", script)
    archive = tmp_path / "Example.bog"
    with zipfile.ZipFile(archive, "w") as zipped:
        zipped.writestr("file.xml", "<x/>")
    output = tmp_path / "pack"
    manifest = test_pack.generate_test_pack([archive], output)
    assert manifest["niagara_bogcheck"] == "NOT RUN"
    assert (output / "bogs" / "Example.bog").is_file()


def test_failed_inspection_removes_archive(tmp_path: Path, monkeypatch):
    cxf = Path(__file__).resolve().parents[1] / "validation" / "cxf_parity" / "lockstep_add.cxf.jsonld"
    archive = tmp_path / "out.bog"

    def fail_inspect(_path):
        from bog_builder.bog_inspect import BogInspection

        return BogInspection(errors=["injected"])

    monkeypatch.setattr("bog_builder.engineering.inspect_bog_archive", fail_inspect)
    result = export_bog(cxf, archive, {})
    assert result["status"] == "FAIL"
    assert not archive.exists()


def test_symlink_archive_and_duplicate_names_are_rejected(tmp_path: Path, monkeypatch):
    bogcheck = tmp_path / "bogcheck-src"
    bogcheck.mkdir()
    script = tmp_path / "Test-PyBogNiagara.ps1"
    script.write_text("ok", encoding="utf-8")
    monkeypatch.setattr(test_pack, "IMAGE_BOGCHECK", bogcheck)
    monkeypatch.setattr(test_pack, "IMAGE_SCRIPT", script)
    archive = tmp_path / "Example.bog"
    with zipfile.ZipFile(archive, "w") as zipped:
        zipped.writestr("file.xml", "<x/>")
    alias = tmp_path / "alias.bog"
    alias.symlink_to(archive)
    with pytest.raises(ValueError, match="symlink"):
        test_pack.generate_test_pack([alias], tmp_path / "pack-link")
    other = tmp_path / "other"
    other.mkdir()
    copy = other / "Example.bog"
    copy.write_bytes(archive.read_bytes())
    with pytest.raises(ValueError, match="duplicate"):
        test_pack.generate_test_pack([archive, copy], tmp_path / "pack-dup")
    assert not (tmp_path / "pack-link").exists()
    assert not (tmp_path / "pack-dup").exists()


def test_missing_pack_assets_leave_destination_absent(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(test_pack, "IMAGE_BOGCHECK", tmp_path / "missing-bogcheck")
    monkeypatch.setattr(test_pack, "IMAGE_SCRIPT", tmp_path / "missing.ps1")
    archive = tmp_path / "Example.bog"
    with zipfile.ZipFile(archive, "w") as zipped:
        zipped.writestr("file.xml", "<x/>")
    destination = tmp_path / "pack"
    with pytest.raises(FileNotFoundError):
        test_pack.generate_test_pack([archive], destination)
    assert not destination.exists()


def test_ambiguous_sample_and_wrong_stimulus_fail(tmp_path: Path):
    requirements = {
        "class": "Demo",
        "observe": ["seq.TZon"],
        "cases": [{"time": 1.0, "TZon": 75, "yFan": False}],
    }
    trace = tmp_path / "trace.csv"
    trace.write_text("time,seq.yFan,seq.TZon\n1.0,0,75\n1.0,1,75\n", encoding="utf-8")
    ambiguous = check_trace(requirements, trace, "seq.yFan")
    assert ambiguous["failures"][0]["reason"] == "ambiguous sample at this time"
    trace.write_text("time,seq.yFan,seq.TZon\n1.0,0,70\n", encoding="utf-8")
    stimulus = check_trace(requirements, trace, "seq.yFan")
    assert stimulus["status"] == "FAIL"
    assert "seq.TZon" in stimulus["failures"][0]["reason"]


def test_requirement_class_mismatch_writes_nothing(tmp_path: Path):
    source = tmp_path / "Seq.mo"
    source.write_text("block Seq\nend Seq;\n", encoding="utf-8")
    driver = tmp_path / "Check.mo"
    driver.write_text("model Check\n  Seq seq;\nend Check;\n", encoding="utf-8")
    requirements = tmp_path / "req.json"
    requirements.write_text(
        json.dumps({"class": "Other", "cases": [{"time": 0, "yFan": False}]}),
        encoding="utf-8",
    )
    output = tmp_path / "build"
    with pytest.raises(ValueError, match="does not match"):
        build_sequence(source, output, requirements=requirements, check_model_path=driver)
    assert not output.exists()


def test_swapped_driver_is_rejected_before_output(tmp_path: Path):
    source = tmp_path / "Seq.mo"
    source.write_text("block Seq\nend Seq;\n", encoding="utf-8")
    driver = tmp_path / "Check.mo"
    driver.write_text("model Check\n  Other seq;\nend Check;\n", encoding="utf-8")
    requirements = tmp_path / "req.json"
    requirements.write_text(
        json.dumps({"class": "Seq", "cases": [{"time": 0, "yFan": False}]}),
        encoding="utf-8",
    )
    output = tmp_path / "build"
    with pytest.raises(ValueError, match="does not instantiate"):
        build_sequence(source, output, requirements=requirements, check_model_path=driver)
    assert not output.exists()


def test_symlink_pack_destination_is_rejected(tmp_path: Path):
    real = tmp_path / "real"
    real.mkdir()
    sentinel = real / "keep.txt"
    sentinel.write_text("keep", encoding="utf-8")
    destination = tmp_path / "pack"
    destination.symlink_to(real)
    archive = tmp_path / "Example.bog"
    with pytest.raises(FileExistsError):
        test_pack.generate_test_pack([archive], destination)
    assert sentinel.read_text(encoding="utf-8") == "keep"


def test_failed_build_keeps_the_package_sources(tmp_path: Path, monkeypatch):
    from bog_builder import engineering

    package = tmp_path / "Demo"
    package.mkdir()
    (package / "package.mo").write_text("within ;\npackage Demo\nend Demo;\n", encoding="utf-8")
    (package / "Seq.mo").write_text("within Demo;\nblock Seq\nend Seq;\n", encoding="utf-8")
    (package / "Other.mo").write_text("within Demo;\nblock Other\nend Other;\n", encoding="utf-8")

    def fail_check(source, class_name, work, parameters=None):
        return {"status": "FAIL", "class": class_name, "parameters": {}, "diagnostics": "stopped"}

    monkeypatch.setattr(engineering, "check_model", fail_check)
    output = tmp_path / "build"
    report = engineering.build_sequence(package / "Seq.mo", output)
    assert report["stages"]["openmodelica_syntax"] == "FAIL"
    assert (output / "source" / "Seq.mo").is_file()
    assert (output / "source" / "Other.mo").is_file()
    assert (output / "source" / "package.mo").is_file()
    assert not (output / "niagara").exists()


def test_nonempty_build_directory_is_left_intact(tmp_path: Path):
    source = tmp_path / "Seq.mo"
    source.write_text("block Seq\nend Seq;\n", encoding="utf-8")
    output = tmp_path / "build"
    output.mkdir()
    kept = output / "previous.bog"
    kept.write_text("previous", encoding="utf-8")
    with pytest.raises(FileExistsError):
        build_sequence(source, output)
    assert kept.read_text(encoding="utf-8") == "previous"


def test_compile_script_applies_parameters(tmp_path: Path, monkeypatch):
    from bog_builder import engineering

    captured = {}

    def fake_omc(script, work):
        captured["script"] = script
        (work / "Demo.c").write_text("/* compiled */", encoding="utf-8")
        (work / "Demo_init.xml").write_text(
            '<ScalarVariable\n  name = "TStart"\n>\n  <Real start="80.0" fixed="true" />\n</ScalarVariable>\n',
            encoding="utf-8",
        )

        class Result:
            returncode = 0
            stdout = "true"
            stderr = ""

        return Result()

    monkeypatch.setattr(engineering, "_libraries", lambda profile: tmp_path)
    monkeypatch.setattr(engineering, "_omc", fake_omc)
    source = tmp_path / "Demo.mo"
    source.write_text("block Demo\nend Demo;\n", encoding="utf-8")
    result = engineering.compile_model(source, "Demo", tmp_path, {"TStart": 80})
    assert "setParameterValue(Demo, TStart, 80)" in captured["script"]
    assert result["status"] == "PASS"
    assert result["compiled_parameters"]["TStart"] == 80.0


def test_host_image_is_not_latest(monkeypatch):
    monkeypatch.delenv("PYBOG_TOOLCHAIN_IMAGE", raising=False)
    manifest = json.loads((Path(__file__).resolve().parents[1] / "pybog-toolchain.json").read_text())
    assert image_reference() == manifest["image"] + "@" + manifest["image_digest"]
    monkeypatch.setenv(
        "PYBOG_TOOLCHAIN_IMAGE",
        "ghcr.io/bbartling/pybog-toolchain@sha256:" + ("a" * 64),
    )
    assert image_reference().endswith("a" * 64)


def test_container_paths_map_under_cwd_and_outside(tmp_path: Path):
    project = tmp_path / "project"
    project.mkdir()
    source = project / "Seq.mo"
    source.write_text("block Seq\nend Seq;\n", encoding="utf-8")
    outside = tmp_path / "outside"
    outside.mkdir()
    requirements = outside / "req.json"
    requirements.write_text("{}", encoding="utf-8")
    output = project / "runs" / "build"
    with pytest.raises(ValueError, match="outside project"):
        plan_container_paths([(requirements, outside)], output, cwd=project)
    mapped, volumes = plan_container_paths(
        [(source, project)],
        output,
        cwd=project,
    )
    assert mapped[source] == "/work/Seq.mo"
    assert mapped[output] == "/work/runs/build"
    assert f"{project}:/work:ro" in volumes
    assert f"{project / 'runs'}:/work/runs:rw" in volumes
    _, volumes = plan_container_paths([(source, project)], outside / "result", cwd=project)
    assert volumes == [f"{project}:/work:ro", f"{outside}:/pybog/m1/outside:rw"]


def test_modelica_services_mismatch_is_reported(tmp_path: Path, monkeypatch):
    spec = importlib.util.spec_from_file_location(
        "pybog_verify", Path(__file__).resolve().parents[1] / "toolchain" / "verify.py"
    )
    verify = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(verify)
    profile = tmp_path / "profiles" / "buildings14"
    for name, version in (
        ("Modelica", "4.1.0"),
        ("Buildings", "14.0.0"),
        ("ModelicaServices", "4.0.0"),
    ):
        package = profile / name
        package.mkdir(parents=True)
        (package / "package.mo").write_text(f'  version="{version}";\n', encoding="utf-8")
    lock = {
        "python": {"version": f"{__import__('sys').version_info.major}.{__import__('sys').version_info.minor}"},
        "node": {"version": "22.24.0"},
        "modelica_json": {"commit": "abc"},
        "profiles": {
            "buildings14": {
                "standard_231_normative": False,
                "openmodelica": "1.26.3",
                "libraries": {
                    "Modelica": {"version": "4.1.0"},
                    "Buildings": {"version": "14.0.0"},
                },
            }
        },
    }
    lock_path = tmp_path / "lock.json"
    lock_path.write_text(json.dumps(lock), encoding="utf-8")
    monkeypatch.setattr(verify, "LOCK", lock_path)
    monkeypatch.setattr(verify, "PROFILES", tmp_path / "profiles")

    def fake_run(args, check=False, capture_output=False, text=False):
        class Result:
            stdout = ""

        result = Result()
        if args[0] == "omc":
            result.stdout = "OpenModelica 1.26.3\n"
        elif args[0] == "node":
            result.stdout = "v22.24.0\n"
        return result

    monkeypatch.setattr(verify.subprocess, "run", fake_run)
    commit = tmp_path / "COMMIT"
    commit.write_text("abc\n", encoding="utf-8")
    monkeypatch.setenv("PYBOG_MODELICA_JSON_COMMIT", str(commit))
    with pytest.raises(SystemExit):
        verify.verify("buildings14")


def test_nan_input_tolerance_is_rejected(tmp_path: Path):
    path = tmp_path / "req.json"
    path.write_text(
        '{"class": "Demo", "input_tolerance": NaN, "cases": [{"time": 0, "yFan": false}]}',
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="input_tolerance"):
        load_requirements(path)


def test_case_only_archive_names_are_rejected(tmp_path: Path, monkeypatch):
    bogcheck = tmp_path / "bogcheck-src"
    bogcheck.mkdir()
    script = tmp_path / "Test-PyBogNiagara.ps1"
    script.write_text("ok", encoding="utf-8")
    monkeypatch.setattr(test_pack, "IMAGE_BOGCHECK", bogcheck)
    monkeypatch.setattr(test_pack, "IMAGE_SCRIPT", script)
    first = tmp_path / "Fan.bog"
    second_dir = tmp_path / "other"
    second_dir.mkdir()
    second = second_dir / "fan.bog"
    for archive in (first, second):
        with zipfile.ZipFile(archive, "w") as zipped:
            zipped.writestr("file.xml", "<x/>")
    with pytest.raises(ValueError, match="duplicate"):
        test_pack.generate_test_pack([first, second], tmp_path / "pack-case")
    assert not (tmp_path / "pack-case").exists()


def test_nested_parameter_keeps_the_driver_prefix():
    from bog_builder.engineering import _override_clause

    clause = _override_clause({"inner.h": 0.1}, "seq")
    assert "seq.inner.h=0.1" in clause
    assert "-override inner.h=" not in clause


def test_driver_from_another_package_is_rejected(tmp_path: Path):
    source = tmp_path / "Seq.mo"
    source.write_text("within Target;\nblock Seq\nend Seq;\n", encoding="utf-8")
    driver = tmp_path / "Check.mo"
    driver.write_text("within Target;\nmodel Check\n  Other.Seq seq;\nend Check;\n", encoding="utf-8")
    requirements = tmp_path / "req.json"
    requirements.write_text(
        json.dumps(
            {
                "class": "Target.Seq",
                "check_class": "Target.Check",
                "cases": [{"time": 0, "yFan": False}],
            }
        ),
        encoding="utf-8",
    )
    output = tmp_path / "build"
    with pytest.raises(ValueError, match="does not instantiate"):
        build_sequence(source, output, requirements=requirements, check_model_path=driver)
    assert not output.exists()


def test_check_class_must_be_declared_by_the_driver(tmp_path: Path):
    source = tmp_path / "Seq.mo"
    source.write_text("within Target;\nblock Seq\nend Seq;\n", encoding="utf-8")
    driver = tmp_path / "Check.mo"
    driver.write_text("within Target;\nmodel Check\n  Target.Seq seq;\nend Check;\n", encoding="utf-8")
    requirements = tmp_path / "req.json"
    requirements.write_text(
        json.dumps(
            {
                "class": "Target.Seq",
                "check_class": "Target.MissingCheck",
                "cases": [{"time": 0, "yFan": False}],
            }
        ),
        encoding="utf-8",
    )
    output = tmp_path / "build"
    with pytest.raises(ValueError, match="declares"):
        build_sequence(source, output, requirements=requirements, check_model_path=driver)
    assert not output.exists()


def test_build_reads_the_copied_source(tmp_path: Path, monkeypatch):
    from bog_builder import engineering

    source = tmp_path / "Seq.mo"
    source.write_text("block Seq\nend Seq;\n", encoding="utf-8")
    seen = {}

    def fail_check(checked, class_name, work, parameters=None):
        seen["source"] = Path(checked)
        source.write_text("block Seq\n  // changed\nend Seq;\n", encoding="utf-8")
        seen["text"] = Path(checked).read_text(encoding="utf-8")
        return {"status": "FAIL", "class": class_name, "parameters": {}, "diagnostics": "stopped"}

    monkeypatch.setattr(engineering, "check_model", fail_check)
    output = tmp_path / "build"
    engineering.build_sequence(source, output)
    assert seen["source"] != source.resolve()
    assert "changed" not in seen["text"]
    assert (output / "source" / "Seq.mo").read_text(encoding="utf-8") == "block Seq\nend Seq;\n"
