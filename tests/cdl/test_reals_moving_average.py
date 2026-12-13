"""Reals.MovingAverage: offline cdlSim windowed mean (zero-order-held input)."""

from __future__ import annotations

import pytest

from bog_builder.cdl import import_cdl_json
from bog_builder.cdl.mapping import coverage_summary, lookup_cdl_mapping, unmapped_cdl_classes
from bog_builder.cdl.timed_simulator import timed_graph_from_builder

CDL = "Buildings.Controls.OBC.CDL.Reals.MovingAverage"


def _doc(*, delta: float = 2.0) -> dict:
    return {
        "name": "reals_moving_average",
        "inputs": [{"name": "u", "type": "real", "default": 0.0}],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [
            {
                "id": "avg",
                "class": CDL,
                "parameters": {"delta": delta},
            }
        ],
        "connections": [
            {"from": "u", "to": "avg.u"},
            {"from": "avg.y", "to": "y"},
        ],
    }


def _analytic_zoh_mean(
    samples: list[tuple[float, float]], *, delta: float, t: float, t0: float = 0.0
) -> float:
    """Independent window mean of a zero-order-held piecewise-constant u(t).

    ``samples`` are ``(t_i, u_i)`` change points; ``u`` holds ``u_i`` on
    ``[t_i, t_{i+1})``. The integral over ``[max(t0, t-delta), t]`` is divided
    by ``delta`` after startup (``t >= t0 + delta``), else by ``t - t0 + 1e-3``.
    """
    if not samples:
        return 0.0
    ordered = sorted(samples)
    # Extend hold through ``t``.
    points = list(ordered)
    if points[-1][0] < t:
        points.append((t, points[-1][1]))

    def u_at(tau: float) -> float:
        val = points[0][1]
        for ti, ui in points:
            if ti <= tau + 1e-15:
                val = ui
            else:
                break
        return val

    left = max(t0, t - delta)
    # Integrate with the held value on each sample interval intersecting [left, t].
    knots = sorted({left, t, *(ti for ti, _ in points if left < ti < t)})
    mu = 0.0
    for a, b in zip(knots, knots[1:], strict=False):
        mu += u_at(a) * (b - a)
    if t >= t0 + delta and delta > 0:
        return mu / delta
    return mu / (t - t0 + 1e-3)


def test_moving_average_is_mapped_offline() -> None:
    assert CDL not in unmapped_cdl_classes()
    mapping = lookup_cdl_mapping(CDL)
    assert mapping is not None and mapping.offline_only
    assert mapping.kitcontrol_type == "cdlSim:MovingAverage"
    summary = coverage_summary()
    assert summary["total"] == 132
    assert summary["unsupported"] <= 21
    assert summary["offline_only"] >= 8
    assert summary["mapped"] >= 111
    assert CDL not in unmapped_cdl_classes()


def test_moving_average_constant_input_reaches_value() -> None:
    """After δ elapses, a constant u averages to itself."""
    builder = import_cdl_json(_doc(delta=2.0))
    assert builder._components["avg"]["type"] == "cdlSim:MovingAverage"
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    out = {"avg": {"y": 0.0}}
    for _ in range(20):
        out = graph.evaluate({"u": 4.0})
        graph.advance(0.1)
    # After 20 advances time is 2.0; one more evaluate in mode.
    out = graph.evaluate({"u": 4.0})
    assert abs(float(out["avg"]["y"]) - 4.0) < 0.05


