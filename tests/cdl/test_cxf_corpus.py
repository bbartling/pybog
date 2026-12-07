"""``import_cxf`` on modelica-json output as it was written (``tests/fixtures/cxf_corpus/``).

The corpus has both forms of CXF: ``S231:`` terms with ``ex:`` names, and
``S231P:`` terms with full IRIs. ``docs/cxf-corpus.md`` is the result.
"""

from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
from typing import Any

import pytest

from bog_builder.bog_inspect import assert_valid_bog
from bog_builder.cdl import cxf_to_cdl_document, import_cxf
from bog_builder.cdl.cxf_graph import cxf_jsonld_to_graph
from bog_builder.cdl.cxf_importer import CxfImportError, read_cxf

REPO = Path(__file__).resolve().parents[2]
CORPUS = REPO / "tests" / "fixtures" / "cxf_corpus"
OFFICIAL = REPO / "examples" / "cdl_bogs" / "sources" / "official"
MANIFEST = json.loads((CORPUS / "corpus.json").read_text(encoding="utf-8"))
G36 = "Buildings.Controls.OBC.ASHRAE.G36."
CDL = "Buildings.Controls.OBC.CDL."

SPEC = importlib.util.spec_from_file_location("cxf_corpus_tool", REPO / "tools" / "cxf" / "corpus.py")
corpus_tool = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(corpus_tool)

SEQUENCES = [
    (form, cdl_class) for form, entry in MANIFEST.items() for cdl_class in entry["sequences"]
]
WITH_OFFICIAL = [
    (form, cdl_class) for form, cdl_class in SEQUENCES if "official" in MANIFEST[form]["sequences"][cdl_class]
]
FILES = sorted(
    (form, path.relative_to(CORPUS / form).as_posix())
    for form in MANIFEST
    for path in (CORPUS / form).rglob("*.jsonld")
)


def _path(form: str, cdl_class: str) -> Path:
    return CORPUS / form / (cdl_class.replace(".", "/") + ".jsonld")


def _parameters(form: str, cdl_class: str) -> dict[str, Any] | None:
    return MANIFEST[form]["sequences"][cdl_class].get("parameters")


def _blocks(doc: dict) -> dict[str, dict]:
    return {block["id"]: block for block in doc["blocks"]}


def _names(entries: list[dict]) -> list[str]:
    return sorted(entry["name"] for entry in entries)


def test_corpus_report_is_current() -> None:
    committed = (REPO / "docs" / "cxf-corpus.md").read_text(encoding="utf-8")
    assert committed.replace("\r\n", "\n") == corpus_tool.render_report(), (
        "docs/cxf-corpus.md is stale; run python tools/cxf/corpus.py report"
    )


def test_corpus_has_both_forms_of_cxf() -> None:
    contexts = {
        form: json.loads(_path(form, next(iter(entry["sequences"]))).read_text(encoding="utf-8"))["@context"]
        for form, entry in MANIFEST.items()
    }
    assert contexts["s231"]["S231"] == "http://data.ashrae.org/S231#"
    assert contexts["s231"]["ex"] == "http://example.org#"
    assert contexts["s231p"]["S231P"] == "https://data.ashrae.org/S231P#"
    assert "ex" not in contexts["s231p"]


def test_manifest_lists_every_sequence_of_the_corpus() -> None:
    for form, entry in MANIFEST.items():
        root = CORPUS / form
        found = {
            corpus_tool.class_of(path, root)
            for path in root.rglob("*.jsonld")
            if corpus_tool.is_sequence(path, root)
        }
        assert found == set(entry["sequences"]), form


