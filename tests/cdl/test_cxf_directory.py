"""CXF import from the directory modelica-json wrote: composites, ``if``, constants.

The files below follow the layout of modelica-json output: one ``.jsonld`` for
each class at the path of its name, ``package.jsonld`` for a package of
constants, and a file with an ``EnumerationType`` node for an enumeration.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from bog_builder.bog_inspect import assert_valid_bog
from bog_builder.cdl import CxfImportError, cxf_to_cdl_document, import_cxf
from bog_builder.cdl.cxf_graph import cxf_jsonld_to_graph
from bog_builder.cdl.cxf_importer import read_cxf

_EX = "http://example.org#"
_S231P = "https://data.ashrae.org/S231P#"
_CDL = f"{_EX}Buildings.Controls.OBC.CDL."
_KIND = "Demo.Types.Kind"


def _parameter(root: str, name: str, value: Any = None, dtype: str = "Real") -> dict:
    node = {
        "@id": f"{root}.{name}",
        "@type": "S231P:Parameter",
        "S231P:isOfDataType": {"@id": f"S231P:{dtype}"},
        "S231P:label": name,
    }
    if value is not None:
        node["S231P:value"] = value
    return node


def _block(root: str, name: str, cls: str, condition: str | None = None, **members: Any) -> list:
    """A block instance and its members; a member with a value is a parameter assignment."""
    node: dict[str, Any] = {
        "@id": f"{root}.{name}",
        "@type": cls,
        "S231P:hasInstance": [{"@id": f"{root}.{name}.{member}"} for member in members],
        "S231P:label": name,
    }
    if condition:
        node["S231P:isConditionalComponent"] = True
        node["S231P:conditionalExpression"] = condition
    nodes = [node]
    for member, value in members.items():
        member_node: dict[str, Any] = {"@id": f"{root}.{name}.{member}"}
        if isinstance(value, dict):
            member_node["S231P:isConnectedTo"] = {"@id": f"{root}.{value['to']}"}
        elif value is not None:
            member_node["S231P:isFinal"] = True
            member_node["S231P:value"] = value
        nodes.append(member_node)
    return nodes


def _connector(
    root: str, name: str, kind: str, to: list[str] | None = None, condition: str | None = None
) -> dict:
    node: dict[str, Any] = {"@id": f"{root}.{name}", "@type": f"S231P:{kind}", "S231P:label": name}
    if to:
        node["S231P:isConnectedTo"] = [{"@id": f"{root}.{target}"} for target in to]
    if condition:
        node["S231P:isConditionalComponent"] = True
        node["S231P:conditionalExpression"] = condition
    return node


def _document(root: str, nodes: list[dict], **lists: list[str]) -> dict:
    head: dict[str, Any] = {"@id": root, "@type": "S231P:Block", "S231P:label": root.rsplit(".", 1)[-1]}
    for key, names in lists.items():
        head[f"S231P:{key}"] = [{"@id": f"{root}.{name}"} for name in names]
    return {"@context": {"S231P": _S231P}, "@graph": [head, *nodes]}


def _outer() -> dict:
    root = f"{_EX}Demo.Outer"
    nodes = [
        _parameter(root, "have_opt", False, "Boolean"),
        _parameter(root, "lim"),
        _parameter(root, "kind", f"{_KIND}.b", "String"),
        _connector(root, "u", "RealInput", ["inner.u", "gai.u"]),
        _connector(root, "uOpt", "RealInput", ["optGai.u"], condition="have_opt"),
        _connector(root, "y", "BooleanOutput"),
        _connector(root, "yGai", "RealOutput"),
        _connector(root, "ySel", "RealOutput"),
        _connector(root, "yOpt", "RealOutput", condition="have_opt"),
        *_block(root, "inner", f"{_EX}Demo.Inner", thr="lim", u=None, y={"to": "y"}),
        *_block(root, "gai", f"{_CDL}Reals.MultiplyByParameter", k="Demo.Constants.scale", u=None, y={"to": "yGai"}),
        *_block(root, "optGai", f"{_CDL}Reals.MultiplyByParameter", "have_opt", k=3, u=None, y={"to": "yOpt"}),
        *_block(root, "selA", f"{_CDL}Reals.Sources.Constant", f"kind == {_KIND}.a", k=1, y={"to": "ySel"}),
        *_block(root, "selB", f"{_CDL}Reals.Sources.Constant", "kind == Types.Kind.b", k=2, y={"to": "ySel"}),
    ]
    return _document(
        root,
        nodes,
        containsBlock=["inner", "gai", "optGai", "selA", "selB"],
        hasInput=["u", "uOpt"],
        hasOutput=["y", "yGai", "ySel", "yOpt"],
        hasParameter=["have_opt", "lim", "kind"],
    )


def _inner() -> dict:
    root = f"{_EX}Demo.Inner"
    nodes = [
        _parameter(root, "thr"),
        _parameter(root, "h", 0.5),
        _connector(root, "u", "RealInput", ["gre.u"]),
        _connector(root, "y", "BooleanOutput"),
        *_block(root, "gre", f"{_CDL}Reals.GreaterThreshold", t="thr", h="h", u=None, y={"to": "y"}),
    ]
    return _document(
        root, nodes, containsBlock=["gre"], hasInput=["u"], hasOutput=["y"], hasParameter=["thr", "h"]
    )


def _constants() -> dict:
    root = f"{_EX}Demo.Constants"
    node = {
        "@id": f"{root}.scale",
        "@type": "S231P:Constant",
        "S231P:isOfDataType": {"@id": "S231P:Real"},
        "S231P:label": "scale",
        "S231P:value": 2,
    }
    return _document(root, [node], hasConstant=["scale"])


def _kind() -> dict:
    return {
        "@context": {"S231P": _S231P},
        "@graph": [
            {"@id": f"{_EX}{_KIND}", "@type": "S231P:EnumerationType", "S231P:label": "Kind"},
            {"@id": f"{_EX}Kind.a", "@type": f"{_EX}{_KIND}", "S231P:label": "a"},
            {"@id": f"{_EX}Kind.b", "@type": f"{_EX}{_KIND}", "S231P:label": "b"},
        ],
    }


def _write(path: Path, document: dict) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


@pytest.fixture
def demo(tmp_path: Path) -> Path:
    """A directory as modelica-json writes it; returns the file of ``Demo.Outer``."""
    _write(tmp_path / "Demo" / "Inner.jsonld", _inner())
    _write(tmp_path / "Demo" / "Constants" / "package.jsonld", _constants())
    _write(tmp_path / "Demo" / "Types" / "Kind.jsonld", _kind())
    return _write(tmp_path / "Demo" / "Outer.jsonld", _outer())


def _blocks(doc: dict) -> dict[str, dict]:
    return {block["id"]: block["parameters"] for block in doc["blocks"]}


def _connections(doc: dict) -> set[tuple[str, str]]:
    return {(c["from"], c["to"]) for c in doc["connections"]}


def _names(entries: list[dict]) -> list[str]:
    return sorted(entry["name"] for entry in entries)


def test_composite_is_expanded_from_the_neighbouring_file(demo: Path) -> None:
    doc = cxf_to_cdl_document(demo, parameters={"lim": 3})
    assert _blocks(doc) == {
        "gai": {"k": 2},
        "inner__gre": {"t": 3, "h": 0.5},
        "selB": {"k": 2},
    }
    assert _connections(doc) == {
        ("u", "inner__gre.u"),
        ("u", "gai.u"),
        ("inner__gre.y", "y"),
        ("gai.y", "yGai"),
        ("selB.y", "ySel"),
    }
    assert _names(doc["inputs"]) == ["u"]
    assert _names(doc["outputs"]) == ["y", "yGai", "ySel"]


def test_expanded_sequence_saves_a_valid_archive(demo: Path, tmp_path: Path) -> None:
    out = tmp_path / "outer.bog"
    import_cxf(demo, parameters={"lim": 3}, dev_note=False).save(str(out))
    assert_valid_bog(out)


def test_directory_is_found_from_the_path_of_the_file(demo: Path) -> None:
    by_path = cxf_to_cdl_document(demo, parameters={"lim": 3})
    document = json.loads(demo.read_text(encoding="utf-8"))
    by_dir = cxf_to_cdl_document(document, parameters={"lim": 3}, cxf_dir=demo.parents[1])
    assert by_path == by_dir
    assert by_path == cxf_to_cdl_document(str(demo), parameters={"lim": 3}, cxf_dir=str(demo.parents[1]))


def test_true_condition_keeps_the_block_and_its_connectors(demo: Path) -> None:
    doc = cxf_to_cdl_document(demo, parameters={"lim": 3, "have_opt": True})
    assert _blocks(doc)["optGai"] == {"k": 3}
    assert {("uOpt", "optGai.u"), ("optGai.y", "yOpt")} <= _connections(doc)
    assert _names(doc["inputs"]) == ["u", "uOpt"]
    assert "yOpt" in _names(doc["outputs"])


def test_enumeration_condition_follows_the_parameter(demo: Path) -> None:
    doc = cxf_to_cdl_document(demo, parameters={"lim": 3, "kind": f"{_KIND}.a"})
    assert "selA" in _blocks(doc) and "selB" not in _blocks(doc)
    assert ("selA.y", "ySel") in _connections(doc)


def test_parameter_of_an_inner_instance_is_set_by_its_path(demo: Path) -> None:
    doc = cxf_to_cdl_document(demo, parameters={"lim": 3, "inner.h": 0.1})
    assert _blocks(doc)["inner__gre"] == {"t": 3, "h": 0.1}


def test_inner_parameter_that_does_not_exist_is_refused(demo: Path) -> None:
    with pytest.raises(CxfImportError, match=r"'inner\.hh': 'hh' is not a parameter of inner \(Demo\.Inner; it has: h, thr\)"):
        cxf_to_cdl_document(demo, parameters={"lim": 3, "inner.hh": 0.1})
    with pytest.raises(CxfImportError, match=r"'inner\.grr\.t': 'grr' is not an instance of inner \(Demo\.Inner; it has: gre\)"):
        cxf_to_cdl_document(demo, parameters={"lim": 3, "inner.grr.t": 1})
    with pytest.raises(CxfImportError, match=r"'inner\.gre\.t' names a parameter of inner\.gre, an elementary block"):
        cxf_to_cdl_document(demo, parameters={"lim": 3, "inner.gre.t": 1})
    with pytest.raises(CxfImportError, match=r"'gai\.k' names a parameter of gai, an elementary block"):
        cxf_to_cdl_document(demo, parameters={"lim": 3, "gai.k": 1})


def test_unset_parameter_reaches_the_inner_block_as_its_name(demo: Path) -> None:
    assert _blocks(cxf_to_cdl_document(demo))["inner__gre"]["t"] == "lim"
    with pytest.raises(ValueError, match=r"inner__gre.*'lim'"):
        import_cxf(demo)


def test_without_the_directory_a_composite_is_left_for_the_importer_to_refuse(demo: Path) -> None:
    document = json.loads(demo.read_text(encoding="utf-8"))
    given = {"lim": 3, "Demo.Constants.scale": 2}
    doc = cxf_to_cdl_document(document, parameters=given)
    assert next(b for b in doc["blocks"] if b["id"] == "inner")["class"] == "Demo.Inner"
    assert _blocks(doc)["gai"] == {"k": 2}
    with pytest.raises(ValueError, match="Demo.Inner"):
        import_cxf(document, parameters=given)


def test_composite_missing_from_the_directory_is_refused_with_its_path(demo: Path) -> None:
    (demo.parent / "Inner.jsonld").unlink()
    with pytest.raises(CxfImportError) as info:
        cxf_to_cdl_document(demo, parameters={"lim": 3})
    message = str(info.value)
    assert "Block 'inner' is an instance of Demo.Inner" in message
    assert str(demo.parent / "Inner.jsonld") in message
    assert "modelica-json -o cxf" in message


def test_constant_package_missing_from_the_directory_leaves_the_name(demo: Path) -> None:
    (demo.parent / "Constants" / "package.jsonld").unlink()
    assert _blocks(cxf_to_cdl_document(demo, parameters={"lim": 3}))["gai"] == {
        "k": "Demo.Constants.scale"
    }


def test_condition_on_a_parameter_without_a_value_names_the_parameter(demo: Path) -> None:
    document = json.loads(demo.read_text(encoding="utf-8"))
    have_opt = next(n for n in document["@graph"] if n["@id"].endswith(".have_opt"))
    del have_opt["S231P:value"]
    _write(demo, document)
    with pytest.raises(CxfImportError) as info:
        cxf_to_cdl_document(demo, parameters={"lim": 3})
    message = str(info.value)
    assert message.startswith("3 conditional component(s) cannot be evaluated from CXF: ")
    assert "optGai (if have_opt)" in message
    assert "No value for: have_opt. Give each one a value with parameters={...}" in message


def test_condition_inside_a_composite_names_the_instance(tmp_path: Path, demo: Path) -> None:
    inner = _inner()
    root = f"{_EX}Demo.Inner"
    inner["@graph"][0]["S231P:hasParameter"].append({"@id": f"{root}.have_alarm"})
    inner["@graph"][0]["S231P:containsBlock"].append({"@id": f"{root}.ala"})
    inner["@graph"].append(_parameter(root, "have_alarm", None, "Boolean"))
    inner["@graph"].extend(_block(root, "ala", f"{_CDL}Reals.Sources.Constant", "have_alarm", k=1))
    _write(demo.parent / "Inner.jsonld", inner)
    with pytest.raises(CxfImportError, match=r"inner\.ala \(if have_alarm\).*No value for: inner\.have_alarm"):
        cxf_to_cdl_document(demo, parameters={"lim": 3})
    doc = cxf_to_cdl_document(demo, parameters={"lim": 3, "inner.have_alarm": True})
    assert _blocks(doc)["inner__ala"] == {"k": 1}


def _conditional(condition: Any) -> dict:
    """A sequence whose block ``blk`` is declared with ``if condition``."""
    root = f"{_EX}Demo.Cond"
    nodes = [
        _parameter(root, "a", True, "Boolean"),
        _parameter(root, "b", False, "Boolean"),
        _parameter(root, "c", None, "Boolean"),
        _parameter(root, "n", 3, "Integer"),
        _parameter(root, "x", 1.5),
        _parameter(root, "m", "n + 1", "Integer"),
        _parameter(root, "both", "a and not b", "Boolean"),
        _parameter(root, "kind", "Types.Kind.b", "String"),
        *_block(root, "blk", f"{_CDL}Reals.Sources.Constant", k=1),
    ]
    blk = next(n for n in nodes if n["@id"].endswith(".blk"))
    blk["S231P:isConditionalComponent"] = True
    blk["S231P:conditionalExpression"] = condition
    return _document(
        root, nodes, containsBlock=["blk"], hasParameter=["a", "b", "c", "n", "x", "m", "both", "kind"]
    )


@pytest.mark.parametrize(
    ("condition", "present"),
    [
        ("a", True),
        ("not a", False),
        ("a and b", False),
        ("a or b", True),
        ("b and c", False),
        ("a or c", True),
        ("not (b or not a)", True),
        ("both", True),
        ("a == true", True),
        ("n > 2", True),
        ("n <> 3", False),
        ("x*2 >= 3", True),
        ("m == 4", True),
        ("-n < 0 and 2^n == 8", True),
        ("kind == Types.Kind.b", True),
        ("kind == Demo.Types.Kind.b", True),
        ("kind == Types.Kind.a", False),
        ("kind <> Types.Kind.a", True),
        ({"@value": "not a"}, False),
        (True, True),
    ],
)
def test_condition_is_evaluated_from_the_parameters(condition: Any, present: bool) -> None:
    doc = cxf_to_cdl_document(_conditional(condition))
    assert [block["id"] for block in doc["blocks"]] == (["blk"] if present else [])


@pytest.mark.parametrize(
    ("condition", "present_when_false"), [("c", False), ("a and c", False), ("b or not c", True)]
)
def test_condition_that_needs_an_unset_parameter_names_it(
    condition: str, present_when_false: bool
) -> None:
    with pytest.raises(CxfImportError, match=r"blk \(if .*\)\. No value for: c\. Give each one"):
        cxf_to_cdl_document(_conditional(condition))
    doc = cxf_to_cdl_document(_conditional(condition), parameters={"c": False})
    assert bool(doc["blocks"]) is present_when_false


@pytest.mark.parametrize(
    "condition", ["other", "size(u, 1) > 1", "kind > 2", "n", "a == 1", "a and", "n/0 > 1", None]
)
def test_condition_that_is_not_over_the_parameters_is_refused(condition: Any) -> None:
    with pytest.raises(CxfImportError) as info:
        cxf_to_cdl_document(_conditional(condition))
    message = str(info.value)
    assert message.startswith("1 conditional component(s) cannot be evaluated from CXF: blk")
    assert "The condition is not an expression over the block's parameters." in message
    assert "bog_builder.cdl.flatten" in message


def test_block_parameter_written_as_a_condition_is_evaluated() -> None:
    document = _conditional("a")
    k = next(n for n in document["@graph"] if n["@id"].endswith(".blk.k"))
    for text, value in (("kind == Types.Kind.b", True), ("a and b", False), ("m*x", 6.0)):
        k["S231P:value"] = text
        assert _blocks(cxf_to_cdl_document(document))["blk"] == {"k": value}
    k["S231P:value"] = "a and c"
    assert _blocks(cxf_to_cdl_document(document))["blk"] == {"k": "a and c"}


def test_constant_of_the_sequence_itself_is_read() -> None:
    document = _conditional("a")
    root = f"{_EX}Demo.Cond"
    document["@graph"][0]["S231P:hasConstant"] = [{"@id": f"{root}.cp"}]
    document["@graph"].append(
        {"@id": f"{root}.cp", "@type": "S231P:Constant", "S231P:label": "cp", "S231P:value": 4184}
    )
    next(n for n in document["@graph"] if n["@id"].endswith(".blk.k"))["S231P:value"] = "cp/2"
    assert _blocks(cxf_to_cdl_document(document))["blk"] == {"k": 2092}
    with pytest.raises(CxfImportError, match="'cp' is not a parameter of this block"):
        cxf_to_cdl_document(document, parameters={"cp": 1})


def test_array_instance_to_scalar_output_is_refused(demo: Path) -> None:
    """gai[lim] → scalar yGai must not invent yGai1..N (those targets do not export)."""
    document = json.loads(demo.read_text(encoding="utf-8"))
    gai = next(n for n in document["@graph"] if n["@id"].endswith(".gai"))
    gai["S231P:isArray"] = True
    gai["S231P:label"] = "gai[lim]"
    gai["S231P:numberDimensions"] = 1
    gai["S231P:sizeOfDimensions"] = "(lim)"
    with pytest.raises(CxfImportError, match=r"scalar connector 'yGai'|to scalar connector"):
        cxf_to_cdl_document(document, parameters={"lim": 3}, cxf_dir=demo.parents[1])


def test_array_instance_with_matching_vector_output_exports(demo: Path, tmp_path: Path) -> None:
    """Declared array output of the same extent expands, imports, and saves."""
    from bog_builder.bog_inspect import inspect_bog_archive
    from bog_builder.cdl.cxf_importer import import_cxf

    document = json.loads(demo.read_text(encoding="utf-8"))
    gai = next(n for n in document["@graph"] if n["@id"].endswith(".gai"))
    gai["S231P:isArray"] = True
    gai["S231P:label"] = "gai[lim]"
    gai["S231P:numberDimensions"] = 1
    gai["S231P:sizeOfDimensions"] = "(lim)"
    ygai = next(n for n in document["@graph"] if n["@id"].endswith(".yGai"))
    ygai["S231P:isArray"] = True
    ygai["S231P:label"] = "yGai[lim]"
    ygai["S231P:numberDimensions"] = 1
    ygai["S231P:sizeOfDimensions"] = "(lim)"
    doc = cxf_to_cdl_document(document, parameters={"lim": 3}, cxf_dir=demo.parents[1])
    assert _blocks(doc) == {
        "gai1": {"k": 2},
        "gai2": {"k": 2},
        "gai3": {"k": 2},
        "inner__gre": {"t": 3, "h": 0.5},
        "selB": {"k": 2},
    }
    assert {("u", "gai1.u"), ("u", "gai2.u"), ("u", "gai3.u")} <= _connections(doc)
    assert {("gai1.y", "yGai1"), ("gai2.y", "yGai2"), ("gai3.y", "yGai3")} <= _connections(doc)
    assert {"yGai1", "yGai2", "yGai3"} <= {o["name"] for o in doc["outputs"]}
    builder = import_cxf(document, parameters={"lim": 3}, cxf_dir=demo.parents[1], dev_note=False)
    path = tmp_path / "array_vector.bog"
    builder.save(str(path))
    assert inspect_bog_archive(path).errors == []


def test_array_instance_with_unknown_size_is_refused(demo: Path) -> None:
    document = json.loads(demo.read_text(encoding="utf-8"))
    next(n for n in document["@graph"] if n["@id"].endswith(".gai"))["S231P:isArray"] = True
    with pytest.raises(CxfImportError) as info:
        cxf_to_cdl_document(document, parameters={"lim": 3}, cxf_dir=demo.parents[1])
    assert "array has no S231P:sizeOfDimensions" in str(info.value)
    assert "bog_builder.cdl.flatten" in str(info.value)


def test_array_instance_whose_condition_is_false_is_not_expanded(demo: Path) -> None:
    document = json.loads(demo.read_text(encoding="utf-8"))
    opt = next(n for n in document["@graph"] if n["@id"].endswith(".optGai"))
    opt["S231P:isArray"] = True
    opt["S231P:label"] = "optGai[lim]"
    opt["S231P:sizeOfDimensions"] = "(lim)"
    doc = cxf_to_cdl_document(document, parameters={"lim": 3}, cxf_dir=demo.parents[1])
    assert "optGai" not in _blocks(doc)
    assert not any(name.startswith("optGai") for name in _blocks(doc))


def test_two_drivers_of_one_connector_are_refused(demo: Path) -> None:
    document = json.loads(demo.read_text(encoding="utf-8"))
    for node in document["@graph"]:
        if node["@id"].endswith((".selA", ".selB")):
            del node["S231P:isConditionalComponent"], node["S231P:conditionalExpression"]
    with pytest.raises(ValueError, match="ySel"):
        import_cxf(document, parameters={"lim": 3}, cxf_dir=demo.parents[1])


def test_class_name_that_is_not_a_class_path_is_not_looked_up(demo: Path, tmp_path: Path) -> None:
    """A class name becomes a file path, so one that is not a dotted name is not read."""
    outside = _write(tmp_path.parent / f"{tmp_path.name}_outside" / "Inner.jsonld", _inner())
    target = str(outside.with_suffix(""))
    if "." in target or not outside.is_absolute():
        pytest.skip("temporary path cannot be written as a class name")
    document = json.loads(demo.read_text(encoding="utf-8"))
    inner = next(n for n in document["@graph"] if n["@id"].endswith(".inner"))
    inner["@type"] = f"{_EX}x.{target}"
    with pytest.raises(CxfImportError, match="Block 'inner' .* its name is not a class name"):
        import_cxf(document, parameters={"lim": 3}, cxf_dir=demo.parents[1])


def test_cxf_dir_must_be_a_directory(demo: Path) -> None:
    with pytest.raises(CxfImportError, match="is not a directory"):
        read_cxf(demo, cxf_dir=demo)


def test_unreadable_file_is_a_cxf_import_error(tmp_path: Path) -> None:
    with pytest.raises(CxfImportError, match="cannot read"):
        read_cxf(tmp_path / "Missing.jsonld")
    broken = tmp_path / "Broken.jsonld"
    broken.write_text("[1, 2]", encoding="utf-8")
    with pytest.raises(CxfImportError, match="is not a JSON object"):
        read_cxf(broken)


def test_importer_and_graph_view_read_the_same_blocks(demo: Path) -> None:
    sequence = read_cxf(demo)
    assert sequence.cdl_class == "Demo.Outer"
    assert {block.name: block.cdl_class for block in sequence.blocks} == {
        "inner": "Demo.Inner",
        "gai": "Buildings.Controls.OBC.CDL.Reals.MultiplyByParameter",
        "optGai": "Buildings.Controls.OBC.CDL.Reals.MultiplyByParameter",
        "selA": "Buildings.Controls.OBC.CDL.Reals.Sources.Constant",
        "selB": "Buildings.Controls.OBC.CDL.Reals.Sources.Constant",
    }
    graph = cxf_jsonld_to_graph(demo)
    assert {block["path"]: block["class"] for block in graph["blocks"]} == {
        block.name: block.cdl_class
        for block in sequence.blocks
        if block.cdl_class.startswith("Buildings.Controls.OBC.CDL.")
    }
    assert next(b for b in graph["blocks"] if b["path"] == "gai")["parameters"] == {
        "k": "Demo.Constants.scale"
    }
    assert {"from": "Outer.u", "to": "gai.u"} in graph["connections"]


def test_graph_view_reads_a_relative_class_name_as_the_importer_does(demo: Path) -> None:
    text = demo.read_text(encoding="utf-8")
    document = json.loads(text.replace("#Demo.Outer", "#Buildings.Controls.OBC.CDL.Reals.Validation.Outer"))
    gai = next(n for n in document["@graph"] if n["@id"].endswith(".gai"))
    gai["@type"] = f"{_EX}Reals.MultiplyByParameter"
    path = _write(demo.parent / "Relative.jsonld", document)
    classes = {block["path"]: block["class"] for block in cxf_jsonld_to_graph(path)["blocks"]}
    assert classes["gai"] == "Buildings.Controls.OBC.CDL.Reals.MultiplyByParameter"


def _pybog(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "bog_builder.cli", *args], capture_output=True, text=True, check=False
    )


def test_cli_converts_a_sequence_with_composites(demo: Path, tmp_path: Path) -> None:
    out = tmp_path / "outer.bog"
    done = _pybog("convert", str(demo), "-o", str(out), "--param", "lim=3")
    assert done.returncode == 0, done.stderr
    assert_valid_bog(out)

    copy = _write(tmp_path / "elsewhere" / "Outer.jsonld", json.loads(demo.read_text(encoding="utf-8")))
    args = ("convert", str(copy), "-o", str(out), "--param", "lim=3")
    refused = _pybog(*args, "--param", "Demo.Constants.scale=2")
    assert refused.returncode != 0 and "Demo.Inner" in refused.stderr
    given = _pybog(*args, "--cxf-dir", str(demo.parents[1]))
    assert given.returncode == 0, given.stderr


def test_cli_refuses_cxf_dir_for_cdl_json(tmp_path: Path) -> None:
    source = tmp_path / "and.json"
    block = {"id": "and1", "class": "Buildings.Controls.OBC.CDL.Logical.And"}
    source.write_text(json.dumps({"name": "and", "blocks": [block], "connections": []}), encoding="utf-8")
    done = _pybog("convert", str(source), "-o", str(tmp_path / "and.bog"), "--cxf-dir", str(tmp_path))
    assert done.returncode == 2
    assert "--cxf-dir applies to CXF input only" in done.stderr