def test_moving_average_step_at_window_edge_stays_zero() -> None:
    """Codex repro: δ=2, step 0→10 at t=3 must still read 0 at that instant.

    First differing timestamp against the old (current-u) integrator would be
    t=3.0 (returned 2.5 with dt=0.5).
    """
    graph = timed_graph_from_builder(import_cdl_json(_doc(delta=2.0)))
    graph.reset(0.0)
    dt = 0.5
    samples: list[tuple[float, float]] = [(0.0, 0.0)]
    first_bad: float | None = None
    y_at_3 = y_at_35 = None
    # Run through t=3.5 inclusive (0, 0.5, …, 3.5) → 8 evaluates.
    for _ in range(8):
        u = 10.0 if graph.time >= 3.0 - 1e-12 else 0.0
        if not samples or samples[-1][1] != u:
            samples.append((graph.time, u))
        y = float(graph.evaluate({"u": u})["avg"]["y"])
        expected = _analytic_zoh_mean(samples, delta=2.0, t=graph.time)
        if abs(y - expected) > 1e-9 and first_bad is None:
            first_bad = graph.time
        if abs(graph.time - 3.0) < 1e-12:
            y_at_3 = y
            assert y == pytest.approx(0.0, abs=1e-9)
        if abs(graph.time - 3.5) < 1e-12:
            y_at_35 = y
            assert y == pytest.approx(2.5, abs=1e-9)
        assert y == pytest.approx(expected, abs=1e-9)
        graph.advance(dt)
    assert first_bad is None
    assert y_at_3 == pytest.approx(0.0, abs=1e-9)
    assert y_at_35 == pytest.approx(2.5, abs=1e-9)


def test_moving_average_falling_edge_and_nonintegral_ratio() -> None:
    """Falling edge at a non-integral δ/dt ratio; irregular advances; re-eval."""
    graph = timed_graph_from_builder(import_cdl_json(_doc(delta=1.0)))
    graph.reset(0.0)
    samples: list[tuple[float, float]] = [(0.0, 10.0)]
    # Irregular steps totaling past δ.
    for dt in (0.2, 0.3, 0.5, 0.1, 0.4):
        y = float(graph.evaluate({"u": 10.0})["avg"]["y"])
        assert y == pytest.approx(
            _analytic_zoh_mean(samples, delta=1.0, t=graph.time), abs=1e-9
        )
        # Same-time re-evaluate must not double-integrate.
        y2 = float(graph.evaluate({"u": 10.0})["avg"]["y"])
        assert y2 == pytest.approx(y, abs=1e-12)
        graph.advance(dt)
    # Fall to 0 at current time — output still holds the prior window mean.
    t_fall = graph.time
    samples.append((t_fall, 0.0))
    y_at_fall = float(graph.evaluate({"u": 0.0})["avg"]["y"])
    assert y_at_fall == pytest.approx(
        _analytic_zoh_mean(samples, delta=1.0, t=t_fall), abs=1e-9
    )
    graph.advance(0.25)
    y_after = float(graph.evaluate({"u": 0.0})["avg"]["y"])
    assert y_after == pytest.approx(
        _analytic_zoh_mean(samples, delta=1.0, t=graph.time), abs=1e-9
    )
    assert y_after < y_at_fall


def test_moving_average_reset_restarts_window() -> None:
    graph = timed_graph_from_builder(import_cdl_json(_doc(delta=1.0)))
    graph.reset(0.0)
    for _ in range(5):
        graph.evaluate({"u": 8.0})
        graph.advance(0.2)
    assert float(graph.evaluate({"u": 8.0})["avg"]["y"]) == pytest.approx(8.0, abs=0.05)
    graph.reset(0.0)
    assert float(graph.evaluate({"u": 0.0})["avg"]["y"]) == pytest.approx(0.0, abs=1e-9)


def test_moving_average_step_change_lags_window() -> None:
    builder = import_cdl_json(_doc(delta=1.0))
    graph = timed_graph_from_builder(builder)
    graph.reset(0.0)
    for _ in range(15):
        graph.evaluate({"u": 0.0})
        graph.advance(0.1)
    ys = []
    for _ in range(15):
        out = graph.evaluate({"u": 10.0})
        ys.append(float(out["avg"]["y"]))
        graph.advance(0.1)
    # Instant of the step: still the old window (zeros).
    assert ys[0] == pytest.approx(0.0, abs=1e-9)
    assert ys[-1] > 8.0


def test_moving_average_cannot_save_stock_archive(tmp_path) -> None:
    builder = import_cdl_json(_doc())
    with pytest.raises(ValueError, match="cdlSim"):
        builder.save(str(tmp_path / "moving_average.bog"))
