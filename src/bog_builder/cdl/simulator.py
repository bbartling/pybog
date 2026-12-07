"""Pure-Python step simulator for kitControl blocks emitted by PyBog.

It models the combinational blocks in ``SIMULATABLE_TYPES`` and nothing else.
:meth:`SimulationGraph.step` raises ``NotImplementedError`` for any other block
type and for a link into a slot a model does not read, so a graph it cannot
evaluate is not reported with stale outputs.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

SlotKey = tuple[str, str]
BlockFn = Callable[[dict[SlotKey, float | bool], str], float | bool]


def _slot(component: str, slot: str) -> SlotKey:
    return component, slot


_BLOCK_IMPLEMENTATIONS: dict[str, BlockFn] = {}

_AB = frozenset(("inA", "inB"))
_ABCD = frozenset(("inA", "inB", "inC", "inD"))

# Writable I/O points are driven by external inputs or in1..in16 links, not stepped here.
SIMULATABLE_TYPES = {
    "kitControl:NumericConst",
    "kitControl:BooleanConst",
    "kitControl:Add",
    "kitControl:Subtract",
    "kitControl:Multiply",
    "kitControl:Divide",
    "kitControl:GreaterThan",
    "kitControl:LessThan",
    "kitControl:Equal",
    "kitControl:NotEqual",
    "kitControl:And",
    "kitControl:Or",
    "kitControl:Not",
}


def _register(kit_type: str):
    def decorator(fn: BlockFn) -> BlockFn:
        _BLOCK_IMPLEMENTATIONS[kit_type] = fn
        return fn

    return decorator


@_register("kitControl:NumericConst")
def _const_numeric(values: dict[SlotKey, float | bool], name: str) -> float:
    return float(values.get(_slot(name, "out"), 0.0))


@_register("kitControl:BooleanConst")
def _const_bool(values: dict[SlotKey, float | bool], name: str) -> bool:
    return bool(values.get(_slot(name, "out"), False))


def _extra(values: dict[SlotKey, float | bool], name: str) -> list[float | bool]:
    """Values on ``inC`` and ``inD``. Only a link puts a value on an input slot,
    so an unlinked third or fourth input is left out, as on a station."""
    return [values[key] for key in (_slot(name, "inC"), _slot(name, "inD")) if key in values]


@_register("kitControl:Add")
def _add(values: dict[SlotKey, float | bool], name: str) -> float:
    total = float(values.get(_slot(name, "inA"), 0.0)) + float(values.get(_slot(name, "inB"), 0.0))
    return total + sum(float(v) for v in _extra(values, name))


@_register("kitControl:Subtract")
def _sub(values: dict[SlotKey, float | bool], name: str) -> float:
    return float(values.get(_slot(name, "inA"), 0.0)) - float(values.get(_slot(name, "inB"), 0.0))


@_register("kitControl:Multiply")
def _mul(values: dict[SlotKey, float | bool], name: str) -> float:
    product = float(values.get(_slot(name, "inA"), 1.0)) * float(values.get(_slot(name, "inB"), 1.0))
    for v in _extra(values, name):
        product *= float(v)
    return product


@_register("kitControl:Divide")
def _div(values: dict[SlotKey, float | bool], name: str) -> float:
    denom = float(values.get(_slot(name, "inB"), 1.0))
    if denom == 0.0:
        return 0.0
    return float(values.get(_slot(name, "inA"), 0.0)) / denom


@_register("kitControl:GreaterThan")
def _gt(values: dict[SlotKey, float | bool], name: str) -> bool:
    return float(values.get(_slot(name, "inA"), 0.0)) > float(values.get(_slot(name, "inB"), 0.0))


@_register("kitControl:LessThan")
def _lt(values: dict[SlotKey, float | bool], name: str) -> bool:
    return float(values.get(_slot(name, "inA"), 0.0)) < float(values.get(_slot(name, "inB"), 0.0))


@_register("kitControl:Equal")
def _eq(values: dict[SlotKey, float | bool], name: str) -> bool:
    return float(values.get(_slot(name, "inA"), 0.0)) == float(values.get(_slot(name, "inB"), 0.0))


@_register("kitControl:NotEqual")
def _neq(values: dict[SlotKey, float | bool], name: str) -> bool:
    return float(values.get(_slot(name, "inA"), 0.0)) != float(values.get(_slot(name, "inB"), 0.0))


@_register("kitControl:And")
def _and(values: dict[SlotKey, float | bool], name: str) -> bool:
    return (
        bool(values.get(_slot(name, "inA"), False))
        and bool(values.get(_slot(name, "inB"), False))
        and all(bool(v) for v in _extra(values, name))
    )


@_register("kitControl:Or")
def _or(values: dict[SlotKey, float | bool], name: str) -> bool:
    return (
        bool(values.get(_slot(name, "inA"), False))
        or bool(values.get(_slot(name, "inB"), False))
        or any(bool(v) for v in _extra(values, name))
    )


@_register("kitControl:Not")
def _not(values: dict[SlotKey, float | bool], name: str) -> bool:
    return not bool(values.get(_slot(name, "in"), False))


_PRIORITY_INDEX = {f"in{i}": i for i in range(1, 17)}

#: Input slots each block model reads.
MODELED_INPUTS: dict[str, frozenset[str]] = {
    # A link into a constant's out replaces its value.
    "kitControl:NumericConst": frozenset(("out",)),
    "kitControl:BooleanConst": frozenset(("out",)),
    "kitControl:Add": _ABCD,
    "kitControl:Subtract": _AB,
    "kitControl:Multiply": _ABCD,
    "kitControl:Divide": _AB,
    "kitControl:GreaterThan": _AB,
    "kitControl:LessThan": _AB,
    "kitControl:Equal": _AB,
    "kitControl:NotEqual": _AB,
    "kitControl:And": _ABCD,
    "kitControl:Or": _ABCD,
    "kitControl:Not": frozenset(("in",)),
}


def apply_writable_priorities(
    values: dict,
    links: list[tuple[str, str, str, str]],
    block_types: dict[str, str],
) -> None:
    """Drive each linked ``control:*Writable`` ``out`` from its highest linked priority.

    Niagara writables take the lowest-numbered non-null ``in1``..``in16``; links
    into any of those slots count, not just ``in16``.
    """
    best: dict[str, tuple[int, object]] = {}
    for src, src_slot, tgt, tgt_slot in links:
        idx = _PRIORITY_INDEX.get(tgt_slot)
        if idx is None or not str(block_types.get(tgt, "")).startswith("control:"):
            continue
        key = (src, src_slot)
        if key not in values:
            continue
        if tgt not in best or idx < best[tgt][0]:
            best[tgt] = (idx, values[key])
    for tgt, (_, val) in best.items():
        values[(tgt, "out")] = val


@dataclass
class SimulationGraph:
    """Directed wiring of named kitControl instances."""

    block_types: dict[str, str]
    links: list[tuple[str, str, str, str]]
    constants: dict[SlotKey, float | bool] = field(default_factory=dict)

    def check_modeled(self) -> None:
        """Raise ``NotImplementedError`` for a block or a link this simulator ignores.

        A block type outside ``SIMULATABLE_TYPES`` (other than a ``control:``
        writable point) would keep its initial output, and a link into a slot
        the model does not read would have no effect.
        """
        for comp, kit_type in self.block_types.items():
            if kit_type not in SIMULATABLE_TYPES and not str(kit_type).startswith("control:"):
                raise NotImplementedError(
                    f"Step simulation does not implement {kit_type!r} ({comp}); "
                    "use bog_builder.cdl.timed_simulator"
                )
        for _src, _src_slot, tgt, tgt_slot in self.links:
            kit_type = self.block_types.get(tgt)
            if kit_type is None:
                continue
            modeled = MODELED_INPUTS.get(kit_type, frozenset(_PRIORITY_INDEX))
            if tgt_slot not in modeled:
                raise NotImplementedError(
                    f"Step simulation of {kit_type!r} ({tgt}) does not model a link "
                    f"into {tgt_slot}"
                )

    def step(self, inputs: dict[str, float | bool]) -> dict[str, float | bool]:
        self.check_modeled()
        values: dict[SlotKey, float | bool] = dict(self.constants)
        for name, value in inputs.items():
            values[_slot(name, "out")] = value

        kit_blocks = {
            comp: kit_type
            for comp, kit_type in self.block_types.items()
            if kit_type in SIMULATABLE_TYPES
        }

        for _ in range(max(1, len(kit_blocks) * 3)):
            for comp, kit_type in kit_blocks.items():
                values[_slot(comp, "out")] = _BLOCK_IMPLEMENTATIONS[kit_type](values, comp)
            for src, src_slot, tgt, tgt_slot in self.links:
                src_key = _slot(src, src_slot)
                if src_key not in values:
                    continue
                values[_slot(tgt, tgt_slot)] = values[src_key]
            apply_writable_priorities(values, self.links, self.block_types)

        return {
            comp: values[_slot(comp, "out")]
            for comp in self.block_types
            if _slot(comp, "out") in values
        }


def graph_from_builder(builder) -> SimulationGraph:
    """Extract a simulation graph from a built :class:`BogFolderBuilder`."""
    block_types = {name: data["type"] for name, data in builder._components.items()}
    constants: dict[SlotKey, float | bool] = {}
    for name, data in builder._components.items():
        if data["type"] == "kitControl:NumericConst":
            props = data.get("properties", {})
            val = props.get("value", props.get("out", 0.0))
            constants[_slot(name, "out")] = float(val)
        if data["type"] == "kitControl:BooleanConst":
            props = data.get("properties", {})
            constants[_slot(name, "out")] = bool(props.get("value", False))
    links = [
        (link["source_name"], link["source_slot"], link["target_name"], link["target_slot"])
        for link in builder._links
    ]
    return SimulationGraph(block_types=block_types, links=links, constants=constants)