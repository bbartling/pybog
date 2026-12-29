"""Build CLI passes effective parameters into fidelity summary."""

from __future__ import annotations

from argparse import Namespace
from pathlib import Path
from unittest import mock

import pytest

from bog_builder import cli, engineering


def _build_args(tmp_path: Path) -> Namespace:
    return Namespace(
        command="build",
        backend="native",
        source=tmp_path / "Seq.mo",
        output=tmp_path / "out",
        modelica_class=None,
        param=[],
        simulate=False,
        requirements=None,
        check_model=None,
        delivery=False,
    )


def test_build_uses_report_parameters_for_fidelity_summary(tmp_path: Path, monkeypatch):
    source = tmp_path / "Seq.mo"
    source.write_text("block Seq\nend Seq;\n", encoding="utf-8")
    captured: dict = {}

    def fake_build(*args, **kwargs):
        return {
            "stages": {"openmodelica_syntax": engineering.PASS},
            "parameters": {"damPosHys": 0.07},
            "cxf": {"cxf": str(tmp_path / "model.jsonld")},
        }

    document = {
        "blocks": [
            {
                "id": "a",
                "class": "Buildings.Controls.OBC.CDL.Reals.Add",
                "parameters": {"damPosHys": 0.07},
            }
        ],
        "connections": [],
    }

    monkeypatch.setattr(engineering, "build_sequence", fake_build)
    monkeypatch.setattr(engineering, "required_gates_passed", lambda report, delivery=False: True)
    monkeypatch.setattr(
        cli,
        "cxf_to_cdl_document",
        lambda path, parameters=None: captured.setdefault("parameters", parameters) or document,
    )
    monkeypatch.setattr(engineering, "discover_class", lambda path, explicit=None: "Seq")

    assert cli._run_engineering(_build_args(tmp_path)) == 0
    assert captured["parameters"] == {"damPosHys": 0.07}


def test_build_surfaces_fidelity_summary_errors(tmp_path: Path, monkeypatch, capsys):
    source = tmp_path / "Seq.mo"
    source.write_text("block Seq\nend Seq;\n", encoding="utf-8")

    monkeypatch.setattr(
        engineering,
        "build_sequence",
        lambda *args, **kwargs: {
            "stages": {"openmodelica_syntax": engineering.PASS},
            "parameters": {},
            "cxf": {"cxf": str(tmp_path / "model.jsonld")},
        },
    )
    monkeypatch.setattr(engineering, "required_gates_passed", lambda report, delivery=False: True)
    monkeypatch.setattr(engineering, "discover_class", lambda path, explicit=None: "Seq")
    monkeypatch.setattr(cli, "cxf_to_cdl_document", mock.Mock(side_effect=ValueError("bad cxf")))

    assert cli._run_engineering(_build_args(tmp_path)) == 0
    err = capsys.readouterr().err
    assert "could not summarize CDL fidelity" in err
    assert "bad cxf" in err