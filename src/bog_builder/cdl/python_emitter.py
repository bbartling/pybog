"""Emit a CDL sequence as plain Python (issue #80 PoC).

Supports Reals.Add and Reals.Hysteresis only. Unmapped classes raise
:class:`UnmappedCdlBlockError` naming the CDL class.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .python_blocks import UnmappedCdlBlockError, make_block


@dataclass
class PythonSequence:
    """Runnable sequence: typed instances, wiring, explicit model time."""

    name: str
    blocks: dict[str, Any]
    connections: list[tuple[str, str]]
    time: float = 0.0
    _outputs: dict[str, Any] = field(default_factory=dict)

    def reset(self, t0: float = 0.0) -> None:
        self.time = t0
        self._outputs.clear()
        for block in self.blocks.values():
            if hasattr(block, "__post_init__") and hasattr(block, "pre_y_start"):
                block._pre_y = bool(block.pre_y_start)

    def step(self, dt: float, inputs: dict[str, Any]) -> dict[str, Any]:
        """Advance model time by ``dt`` and evaluate blocks in declaration order."""
        ports: dict[str, Any] = dict(inputs)
        for block_id, block in self.blocks.items():
            block_inputs: dict[str, Any] = {}
            for src, dst in self.connections:
                if not dst.startswith(f"{block_id}."):
                    continue
                port = dst.split(".", 1)[1]
                if "." in src:
                    block_inputs[port] = ports[src]
                else:
                    block_inputs[port] = ports[src]
            out = block.step(dt, block_inputs)
            for key, value in out.items():
                ports[f"{block_id}.{key}"] = value
        self.time += dt
        self._outputs = ports
        return ports


def sequence_from_document(document: dict[str, Any]) -> PythonSequence:
    """Build a :class:`PythonSequence` from a CDL-JSON document."""
    blocks: dict[str, Any] = {}
    for block in document.get("blocks") or []:
        blocks[block["id"]] = make_block(block["class"], block.get("parameters") or {})
    connections = [
        (c["from"], c["to"]) for c in (document.get("connections") or []) if c.get("from") and c.get("to")
    ]
    return PythonSequence(name=str(document.get("name") or "Sequence"), blocks=blocks, connections=connections)


def emit_sequence_source(document: dict[str, Any]) -> str:
    """Return readable Python source for the sequence (stdlib only)."""
    name = str(document.get("name") or "Sequence")
    class_name = "".join(part.capitalize() for part in name.replace("-", "_").split("_")) or "Sequence"
    lines = [
        '"""Generated CDL sequence — do not treat this file as its own oracle."""',
        "from bog_builder.cdl.python_blocks import RealsAdd, RealsHysteresis",
        "from bog_builder.cdl.python_emitter import PythonSequence",
        "",
        f"def build_{class_name.lower()}() -> PythonSequence:",
        f'    """Instantiate {name} with typed ports and per-instance state."""',
        "    blocks = {",
    ]
    for block in document.get("blocks") or []:
        cdl = block["class"]
        params = block.get("parameters") or {}
        if cdl.endswith(".Add"):
            ctor = f"RealsAdd(k1={params.get('k1', 1.0)!r}, k2={params.get('k2', 1.0)!r})"
        elif cdl.endswith(".Hysteresis"):
            ctor = (
                f"RealsHysteresis(uLow={params.get('uLow')!r}, uHigh={params.get('uHigh')!r}, "
                f"pre_y_start={bool(params.get('pre_y_start', False))!r})"
            )
        else:
            raise UnmappedCdlBlockError(f"no Python emitter block for {cdl}")
        lines.append(f"        {block['id']!r}: {ctor},")
    lines.append("    }")
    lines.append("    connections = [")
    for c in document.get("connections") or []:
        lines.append(f"        ({c['from']!r}, {c['to']!r}),")
    lines.append("    ]")
    lines.append(f"    return PythonSequence(name={name!r}, blocks=blocks, connections=connections)")
    lines.append("")
    return "\n".join(lines)
