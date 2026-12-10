"""Elementary CDL blocks as plain Python classes (issue #80 emitter target).

These are independent of Niagara and of the offline kitControl simulator.
Expected values in tests must come from an oracle, never from these classes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


class UnmappedCdlBlockError(ValueError):
    """Raised when the emitter meets a CDL class it does not support."""


@dataclass
class RealsAdd:
    """Buildings.Controls.OBC.CDL.Reals.Add."""

    k1: float = 1.0
    k2: float = 1.0

    def step(self, dt: float, inputs: dict[str, Any]) -> dict[str, Any]:
        del dt
        u1 = float(inputs.get("u1", 0.0))
        u2 = float(inputs.get("u2", 0.0))
        return {"y": self.k1 * u1 + self.k2 * u2}


@dataclass
class RealsHysteresis:
    """Buildings.Controls.OBC.CDL.Reals.Hysteresis with explicit model-time state."""

    uLow: float
    uHigh: float
    pre_y_start: bool = False
    _pre_y: bool | None = None

    def __post_init__(self) -> None:
        if self.uHigh <= self.uLow:
            raise ValueError("uHigh must be larger than uLow")
        self._pre_y = bool(self.pre_y_start)

    def step(self, dt: float, inputs: dict[str, Any]) -> dict[str, Any]:
        del dt
        u = float(inputs.get("u", 0.0))
        pre = bool(self._pre_y)
        y = (not pre and u > self.uHigh) or (pre and u >= self.uLow)
        self._pre_y = y
        return {"y": y, "pre_y": pre}


_BLOCK_TYPES: dict[str, type] = {
    "Buildings.Controls.OBC.CDL.Reals.Add": RealsAdd,
    "Buildings.Controls.OBC.CDL.Reals.Hysteresis": RealsHysteresis,
}


def make_block(cdl_class: str, parameters: dict[str, Any] | None = None) -> Any:
    """Instantiate a supported elementary block; refuse anything else by name."""
    cls = _BLOCK_TYPES.get(cdl_class)
    if cls is None:
        raise UnmappedCdlBlockError(f"no Python emitter block for {cdl_class}")
    return cls(**(parameters or {}))