@pytest.mark.parametrize(("form", "cdl_class"), SEQUENCES)
def test_sequence_imports_and_saves_a_valid_archive(form: str, cdl_class: str, tmp_path: Path) -> None:
    path, parameters = _path(form, cdl_class), _parameters(form, cdl_class)
    if parameters:
        # The library leaves these unset, and the import says so instead of guessing.
        with pytest.raises(ValueError, match=r"parameters=\{\.\.\.\}"):
            import_cxf(path, dev_note=False)
    builder = import_cxf(path, parameters=parameters, dev_note=False)
    out = tmp_path / "sequence.bog"
    if "not_written" in MANIFEST[form]["sequences"][cdl_class]:
        # A validation model drives the sequence with sources that are not stock blocks.
        with pytest.raises(ValueError, match="non-stock Niagara types"):
            builder.save(str(out))
        return
    builder.save(str(out))
    assert_valid_bog(out)


def test_report_has_the_refusal_the_manifest_names() -> None:
    report = (REPO / "docs" / "cxf-corpus.md").read_text(encoding="utf-8")
    for form, cdl_class in SEQUENCES:
        reason = MANIFEST[form]["sequences"][cdl_class].get("not_written")
        if reason:
            short = cdl_class.replace("Buildings.Controls.OBC.", "")
            assert f"| `{short}` | {reason} |" in report


def _same_value(cxf_value: Any, official_value: Any) -> bool:
    if isinstance(cxf_value, str) and isinstance(official_value, str):
        # The flattener keeps the last two parts of an enumeration literal.
        return cxf_value == official_value or cxf_value.endswith("." + official_value)
    return cxf_value == official_value


@pytest.mark.parametrize(("form", "cdl_class"), WITH_OFFICIAL)
def test_document_is_the_one_the_flattener_wrote(form: str, cdl_class: str) -> None:
    """Blocks, classes, connections and values match ``sources/official/``.

    The official documents come from ``modelica-json -o json`` and the
    flattener, with the parameters of the library's validation model; the
    manifest gives the CXF import the same ones. The flattener also writes the
    defaults of each elementary block, which CXF does not list.
    """
    name = MANIFEST[form]["sequences"][cdl_class]["official"]
    official = json.loads((OFFICIAL / f"{name}.json").read_text(encoding="utf-8"))
    assert official["cdl_class"] == cdl_class
    doc = cxf_to_cdl_document(_path(form, cdl_class), parameters=_parameters(form, cdl_class))

    ours, theirs = _blocks(doc), _blocks(official)
    assert {k: b["class"] for k, b in ours.items()} == {k: b["class"] for k, b in theirs.items()}
    pairs = lambda d: {(c["from"], c["to"]) for c in d["connections"]}  # noqa: E731
    assert pairs(doc) == pairs(official)
    assert _names(doc["inputs"]) == _names(official["inputs"])
    assert _names(doc["outputs"]) == _names(official["outputs"])
    for block_id, block in ours.items():
        for key, value in block["parameters"].items():
            assert _same_value(value, theirs[block_id]["parameters"][key]), (block_id, key)


SUPPLY_FAN = G36 + "AHUs.MultiZone.VAV.SetPoints.SupplyFan"
PLANT_REQUESTS = G36 + "AHUs.MultiZone.VAV.SetPoints.PlantRequests"


def test_composite_instance_is_expanded_from_its_file() -> None:
    doc = cxf_to_cdl_document(_path("s231", SUPPLY_FAN), parameters=_parameters("s231", SUPPLY_FAN))
    blocks = _blocks(doc)
    assert "staPreSetRes" not in blocks
    inner = [block_id for block_id in blocks if block_id.startswith("staPreSetRes__")]
    assert len(inner) == 42
    assert all(block["class"].startswith(CDL) for block in blocks.values())


def test_composite_instance_is_expanded_in_the_older_form() -> None:
    cdl_class = G36 + "AHUs.MultiZone.VAV.SetPoints.SupplyTemperature"
    sequence = read_cxf(_path("s231p", cdl_class))
    composites = {b.name: b.cdl_class for b in sequence.blocks if not b.cdl_class.startswith(CDL)}
    assert composites == {"maxSupTemRes": G36 + "Generic.TrimAndRespond"}
    blocks = _blocks(cxf_to_cdl_document(_path("s231p", cdl_class)))
    assert "maxSupTemRes" not in blocks
    assert sum(block_id.startswith("maxSupTemRes__") for block_id in blocks) == 35
    assert all(block["class"].startswith(CDL) for block in blocks.values())


