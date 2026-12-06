"""Wire-sheet tier layout: feedback groups (SCCs) and downstream placement."""

from __future__ import annotations

import json
from pathlib import Path

from bog_builder import BogFolderBuilder
from bog_builder.bog_inspect import normalize_bog_xml, read_bog_xml
from bog_builder.cdl import import_cdl_json

REPO = Path(__file__).resolve().parents[1]
TRIM_RESPOND = REPO / "examples/cdl_bogs/sources/g36/g36_duct_static_trim_respond.json"


def _tiers(b: BogFolderBuilder) -> dict[str, int]:
    scope = {n: d for n, d in b._components.items() if b._component_to_folder.get(n) == (b.folder_name,)}
    return {name: i for i, level in enumerate(b._calculate_levels(scope)) for name in level}


def _loop_builder() -> BogFolderBuilder:
    # Src -> A -> B -> A (feedback), B -> Down -> Sink
    b = BogFolderBuilder("LoopLayout")
    b.add_numeric_writable("Src", default_value=1.0)
    b.add_add("A")
    b.add_add("B")
    b.add_add("Down")
    b.add_numeric_writable("Sink", default_value=0.0)
    b.add_link("Src", "out", "A", "inA")
    b.add_link("A", "out", "B", "inA")
    b.add_link("B", "out", "A", "inB")
    b.add_link("B", "out", "Down", "inA")
    b.add_link("Down", "out", "Sink", "in10")
    return b


def test_feedback_group_shares_one_tier_and_downstream_follows() -> None:
    t = _tiers(_loop_builder())
    assert t["A"] == t["B"]
    assert t["Src"] < t["A"] < t["Down"] < t["Sink"]


def test_acyclic_layering_is_unchanged() -> None:
    b = BogFolderBuilder("Chain")
    b.add_numeric_writable("X", default_value=1.0)
    b.add_numeric_writable("Y", default_value=2.0)
    b.add_add("Sum")
    b.add_numeric_writable("Out", default_value=0.0)
    b.add_link("X", "out", "Sum", "inA")
    b.add_link("Y", "out", "Sum", "inB")
    b.add_link("Sum", "out", "Out", "in10")
    scope = dict(b._components)
    assert b._calculate_levels(scope) == [["X", "Y"], ["Sum"], ["Out"]]


def test_trim_respond_output_is_right_of_feedback_group() -> None:
    doc = json.loads(TRIM_RESPOND.read_text(encoding="utf-8"))
    t = _tiers(import_cdl_json(doc))
    loop = ["tr__add", "tr__hi", "tr__out", "tr__state"]
    assert len({t[n] for n in loop}) == 1
    assert t["Duct_Static_SP"] > t["tr__out"]
    assert t["Duct_Static_SP"] == max(t.values())


def test_layout_is_deterministic_across_builds(tmp_path: Path) -> None:
    doc = json.loads(TRIM_RESPOND.read_text(encoding="utf-8"))
    xmls = []
    for i in range(3):
        path = tmp_path / f"tr{i}.bog"
        import_cdl_json(doc).save(str(path))
        xmls.append(normalize_bog_xml(read_bog_xml(path)))
    assert xmls[0] == xmls[1] == xmls[2]
    loop = [_loop_builder()._calculate_levels(dict(_loop_builder()._components)) for _ in range(3)]
    assert loop[0] == loop[1] == loop[2]
