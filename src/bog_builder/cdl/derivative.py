"""Official CDL Reals.Derivative (filtered) for offline replay.

T * dx/dt = u - x
y = (k / T_nonZero) * (u - x)

Ported from normalframework/obc (ISC per that package's package.json),
Buildings/Controls/OBC/CDL/Reals/Derivative.js. State is advanced once per
settled time step, not inside the combinational relaxer.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass

_EPS = sys.float_info.epsilon


@dataclass
class DerivativeState:
    y_start: float = 0.0
    x: float | None = None
    y: float = 0.0

    def step(self, u: float, k: float, t_const: float, dt: float) -> float:
        t_nz = max(float(t_const), 100.0 * _EPS)
        step = max(float(dt), _EPS)
        if self.x is None:
            if abs(k) < _EPS:
                self.x = float(u)
            else:
                self.x = float(u) - (float(t_const) * self.y_start) / float(k)
        y = (float(k) / t_nz) * (float(u) - self.x)
        self.x = self.x + step * ((float(u) - self.x) / t_nz)
        self.y = y
        return y


def state_from_props(props: dict) -> DerivativeState:
    return DerivativeState(y_start=float(props.get("y_start", 0.0)))
