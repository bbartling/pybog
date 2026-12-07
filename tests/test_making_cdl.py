"""The worked example in docs/making-cdl.md: a new .mo block through to a .bog."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from bog_builder.cdl import import_cdl_json
from bog_builder.cdl.flatten import Flattener, flatten_class

REPO = Path(__file__).resolve().parents[1]
HERE = REPO / "examples" / "cdl_bogs" / "making_cdl"
MO = HERE / "PyBogExamples" / "ExhaustFanEnable.mo"
MJ = HERE / "modelica_json"
FLAT = REPO / "examples" / "cdl_bogs" / "sources" / "making_cdl" / "exhaust_fan_enable.json"
CLASS = "PyBogExamples.ExhaustFanEnable"


def test_modelica_json_output_is_from_the_committed_mo_file() -> None:
    mj = json.loads((MJ / "PyBogExamples" / "ExhaustFanEnable.json").read_text(encoding="utf-8"))
    text = MO.read_bytes().replace(b"\r\n", b"\n")
    assert mj["checksum"] == hashlib.md5(text).hexdigest()  # noqa: S324 - modelica-json's own checksum


def test_flattening_gives_the_committed_document() -> None:
    doc, info = flatten_class(Flattener(MJ), CLASS, name="ExhaustFanEnable")
    committed = json.loads(FLAT.read_text(encoding="utf-8"))
    assert doc == committed
    assert not info["net_problems"]
    params = {b["id"]: b["parameters"] for b in doc["blocks"]}
    assert params["hys"]["uLow"] == 76 and params["hys"]["uHigh"] == 78


def test_document_imports_for_commissioning_and_saves(tmp_path: Path) -> None:
    doc = json.loads(FLAT.read_text(encoding="utf-8"))
    builder = import_cdl_json(doc, policy="commissioning")
    assert "PyBogExamples.ExhaustFanEnable" in builder.get_text_note()
    out = tmp_path / "exhaust_fan_enable.bog"
    builder.save(str(out))
    assert out.stat().st_size > 0
