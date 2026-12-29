"""Delivery mode requires reference simulation and functional testing."""

from bog_builder.engineering import FAIL, NOT_RUN, PASS, required_gates_passed


def _report(**stage_overrides):
    stages = {
        "openmodelica_syntax": PASS,
        "modelica_compilation": PASS,
        "cdl_compliance": PASS,
        "cxf_translation": PASS,
        "bog_generation": PASS,
        "offline_graph_validation": PASS,
        "reference_simulation": NOT_RUN,
        "functional_testing": NOT_RUN,
    }
    stages.update(stage_overrides)
    return {"stages": stages, "build_mode": "exploratory"}


def test_exploratory_allows_skipped_functional():
    assert required_gates_passed(_report(), delivery=False) is True


def test_delivery_rejects_not_run_reference():
    assert (
        required_gates_passed(
            _report(reference_simulation=NOT_RUN, functional_testing=PASS),
            delivery=True,
        )
        is False
    )


def test_delivery_rejects_not_run_functional():
    assert (
        required_gates_passed(
            _report(reference_simulation=PASS, functional_testing=NOT_RUN),
            delivery=True,
        )
        is False
    )


def test_delivery_rejects_failed_stages():
    assert (
        required_gates_passed(
            _report(reference_simulation=PASS, functional_testing=FAIL),
            delivery=True,
        )
        is False
    )


def test_delivery_requires_both_pass():
    report = _report(reference_simulation=PASS, functional_testing=PASS)
    report["build_mode"] = "delivery"
    assert required_gates_passed(report, delivery=True) is True