def test_constant_is_read_from_its_package_file() -> None:
    """``conInt.k`` is ``G36.Types.OperationModes.coolDown``, a constant of another file."""
    doc = cxf_to_cdl_document(_path("s231", SUPPLY_FAN))
    assert _blocks(doc)["conInt"]["parameters"] == {"k": 2}


def test_boolean_condition_selects_the_branch() -> None:
    path = _path("s231", SUPPLY_FAN)
    assert {"con", "or2"} & set(_blocks(cxf_to_cdl_document(path))) == {"con"}
    with_reheat = cxf_to_cdl_document(path, parameters={"have_perZonRehBox": True})
    assert {"con", "or2"} & set(_blocks(with_reheat)) == {"or2"}


def test_unset_parameter_is_left_as_its_name_in_the_document() -> None:
    doc = cxf_to_cdl_document(_path("s231", SUPPLY_FAN))
    assert _blocks(doc)["gaiNor"]["parameters"] == {"k": "maxSet"}
    with pytest.raises(ValueError, match="'maxSet'"):
        import_cxf(_path("s231", SUPPLY_FAN))


def test_enumeration_condition_selects_the_branch() -> None:
    path = _path("s231", PLANT_REQUESTS)
    as_written = cxf_to_cdl_document(path)
    assert len(as_written["blocks"]) == 32
    assert {"yHotWatResReq", "yHotWatPlaReq"} <= set(_names(as_written["outputs"]))
    assert "uHeaCoiSet" in _names(as_written["inputs"])

    no_coil = cxf_to_cdl_document(path, parameters={"heaCoi": G36 + "Types.HeatingCoil.None"})
    assert len(no_coil["blocks"]) == 18
    assert _names(no_coil["outputs"]) == ["yChiPlaReq", "yChiWatResReq"]
    assert "uHeaCoiSet" not in _names(no_coil["inputs"])


def test_inner_parameter_is_set_by_its_instance_path() -> None:
    path, given = _path("s231", SUPPLY_FAN), dict(_parameters("s231", SUPPLY_FAN) or {})
    doc = cxf_to_cdl_document(path, parameters={**given, "staPreSetRes.numIgnReq": 5})
    default = cxf_to_cdl_document(path, parameters=given)
    changed = {
        block_id: (block["parameters"], _blocks(default)[block_id]["parameters"])
        for block_id, block in _blocks(doc).items()
        if block["parameters"] != _blocks(default)[block_id]["parameters"]
    }
    assert changed and all(block_id.startswith("staPreSetRes__") for block_id in changed)


@pytest.mark.parametrize(("form", "relative"), FILES)
def test_one_reader_serves_the_importer_and_the_graph_view(form: str, relative: str) -> None:
    path = CORPUS / form / relative
    try:
        sequence = read_cxf(path)
    except CxfImportError:
        # Packages and enumerations have no block; the graph view refuses them the same way.
        with pytest.raises(CxfImportError):
            cxf_jsonld_to_graph(path)
        return
    graph = cxf_jsonld_to_graph(path)
    assert {block["path"]: block["class"] for block in graph["blocks"]} == {
        block.name: block.cdl_class for block in sequence.blocks if block.cdl_class.startswith(CDL)
    }
    assert len(graph["connections"]) == len(sequence.connections())


def test_s231p_files_are_the_ones_in_the_pinned_obc_checkout() -> None:
    obc_root = os.environ.get("OBC_ROOT")
    if not obc_root:
        pytest.skip("OBC_ROOT is not set (the cxf-obc-parity workflow sets it)")
    source = Path(obc_root) / "cxf" / "modelica-buildings"
    for form, relative in FILES:
        if form == "s231p":
            assert (CORPUS / form / relative).read_bytes() == (source / relative).read_bytes(), relative
