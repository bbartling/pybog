"""Current CDL names, thresholds, rounding, integer math, and TimeTable import."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pytest

from bog_builder.cdl import import_cdl_json
from bog_builder.cdl.timed_simulator import time_table_value, timed_graph_from_builder

REPO = Path(__file__).resolve().parents[2]
SOURCES = REPO / "examples" / "cdl_bogs" / "sources" / "elementary"
CDL = "Buildings.Controls.OBC.CDL"


def _run(document: dict, external: dict) -> dict:
    graph = timed_graph_from_builder(import_cdl_json(document))
    graph.reset(0.0)
    return graph.evaluate(external)


def _one(cls: str, params: dict, u: float | bool) -> float | bool:
    doc = {
        "name": "t",
        "inputs": [{"name": "u", "type": "boolean" if isinstance(u, bool) else "real"}],
        "outputs": [],
        "blocks": [{"id": "b1", "class": f"{CDL}.{cls}", "parameters": params}],
        "connections": [{"from": "u", "to": "b1.u"}],
    }
    return _run(doc, {"u": u})["b1"]["out"]


@pytest.mark.parametrize(
    ("u", "n", "expected"),
    [
        (2.5, 0, 3.0),
        (2.4, 0, 2.0),
        (-2.5, 0, -3.0),
        (-2.4, 0, -2.0),
        (0.0, 0, 0.0),
        (1.26, 1, 1.3),
        (-1.25, 1, -1.3),
        (126.0, -1, 130.0),
    ],
)
def test_round_matches_cdl(u: float, n: int, expected: float) -> None:
    assert abs(float(_one("Reals.Round", {"n": n}, u)) - expected) <= 1e-9


@pytest.mark.parametrize(("u", "expected"), [(2.5, 3), (-2.5, -3), (-0.4, 0), (0.6, 1)])
def test_real_to_integer_rounds_half_away(u: float, expected: int) -> None:
    assert float(_one("Conversions.RealToInteger", {}, u)) == expected


def test_boolean_to_integer_and_add_parameter() -> None:
    params = {"integerTrue": 3, "integerFalse": -1}
    assert float(_one("Conversions.BooleanToInteger", params, True)) == 3
    assert float(_one("Conversions.BooleanToInteger", params, False)) == -1
    assert float(_one("Integers.AddParameter", {"p": 5}, 2.0)) == 7
    assert float(_one("Reals.AddParameter", {"p": 0.5}, 2.0)) == 2.5


def test_thresholds_without_hysteresis() -> None:
    assert _one("Integers.GreaterThreshold", {"t": 2}, 3.0) is True
    assert _one("Integers.GreaterEqualThreshold", {"t": 2}, 2.0) is True
    assert _one("Integers.LessThreshold", {"t": 2}, 2.0) is False
    assert _one("Integers.LessEqualThreshold", {"t": 2}, 2.0) is True


def test_less_threshold_hysteresis_holds_until_t_plus_h() -> None:
    doc = {
        "name": "t",
        "inputs": [{"name": "u", "type": "real"}],
        "outputs": [],
        "blocks": [{"id": "b1", "class": f"{CDL}.Reals.LessThreshold", "parameters": {"t": 2, "h": 1}}],
        "connections": [{"from": "u", "to": "b1.u"}],
    }
    graph = timed_graph_from_builder(import_cdl_json(doc))
    graph.reset(0.0)
    seq = [(1.0, True), (2.5, True), (3.0, False), (2.5, False), (1.9, True)]
    for u, expected in seq:
        graph.advance(0.1)
        assert graph.evaluate({"u": u})["b1"]["out"] is expected, u


def test_multi_max_min_chain() -> None:
    for cls, expected in (("MultiMax", 5.0), ("MultiMin", -1.0)):
        vals = [2.0, 5.0, -1.0, 3.0]
        doc = {
            "name": "t",
            "inputs": [{"name": f"u{i}", "type": "real"} for i in range(1, 5)],
            "outputs": [],
            "blocks": [{"id": "m", "class": f"{CDL}.Reals.{cls}", "parameters": {"nin": 4}}],
            "connections": [{"from": f"u{i}", "to": f"m.u{i}"} for i in range(1, 5)],
        }
        out = _run(doc, {f"u{i}": v for i, v in enumerate(vals, start=1)})
        assert float(out["m"]["out"]) == expected


def test_time_table_constant_and_linear_segments() -> None:
    table = json.dumps([[0, 0], [0.3, 1], [0.5, 0], [1, 2]])
    const = {"table": table, "smoothness": "ConstantSegments"}
    assert time_table_value(const, 0.29) == 0
    assert time_table_value(const, 0.3) == 1
    assert time_table_value(const, 0.6) == 0
    linear = {"table": table, "smoothness": "LinearSegments", "extrapolation": "HoldLastPoint"}
    assert abs(time_table_value(linear, 0.75) - 1.0) <= 1e-12
    assert time_table_value(linear, 5.0) == 2


@pytest.mark.parametrize(
    "stem",
    [
        "reals_round",
        "reals_greater_threshold",
        "reals_less",
        "conversion_real_to_integer",
        "integers_multi_sum",
        "reals_multi_max",
    ],
)
def test_elementary_sources_save_stock_only(stem: str, tmp_path: Path) -> None:
    document = json.loads((SOURCES / f"{stem}.json").read_text(encoding="utf-8"))
    out = tmp_path / f"{stem}.bog"
    import_cdl_json(document).save(str(out))
    with zipfile.ZipFile(out) as zf:
        xml = zf.read("file.xml").decode("utf-8")
    assert "cdlSim" not in xml
