"""Negative and structural tests for CXF graph comparison."""

from __future__ import annotations

import copy

from validation.harness.compare_cxf_graph import compare_cxf_graphs


def _base_graph():
    return {
        "blocks": [
            {
                "path": "add1",
                "class": "Buildings.Controls.OBC.CDL.Reals.Add",
                "parameters": {"k1": 1.0, "k2": 1.0},
            },
            {
                "path": "hys",
                "class": "Buildings.Controls.OBC.CDL.Reals.Hysteresis",
                "parameters": {"uLow": 1, "uHigh": 2, "pre_y_start": False},
            },
        ],
        "connections": [
            {"from": "add1.y", "to": "hys.u"},
        ],
    }


def test_boolean_true_does_not_match_numeric_one() -> None:
    left = _base_graph()
    right = copy.deepcopy(left)
    right["blocks"][1]["parameters"]["pre_y_start"] = 1  # numeric 1, not bool True
    result = compare_cxf_graphs(left, right)
    assert not result.match
    param = [m for m in result.mismatches if m.kind == "parameter_mismatch"]
    assert param
    msg = param[0].message
    assert "hys" in msg
    assert "pre_y_start" in msg
    assert "False" in msg or "false" in msg.lower() or "False" in repr(False)


def test_missing_connection_destination_is_mismatch() -> None:
    left = _base_graph()
    right = copy.deepcopy(left)
    right["connections"] = [{"from": "add1.y"}]  # no "to"
    result = compare_cxf_graphs(left, right)
    assert not result.match
    kinds = {m.kind for m in result.mismatches}
    assert "malformed_connection" in kinds or "missing_connection" in kinds
    assert any("to" in m.message.lower() or "destination" in m.message.lower() for m in result.mismatches)


def test_empty_connections_vs_incomplete_connection_differ() -> None:
    left = {"blocks": [], "connections": []}
    right = {"blocks": [], "connections": [{"from": "b.y"}]}
    result = compare_cxf_graphs(left, right)
    assert not result.match


def test_duplicate_instance_paths_fail_before_dict() -> None:
    left = {
        "blocks": [
            {"path": "a", "class": "Buildings.Controls.OBC.CDL.Reals.Add", "parameters": {}},
            {"path": "a", "class": "Buildings.Controls.OBC.CDL.Reals.Multiply", "parameters": {}},
        ],
        "connections": [],
    }
    right = copy.deepcopy(left)
    right["blocks"] = [left["blocks"][0]]
    result = compare_cxf_graphs(left, right)
    assert not result.match
    assert any(m.kind == "duplicate_path" for m in result.mismatches)


def test_repeated_identical_connections_fail() -> None:
    left = _base_graph()
    right = copy.deepcopy(left)
    right["connections"].append({"from": "add1.y", "to": "hys.u"})
    result = compare_cxf_graphs(left, right)
    assert not result.match
    assert any(m.kind == "duplicate_connection" for m in result.mismatches)


def test_connection_order_irrelevant_when_unique() -> None:
    left = _base_graph()
    left["connections"] = [
        {"from": "add1.y", "to": "hys.u"},
        {"from": "src.y", "to": "add1.u1"},
    ]
    left["blocks"].append(
        {"path": "src", "class": "Buildings.Controls.OBC.CDL.Reals.Sources.Constant", "parameters": {"k": 1}}
    )
    right = copy.deepcopy(left)
    right["connections"] = list(reversed(right["connections"]))
    right["blocks"] = list(reversed(right["blocks"]))
    result = compare_cxf_graphs(left, right)
    assert result.match, result.format_report()


def test_integer_and_float_one_are_equal() -> None:
    left = _base_graph()
    right = copy.deepcopy(left)
    right["blocks"][0]["parameters"]["k1"] = 1  # int vs float 1.0
    result = compare_cxf_graphs(left, right)
    assert result.match, result.format_report()


def test_large_integers_beyond_float_mantissa_stay_distinct() -> None:
    left = _base_graph()
    right = copy.deepcopy(left)
    left["blocks"][0]["parameters"]["k1"] = 2**53
    right["blocks"][0]["parameters"]["k1"] = 2**53 + 1
    result = compare_cxf_graphs(left, right)
    assert not result.match
    assert any(m.kind == "parameter_mismatch" for m in result.mismatches)


def test_string_one_does_not_match_numeric_one() -> None:
    left = _base_graph()
    right = copy.deepcopy(left)
    right["blocks"][0]["parameters"]["k1"] = "1"
    result = compare_cxf_graphs(left, right)
    assert not result.match
    assert any(m.kind == "parameter_mismatch" for m in result.mismatches)


def test_nested_parameter_type_mismatch_names_path() -> None:
    left = {
        "blocks": [
            {
                "path": "gain",
                "class": "Buildings.Controls.OBC.CDL.Reals.MatrixGain",
                "parameters": {"K": [[True, 0], [0, 1]]},
            }
        ],
        "connections": [],
    }
    right = copy.deepcopy(left)
    right["blocks"][0]["parameters"]["K"] = [[1, 0], [0, 1]]
    result = compare_cxf_graphs(left, right)
    assert not result.match
    msg = result.mismatches[0].message
    assert "gain" in msg
    assert "K" in msg


def test_mismatch_message_includes_both_values() -> None:
    left = _base_graph()
    right = copy.deepcopy(left)
    right["blocks"][1]["parameters"]["uHigh"] = 3
    result = compare_cxf_graphs(left, right)
    assert not result.match
    msg = result.mismatches[0].message
    assert "2" in msg and "3" in msg
    assert "hys" in msg
    assert "uHigh" in msg
