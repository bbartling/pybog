"""Main builder class for constructing Niagara .bog files.

This module exposes the :class:`BogFolderBuilder` which provides a high‑level API
for creating components, linking them together, organising them into sub‑folders
and saving the resulting graph as a `.bog` archive.  The builder delegates
validation of component definitions, link definitions and reduction blocks to
Pydantic models defined in :mod:`bog_builder.models`.
"""

from __future__ import annotations

import logging
import os
import re
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict, deque
from typing import Any, Literal
from xml.dom import minidom

from pydantic import ValidationError

from .models import (
    COMPONENT_SLOT_MAP,
    ComponentDefinition,
    LinkDefinition,
    ReductionBlockDefinition,
    _parse_time_to_ms,
    expected_slot_type,
    link_source_data_type,
    resolve_link_conversion,
    validate_link_slot,
)
from .notes import (
    encode_note_text,
    note_box_size,
    note_position,
    unused_private_use_char,
    wrap_note_text,
)
from .type_maps import IMPLICIT_CONVERSION_FORBIDDEN

#: The builder never writes to stdout. Warnings go to this logger at WARNING;
#: the layout trace of a ``debug=True`` builder goes to it at DEBUG.
logger = logging.getLogger(__name__)

#: The property names each fixed-format branch of the XML writer emits. A key
#: outside the set never reaches the archive, so it is refused or reported when
#: the component is added. Types that are not listed write every property.
_WRITTEN_PROPERTIES: dict[str, frozenset[str]] = {
    "control:NumericWritable": frozenset({"defaultValue", "facets"}),
    "control:BooleanWritable": frozenset({"fallback"}),
    "control:StringWritable": frozenset({"defaultValue"}),
    "control:EnumWritable": frozenset({"facets", "fallback"}),
    "kitControl:NumericConst": frozenset({"value", "out"}),
    "kitControl:BooleanConst": frozenset({"value", "out"}),
    "kitControl:EnumConst": frozenset({"facets", "index", "value"}),
    "kitControl:BooleanSwitch": frozenset(),
    "kitControl:BooleanDelay": frozenset({"onDelay", "offDelay"}),
    "kitControl:MultiVibrator": frozenset({"period"}),
    "kitControl:NumericDelay": frozenset({"maxStepSize", "updateTime"}),
    "kitControl:OneShot": frozenset({"time"}),
    "kitControl:Counter": frozenset({"outValue", "countIncrement", "initialValue"}),
    "kitControl:BooleanLatch": frozenset(),
    "kitControl:Reset": frozenset(
        {"inA", "inputLowLimit", "inputHighLimit", "outputLowLimit", "outputHighLimit"}
    ),
    # loopAction, minimumOutput and maximumOutput follow the kitControl guide's
    # property names (Loop Action, Minimum Output, Maximum Output); see
    # examples/station_checks/README.md for what has been run on a station.
    "kitControl:LoopPoint": frozenset(
        {
            "loopEnable",
            "controlledVariable",
            "setpoint",
            "loopAction",
            "proportionalConstant",
            "integralConstant",
            "derivativeConstant",
            "minimumOutput",
            "maximumOutput",
        }
    ),
    "kitControl:Psychrometric": frozenset(),
    "sch:BooleanSchedule": frozenset({"defaultOutput", "effective", "schedule", "out"}),
    "sch:NumericSchedule": frozenset({"defaultOutput", "effective", "schedule", "out"}),
    "sch:EnumSchedule": frozenset({"defaultOutput", "effective", "schedule", "out", "facets"}),
}

#: Types for which a property the writer does not emit is an error. For the
#: other types in :data:`_WRITTEN_PROPERTIES` it is logged as a warning.
_REFUSE_UNWRITTEN_PROPERTIES = frozenset({"kitControl:LoopPoint"})


def _unwritten_properties(comp_type: str, properties: dict) -> list[str]:
    """Keys of ``properties`` that the writer would not put in the archive."""
    written = _WRITTEN_PROPERTIES.get(comp_type)
    if written is None:
        return []
    return sorted(str(key) for key in properties if key not in written)


def _unwritten_properties_message(comp_type: str, name: str, unknown: list[str]) -> str:
    written = _WRITTEN_PROPERTIES[comp_type]
    by_lower = {w.lower(): w for w in written}
    hints = [f"{by_lower[u.lower()]!r} for {u!r}" for u in unknown if u.lower() in by_lower]
    known = f"pybog writes: {', '.join(sorted(written))}" if written else "pybog writes none"
    return (
        f"{comp_type} {name!r} has {'properties' if len(unknown) > 1 else 'a property'} "
        f"that would not be written to the .bog file: {', '.join(repr(u) for u in unknown)}. "
        f"For this type {known}."
        + (f" Did you mean {', '.join(hints)}?" if hints else "")
    )


def _loop_action(raw: Any) -> str | None:
    """``"direct"`` or ``"reverse"`` for a LoopPoint ``loopAction`` value, else ``None``."""
    if isinstance(raw, dict):
        raw = raw.get("value")
    text = str(raw).strip().lower()
    return text if text in ("direct", "reverse") else None


class BogFolderBuilder:
    """
    Builds a Niagara `.bog` file with an intelligent layout engine.  The builder
    supports automatic sub‑folder creation to manage complexity, rigorous input
    validation via Pydantic models, and a variety of helper methods for common
    component types.

    Parameters
    ----------
    folder_name : str
        The name of the root folder for the graph.  This becomes the top‑level
        folder name in the resulting `.bog` file.
    debug : bool, optional
        If ``True``, the builder logs its layout decisions and the converters
        it applies to links, at ``DEBUG`` level on the ``bog_builder.builder``
        logger. Nothing is printed: configure :mod:`logging` to see the
        messages, for example ``logging.basicConfig(level=logging.DEBUG)``.
        Defaults to ``False``. Warnings are logged whatever this flag is.
    """

    def __init__(
        self,
        folder_name: str,
        debug: bool = False,
        *,
        handle_base: int = 0,
        strict_link_validation: bool = False,
    ):
        self.debug = debug
        self.strict_link_validation = strict_link_validation
        self.folder_name = folder_name
        self._components: dict[str, dict] = {}
        self._links: list[dict] = []
        self._handle_base = max(0, int(handle_base))
        self._next_handle = 1
        self._handle_map: dict[str, str] = {}
        self._enum_ranges: dict[str, dict[str, int]] = {}
        self._sub_folders: dict[tuple[str, ...], list[str]] = defaultdict(list)
        self._component_to_folder: dict[str, tuple[str, ...]] = {}
        self._current_folder_path: tuple[str, ...] = (folder_name,)
        self._folder_handles: dict[tuple[str, ...], str] = {}
        # Offline sim-only type/property overrides (never written to .bog files).
        self._sim_types: dict[str, str] = {}
        self._sim_properties: dict[str, dict] = {}
        # Wire-sheet text notes (b:WsTextBlock), one per folder.
        self._text_notes: dict[tuple[str, ...], dict] = {}
        self.START_X = 10
        self.START_Y = 10
        self.X_COLUMN_WIDTH = 20  # DONT MODIFY HUMAN VERIFY VISUALLY GOOD
        self.Y_INCREMENT = 10  # DONT MODIFY HUMAN VERIFY VISUALLY GOOD

    # ------------------------------------------------------------------
    # Logging
    # ------------------------------------------------------------------
    def log(self, message: str, is_layout_log: bool = False) -> None:
        """Log a layout message at ``DEBUG`` level if ``debug`` is enabled."""
        if self.debug and is_layout_log:
            logger.debug("%s", message)

    def _get_next_handle(self) -> str:
        handle_id = self._handle_base + self._next_handle
        if handle_id <= 0:
            raise ValueError(
                f"Invalid Niagara handle id {handle_id} (handle_base={self._handle_base}). "
                "Handles must be positive integers."
            )
        self._next_handle += 1
        return hex(handle_id)[2:]

    # ------------------------------------------------------------------
    # Folder management
    # ------------------------------------------------------------------
    def start_sub_folder(self, name: str) -> None:
        """Starts a new sub‑folder context with validation.

        Sub‑folder names follow the same naming rules as component names:
        they must start with a letter or underscore and contain only
        letters, digits or underscores.  Duplicate sub‑folder names at the
        same level are not allowed.

        Raises
        ------
        ValueError
            If the folder name is invalid or already exists at the current level.
        """
        if not isinstance(name, str) or not name:
            raise ValueError("Sub‑folder name must be a non‑empty string.")
        if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", name):
            suggestion = f"Calc_{re.sub(r'[^A-Za-z0-9_]', '_', name)}"
            raise ValueError(
                f"Invalid sub‑folder name '{name}'. Folder names must start with a letter or "
                f"underscore and contain only letters, digits or underscores. Consider "
                f"renaming it to '{suggestion}'."
            )
        parent_path = self._current_folder_path
        if name in self._sub_folders.get(parent_path, []):
            raise ValueError(
                f"A sub‑folder named '{name}' already exists under '{self.get_current_path_str()}'. "
                f"Choose a unique sub‑folder name."
            )
        self._sub_folders[parent_path].append(name)
        new_path = parent_path + (name,)

        # Generate and store a unique handle for the new sub-folder path
        handle = self._get_next_handle()
        self._folder_handles[new_path] = handle

        self._current_folder_path = new_path

    def end_sub_folder(self) -> None:
        """Exits the current sub‑folder, returning to the parent.

        Raises
        ------
        ValueError
            If called when already at the root folder.
        """
        if len(self._current_folder_path) <= 1:
            raise ValueError(
                "Cannot end sub‑folder: already at the root folder. Ensure that "
                "start_sub_folder() was called before end_sub_folder()."
            )
        self._current_folder_path = self._current_folder_path[:-1]

    def get_current_path_str(self) -> str:
        """Returns the current folder path as a string separated by `/`."""
        return "/".join(self._current_folder_path)

    # ------------------------------------------------------------------
    # ENUM point handling
    # ------------------------------------------------------------------
    def define_enum_range(self, name: str, mapping: dict[str, int]) -> None:
        """
        Registers a named enum range for reuse. This avoids having to
        re-create facets strings for multiple components.

        Parameters
        ----------
        name : str
            A unique name for this enum definition (e.g., "Mode", "DamperState").
        mapping : Dict[str, int]
            A dictionary mapping enum tags to their integer ordinals.
        """
        if name in self._enum_ranges:
            raise ValueError(f"An enum range named '{name}' has already been defined.")
        if not isinstance(mapping, dict) or not all(
            isinstance(k, str) and isinstance(v, int) for k, v in mapping.items()
        ):
            raise TypeError(
                "Enum mapping must be a dictionary of string keys to integer values."
            )
        self._enum_ranges[name] = mapping

    def add_enum_writable_by_name(
        self, component_name: str, enum_name: str, default_tag: str
    ) -> None:
        """
        Adds an EnumWritable using a pre-defined enum range.

        Parameters
        ----------
        component_name : str
            The name for the new EnumWritable component.
        enum_name : str
            The name of the enum range registered with define_enum_range().
        default_tag : str
            The string tag for the default value (e.g., "Startup").
        """
        if enum_name not in self._enum_ranges:
            raise ValueError(
                f"Enum range '{enum_name}' is not defined. Call define_enum_range() first."
            )

        mapping = self._enum_ranges[enum_name]
        if default_tag not in mapping:
            raise ValueError(
                f"Default tag '{default_tag}' not found in enum range '{enum_name}'."
            )

        facets_str = (
            "range=E:{" + ",".join(f"{k}={v}" for k, v in mapping.items()) + "}"
        )
        default_index = str(mapping[default_tag])

        self.add_enum_writable(
            component_name, facets=facets_str, default_value=default_index
        )

    def add_enum_const_by_name(
        self, component_name: str, enum_name: str, value_tag: str
    ) -> None:
        """
        Adds an EnumConst using a pre-defined enum range.

        Parameters
        ----------
        component_name : str
            The name for the new EnumConst component.
        enum_name : str
            The name of the enum range registered with define_enum_range().
        value_tag : str
            The string tag for the constant's value (e.g., "Startup").
        """
        if enum_name not in self._enum_ranges:
            raise ValueError(
                f"Enum range '{enum_name}' is not defined. Call define_enum_range() first."
            )

        mapping = self._enum_ranges[enum_name]
        if value_tag not in mapping:
            raise ValueError(
                f"Value tag '{value_tag}' not found in enum range '{enum_name}'."
            )

        facets_str = (
            "range=E:{" + ",".join(f"{k}={v}" for k, v in mapping.items()) + "}"
        )

        ord_ = mapping[value_tag]
        range_part = "{" + ",".join(f"{k}={v}" for k, v in mapping.items()) + "}"
        value_str = f"{ord_}@{range_part}"

        self._add_component(
            "kitControl:EnumConst",
            component_name,
            properties={"facets": facets_str, "value": value_str},
        )

    # ------------------------------------------------------------------
    # Internal component creation
    # ------------------------------------------------------------------
    def _add_component(
        self,
        comp_type: str,
        name: str,
        properties: dict | None = None,
        actions: dict | None = None,
    ) -> None:
        """Internal helper to register a component with validation.

        This method should not be called directly from user code.  It performs
        validation on the component type and name, converts time‑based
        properties into millisecond strings, and stores the component in the
        builder's internal state.
        """
        properties = properties or {}
        actions = actions or {}
        try:
            comp_def = ComponentDefinition(
                comp_type=comp_type,
                name=name,
                properties=properties,
                actions=actions,
            )
        except ValidationError as ve:
            raise ValueError(str(ve)) from ve
        if comp_def.name in self._components:
            raise ValueError(
                f"Component with name '{comp_def.name}' already exists. Each component must have a unique name."
            )
        normalized_props: dict = {}
        for prop_name, prop_value in comp_def.properties.items():
            if (
                not comp_def.comp_type.startswith("cdlSim:")
                and any(keyword in prop_name.lower() for keyword in ("delay", "period"))
            ):
                normalized_props[prop_name] = _parse_time_to_ms(prop_value)
            else:
                normalized_props[prop_name] = prop_value
        unknown = _unwritten_properties(comp_def.comp_type, normalized_props)
        if unknown:
            message = _unwritten_properties_message(comp_def.comp_type, comp_def.name, unknown)
            if comp_def.comp_type in _REFUSE_UNWRITTEN_PROPERTIES:
                raise ValueError(message)
            logger.warning("%s", message)
        if comp_def.comp_type not in COMPONENT_SLOT_MAP:
            logger.warning(
                "Component type %r (component %r) is not in COMPONENT_SLOT_MAP "
                "(bog_builder.type_maps), so its slots are not known. Please report "
                "it at https://github.com/bbartling/pybog/issues so it can be added and tested.",
                comp_def.comp_type,
                comp_def.name,
            )
        handle = self._get_next_handle()
        self._handle_map[comp_def.name] = handle
        self._components[comp_def.name] = {
            "type": comp_def.comp_type,
            "properties": normalized_props,
            "actions": comp_def.actions,
            "handle": handle,
        }
        self._component_to_folder[comp_def.name] = self._current_folder_path

    def add_component(
        self,
        *args: Any,
        **kwargs: Any,
    ) -> None:
        """Public API disabled. Use the typed wrapper methods instead."""
        raise RuntimeError(
            "add_component is internal; use the typed wrapper methods on BogFolderBuilder"
        )

    def add_numeric_writable(
        self,
        name: str,
        default_value: float = 0.0,
        precision: int = 2,
    ) -> None:
        """
        Adds a NumericWritable with sensible default facets.

        Note: Programmatically setting units is disabled to ensure stability across
        different Niagara versions. Please set units manually in Workbench.

        Parameters
        ----------
        name : str
            The unique name for the component.
        default_value : float, optional
            The initial fallback value for the point.
        precision : int, optional
            The number of decimal places for display.
        """

        # Construct a stable facets string. 'u:null' requires extra semicolons.
        facets_value = f"units=u:null;;;;|precision=i:{precision}|min=d:-inf|max=d:+inf"

        self._add_component(
            "control:NumericWritable",
            name,
            properties={
                "defaultValue": default_value,
                "facets": {"type": "b:Facets", "value": facets_value},
            },
            actions={"emergencyOverride": "h", "emergencyAuto": "h"},
        )

    def add_boolean_writable(self, name: str, default_value: bool = False) -> None:
        """Add a BooleanWritable with a default value."""
        self._add_component(
            "control:BooleanWritable",
            name,
            properties={"fallback": {"value": str(default_value).lower()}},
        )

    def set_text_note(self, text: str, name: str = "DevNote") -> None:
        """Put a wire-sheet text note (``b:WsTextBlock``) in the current folder.

        The text is hard-wrapped at :data:`bog_builder.notes.NOTE_WRAP_COLUMNS`
        and the block is placed on the layout grid below every component, so it
        never overlaps one. Calling this again replaces the note.
        """
        folder = self._current_folder_path
        existing = self._text_notes.get(folder)
        handle = existing["handle"] if existing else self._get_next_handle()
        self._text_notes[folder] = {"name": name, "text": text, "handle": handle}

    def append_text_note(self, text: str, name: str = "DevNote") -> None:
        """Append a paragraph to the current folder's note (creating it if needed)."""
        existing = self._text_notes.get(self._current_folder_path)
        if existing is None:
            self.set_text_note(text, name=name)
        else:
            existing["text"] = existing["text"].rstrip("\n") + "\n\n" + text

    def get_text_note(self, folder: tuple[str, ...] | None = None) -> str | None:
        """Unwrapped text of a folder's note (root folder by default)."""
        note = self._text_notes.get(folder or (self.folder_name,))
        return note["text"] if note else None

    def add_string_writable(self, name: str, default_value: str = "") -> None:
        """Add a StringWritable (stock control point) with a default fallback value."""
        self._add_component(
            "control:StringWritable",
            name,
            properties={"defaultValue": default_value},
        )

    def add_enum_writable(
        self, name: str, facets: str, default_value: str = "0"
    ) -> None:
        """
        Add an EnumWritable with a facets mapping and an initial fallback value.

        Parameters
        ----------
        name : str
            The component name.
        facets : str
            The enumeration mapping string (e.g. ``"range=E:{duty1=1,duty2=2}"``) to
            define the set of allowed enum values.
        default_value : str, optional
            The initial fallback value as an ``"x@{...}"`` string or
            plain integer.  Defaults to ``"0"``.
        """
        dv = default_value if isinstance(default_value, str) else str(default_value)
        self._add_component(
            "control:EnumWritable",
            name,
            properties={
                "facets": facets,
                "fallback": {"value": dv},
            },
        )

    def add_numeric_switch(self, name: str) -> None:
        """Add a kitControl NumericSwitch component."""
        self._add_component("kitControl:NumericSwitch", name)

    def add_boolean_switch(self, name: str) -> None:
        """Add a kitControl BooleanSwitch component."""
        self._add_component("kitControl:BooleanSwitch", name)

    def add_numeric_select(self, name: str) -> None:
        """Adds a NumericSelect component with default 10 inputs (A‑J)."""
        self._add_component(
            "kitControl:NumericSelect", name, properties={"numberValues": "10"}
        )

    def add_boolean_select(self, name: str, *, number_values: int = 10) -> None:
        """Adds a BooleanSelect component (kitControl); input slot naming is UNVERIFIED on station."""
        self._add_component(
            "kitControl:BooleanSelect",
            name,
            properties={"numberValues": str(number_values)},
        )

    def add_multi_vibrator(self, name: str, period_ms: str | int = "10000") -> None:
        """Add a MultiVibrator component.

        Parameters
        ----------
        name : str
            The component name.
        period_ms : str or int, optional
            The period in milliseconds.  Accepts either an integer or a string; the
            value is converted to a string and emitted as a ``b:RelTime`` in the
            XML output.
        """
        self._add_component(
            "kitControl:MultiVibrator", name, properties={"period": str(period_ms)}
        )

    def add_counter(
        self,
        name: str,
        count_increment: float = 1.0,
        precision: int | None = None,
        properties: dict | None = None,
    ) -> None:
        """Add a Counter component.

        Parameters
        ----------
        name : str
            The component name.
        count_increment : float, optional
            The amount by which the counter increments on each tick.
        precision : int or None, optional
            Optional precision for display; if provided, it is rounded to an
            integer.
        properties : dict or None, optional
            Additional properties to set on the counter; keys in this dict will
            override default values for ``countIncrement`` and ``initialValue``.
        """
        props = dict(properties or {})
        props.setdefault("countIncrement", count_increment)
        if precision is not None:
            props["precision"] = int(precision)
        self._add_component("kitControl:Counter", name, properties=props)

    # ------------------------------------------------------------------
    # New typed wrapper methods
    # ------------------------------------------------------------------
    def add_add(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:Add", name, properties=properties, actions=actions
        )

    def add_subtract(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:Subtract", name, properties=properties, actions=actions
        )

    def add_multiply(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:Multiply", name, properties=properties, actions=actions
        )

    def add_divide(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:Divide", name, properties=properties, actions=actions
        )

    def add_average(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:Average", name, properties=properties, actions=actions
        )

    def add_minimum(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:Minimum", name, properties=properties, actions=actions
        )

    def add_maximum(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:Maximum", name, properties=properties, actions=actions
        )

    def add_abs_value(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:AbsValue", name, properties=properties, actions=actions
        )

    def add_sine(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:Sine", name, properties=properties, actions=actions
        )

    def add_cosine(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:Cosine", name, properties=properties, actions=actions
        )

    def add_tangent(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:Tangent", name, properties=properties, actions=actions
        )

    def add_arc_sine(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:ArcSine", name, properties=properties, actions=actions
        )

    def add_arc_cosine(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:ArcCosine", name, properties=properties, actions=actions
        )

    def add_arc_tangent(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:ArcTangent", name, properties=properties, actions=actions
        )

    def add_arc_tangent2(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:ArcTangent2", name, properties=properties, actions=actions
        )

    def add_exponential(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:Exponential", name, properties=properties, actions=actions
        )

    def add_log_natural(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:LogNatural", name, properties=properties, actions=actions
        )

    def add_log_base10(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:LogBase10", name, properties=properties, actions=actions
        )

    def add_square_root(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:SquareRoot", name, properties=properties, actions=actions
        )

    def add_derivative(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:Derivative", name, properties=properties, actions=actions
        )

    def add_modulus(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:Modulus", name, properties=properties, actions=actions
        )

    def add_power(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:Power", name, properties=properties, actions=actions
        )

    def add_sine_wave(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:SineWave", name, properties=properties, actions=actions
        )

    def add_numeric_latch(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:NumericLatch", name, properties=properties, actions=actions
        )

    def add_boolean_latch(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:BooleanLatch", name, properties=properties, actions=actions
        )

    def add_numeric_delay(
        self,
        name: str,
        update_time: str | int | None = None,
        max_step_size: float | None = None,
        properties: dict | None = None,
    ) -> None:
        props = dict(properties or {})
        if update_time is not None:
            props["updateTime"] = update_time
        if max_step_size is not None:
            props["maxStepSize"] = max_step_size
        self._add_component("kitControl:NumericDelay", name, properties=props)

    def add_boolean_delay(
        self,
        name: str,
        on_delay: str | int | None = None,
        off_delay: str | int | None = None,
        properties: dict | None = None,
    ) -> None:
        props = dict(properties or {})
        if on_delay is not None:
            props["onDelay"] = on_delay
        if off_delay is not None:
            props["offDelay"] = off_delay
        self._add_component("kitControl:BooleanDelay", name, properties=props)

    def add_numeric_const(
        self, name: str, value: float | None = None, properties: dict | None = None
    ) -> None:
        props = dict(properties or {})
        if value is not None:
            props.setdefault("value", value)
        self._add_component("kitControl:NumericConst", name, properties=props)

    def add_boolean_const(
        self, name: str, value: bool | None = None, properties: dict | None = None
    ) -> None:
        props = dict(properties or {})
        if value is not None:
            props.setdefault("value", value)
        self._add_component("kitControl:BooleanConst", name, properties=props)

    def add_enum_const(
        self,
        name: str,
        facets: str | None = None,
        value: str | None = None,
        properties: dict | None = None,
    ) -> None:
        props = dict(properties or {})
        if facets is not None:
            props.setdefault("facets", facets)
        if value is not None:
            props.setdefault("value", value)
        self._add_component("kitControl:EnumConst", name, properties=props)

    def add_tstat(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:Tstat", name, properties=properties, actions=actions
        )

    def add_psychrometric(self, name: str) -> None:
        self._add_component("kitControl:Psychrometric", name)

    def add_cdl_psychrometric(
        self,
        name: str,
        *,
        sim_type: str,
        uni_con: float = 1.0,
    ) -> None:
        """Emit stock kitControl:Psychrometric; keep official CDL psychrometrics offline.

        Niagara 4.15 has no ``cdlSim`` module. The wire-sheet stand-in uses
        ``inTemp`` / ``inHumidity`` and the usual psychrometric outputs. The
        timed simulator still uses the CDL Kelvin / fraction-RH formulae via
        ``_sim_types`` / ``_sim_properties``, which are never written to the
        ``.bog`` file.
        """
        self.add_psychrometric(name)
        self._sim_types[name] = sim_type
        self._sim_properties[name] = {"uniCon": float(uni_con)}

    def add_reset(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:Reset", name, properties=properties, actions=actions
        )

    def add_one_shot(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:OneShot", name, properties=properties, actions=actions
        )

    def add_lead_lag_cycles(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:LeadLagCycles", name, properties=properties, actions=actions
        )

    def add_lead_lag_runtime(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:LeadLagRuntime", name, properties=properties, actions=actions
        )

    def add_loop_point(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        """Add a ``kitControl:LoopPoint``.

        ``properties`` may hold ``loopEnable``, ``controlledVariable``,
        ``setpoint``, ``proportionalConstant``, ``integralConstant`` (repeats
        per minute), ``derivativeConstant``, ``loopAction`` (``"direct"`` or
        ``"reverse"``), ``minimumOutput`` and ``maximumOutput``. A loop with no
        ``loopAction`` runs direct acting, and one with no limits runs 0 to 100.

        Any other key raises ``ValueError``: these are the only LoopPoint
        properties the writer emits, and a key it does not know would otherwise
        be left out of the archive without a message.
        """
        action = (properties or {}).get("loopAction")
        if action is not None and _loop_action(action) is None:
            raise ValueError(
                f"LoopPoint {name!r}: loopAction must be 'direct' or 'reverse', got {action!r}"
            )
        self._add_component(
            "kitControl:LoopPoint", name, properties=properties, actions=actions
        )

    def add_equal(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:Equal", name, properties=properties, actions=actions
        )

    def add_not_equal(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:NotEqual", name, properties=properties, actions=actions
        )

    def add_greater_than(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:GreaterThan", name, properties=properties, actions=actions
        )

    def add_greater_than_equal(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:GreaterThanEqual", name, properties=properties, actions=actions
        )

    def add_less_than(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:LessThan", name, properties=properties, actions=actions
        )

    def add_less_than_equal(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:LessThanEqual", name, properties=properties, actions=actions
        )

    def add_and(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:And", name, properties=properties, actions=actions
        )

    def add_or(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:Or", name, properties=properties, actions=actions
        )

    def add_xor(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:Xor", name, properties=properties, actions=actions
        )

    def add_cdl_ramp_source(
        self,
        name: str,
        *,
        height: float = 1.0,
        duration: float = 1.0,
        offset: float = 0.0,
        start_time: float = 0.0,
    ) -> None:
        """Simulation-only CDL Ramp source (validation / offline replay)."""
        self._add_component(
            "cdlSim:RampSource",
            name,
            properties={
                "height": height,
                "duration": duration,
                "offset": offset,
                "startTime": start_time,
            },
        )

    def add_cdl_sin_source(
        self,
        name: str,
        *,
        amplitude: float = 1.0,
        freq_hz: float = 1.0,
        phase: float = 0.0,
        offset: float = 0.0,
        start_time: float = 0.0,
    ) -> None:
        self._add_component(
            "cdlSim:SinSource",
            name,
            properties={
                "amplitude": amplitude,
                "freqHz": freq_hz,
                "phase": phase,
                "offset": offset,
                "startTime": start_time,
            },
        )

    def add_cdl_pulse_source(
        self,
        name: str,
        *,
        width: float = 0.5,
        period: float = 1.0,
        shift: float = 0.0,
    ) -> None:
        self._add_component(
            "cdlSim:PulseSource",
            name,
            properties={"width": width, "period": period, "shift": shift},
        )

    def add_cdl_numeric_pulse_source(
        self,
        name: str,
        *,
        amplitude: float = 1.0,
        width: float = 0.5,
        period: float = 1.0,
        shift: float = 0.0,
        offset: float = 0.0,
    ) -> None:
        """CDL ``Reals/Integers.Sources.Pulse`` for offline replay. Not stock-saveable."""
        self._add_component(
            "cdlSim:NumericPulseSource",
            name,
            properties={
                "amplitude": float(amplitude),
                "width": float(width),
                "period": float(period),
                "shift": float(shift),
                "offset": float(offset),
            },
        )

    def add_cdl_integer_change(self, name: str, *, pre_u_start: int = 0) -> None:
        """CDL ``Integers.Change`` for offline replay. Not stock-saveable.

        Outputs ``y`` / ``up`` / ``down`` compare ``u`` to the previous sample
        (seeded by ``pre_u_start``), matching Buildings OBC ``Change.js``.
        """
        self._add_component(
            "cdlSim:IntegerChange",
            name,
            properties={"pre_u_start": int(pre_u_start)},
        )

    def add_cdl_moving_average(self, name: str, *, delta: float = 0.0) -> None:
        """CDL ``Reals.MovingAverage`` for offline replay. Not stock-saveable.

        Windowed mean of ``u`` over ``delta`` seconds via the integral form used
        by Buildings OBC ``MovingAverage.js``.
        """
        self._add_component(
            "cdlSim:MovingAverage",
            name,
            properties={"delta": float(delta)},
        )

    def add_cdl_timer_accumulating(self, name: str, *, t: float = 0.0) -> None:
        """CDL ``Logical.TimerAccumulating`` for offline replay. Not stock-saveable.

        Accumulated on-time ``y`` and threshold ``passed`` (parameter ``t``),
        matching Buildings OBC ``TimerAccumulating.js``.
        """
        self._add_component(
            "cdlSim:TimerAccumulating",
            name,
            properties={"t": float(t)},
        )

    def add_cdl_on_counter(self, name: str, *, y_start: int = 0) -> None:
        """CDL ``Integers.OnCounter`` for offline replay. Not stock-saveable.

        Rising ``trigger`` increments ``y``; rising ``reset`` reloads ``y_start``,
        matching Buildings OBC ``OnCounter.js``.
        """
        self._add_component(
            "cdlSim:OnCounter",
            name,
            properties={"y_start": int(y_start)},
        )

    def add_cdl_timer(self, name: str, *, t: float = 0.0) -> None:
        """CDL ``Logical.Timer`` for offline replay when ``y`` is needed.

        Elapsed-time ``y`` and threshold ``passed``, matching Buildings OBC
        ``Timer.js``. Not stock-saveable (``passed``-only sequences still use
        ``BooleanDelay``).
        """
        self._add_component(
            "cdlSim:Timer",
            name,
            properties={"t": float(t)},
        )

    def add_cdl_toggle(self, name: str) -> None:
        """CDL ``Logical.Toggle`` for offline replay. Not stock-saveable.

        Rising ``u`` toggles ``y``; level ``clr`` forces false, matching
        Buildings OBC ``Toggle.js``.
        """
        self._add_component("cdlSim:Toggle", name)

    def add_cdl_stage(
        self,
        name: str,
        *,
        n: int,
        hold_duration: float = 0.0,
        h: float | None = None,
        pre_y_start: int = 0,
    ) -> None:
        """CDL ``Integers.Stage`` for offline replay. Not stock-saveable."""
        stages = max(1, int(n))
        hyst = float(h) if h is not None else 0.02 / stages
        self._add_component(
            "cdlSim:Stage",
            name,
            properties={
                "n": stages,
                "holdDuration": float(hold_duration),
                "h": hyst,
                "pre_y_start": int(pre_y_start),
            },
        )

    def add_cdl_sun_rise_set(
        self,
        name: str,
        *,
        lat: float,
        lon: float,
        tim_zon: float,
    ) -> None:
        """CDL ``Utilities.SunRiseSet`` for offline replay. Not stock-saveable."""
        self._add_component(
            "cdlSim:SunRiseSet",
            name,
            properties={
                "lat": float(lat),
                "lon": float(lon),
                "timZon": float(tim_zon),
            },
        )

    def add_cdl_sort(self, name: str, *, nin: int, ascending: bool = True) -> None:
        """CDL ``Reals.Sort`` for offline replay. Not stock-saveable.

        Inputs ``in1..inN``, outputs ``y1..yN`` and ``yIdx1..yIdxN`` (1-based).
        """
        self._add_component(
            "cdlSim:Sort",
            name,
            properties={"nin": max(1, int(nin)), "ascending": bool(ascending)},
        )

    def add_cdl_variable_pulse(
        self,
        name: str,
        *,
        period: float,
        delta_u: float = 0.01,
        min_tru_fal_hol: float | None = None,
    ) -> None:
        """CDL ``Logical.VariablePulse`` for offline replay. Not stock-saveable."""
        per = float(period)
        hold = float(min_tru_fal_hol) if min_tru_fal_hol is not None else 0.01 * per
        self._add_component(
            "cdlSim:VariablePulse",
            name,
            properties={
                "period": per,
                "deltaU": float(delta_u),
                "minTruFalHol": hold,
            },
        )

    def add_cdl_proof(
        self,
        name: str,
        *,
        debounce: float = 0.0,
        feedback_delay: float = 0.0,
    ) -> None:
        """CDL ``Logical.Proof`` for offline replay. Not stock-saveable."""
        self._add_component(
            "cdlSim:Proof",
            name,
            properties={
                "debounce": float(debounce),
                "feedbackDelay": float(feedback_delay),
            },
        )

    def add_cdl_sample_trigger(
        self,
        name: str,
        *,
        period: float,
        shift: float = 0.0,
    ) -> None:
        """CDL ``SampleTrigger`` as a stock MultiVibrator clocking a OneShot.

        The archive carries ``name__clk`` (MultiVibrator, ``period``) driving
        ``name`` (OneShot): one pulse per period. The CDL sample event (one
        instant at ``shift + k*period``) is kept for offline replay only, so the
        export policy reports the pair as an offline substitute: the station
        pulse lasts the OneShot time and its phase ignores ``shift``.
        """
        clk = f"{name}__clk"
        ms = int(round(float(period) * 1000.0))
        self.add_multi_vibrator(clk, period_ms=ms)
        self.add_one_shot(name)
        self.add_link(clk, "out", name, "in")
        for comp in (clk, name):
            self._sim_types[comp] = "cdlSim:SampleTrigger"
            self._sim_properties[comp] = {"period": period, "shift": shift}

    def add_cdl_integrator_with_reset(
        self,
        name: str,
        *,
        k: float = 1.0,
        y_start: float = 0.0,
    ) -> None:
        self._add_component(
            "cdlSim:IntegratorWithReset",
            name,
            properties={"k": k, "y_start": y_start},
        )

    def add_cdl_limit_slew_rate(
        self,
        name: str,
        *,
        raising_slew_rate: float,
        falling_slew_rate: float | None = None,
        td: float | None = None,
        enable: bool = True,
    ) -> None:
        """Emit stock kitControl:NumericDelay; keep CDL LimitSlewRate semantics offline.

        Niagara 4.15 has no ``cdlSim`` module. The wire-sheet stand-in is
        ``kitControl:NumericDelay`` (``maxStepSize`` / ``updateTime``). The
        timed simulator still uses the CDL LimitSlewRate algorithm via
        ``_sim_types`` / ``_sim_properties``, which are never written to the
        ``.bog`` file.
        """
        self.add_numeric_delay(
            name,
            update_time="1000",
            max_step_size=abs(float(raising_slew_rate)),
        )
        sim_props: dict[str, float | bool] = {
            "raisingSlewRate": float(raising_slew_rate),
            "enable": bool(enable),
        }
        if falling_slew_rate is not None:
            sim_props["fallingSlewRate"] = float(falling_slew_rate)
        if td is not None:
            sim_props["Td"] = float(td)
        self._sim_types[name] = "cdlSim:LimitSlewRate"
        self._sim_properties[name] = sim_props

    def add_cdl_time_suppression(
        self,
        name: str,
        *,
        cha_rat: float = 540.0,
        dt_hys: float = 0.25,
        max_tim: float = 1800.0,
        sample_period: float = 120.0,
    ) -> None:
        """Emit stock kitControl:GreaterThan; keep official G36 TimeSuppression offline.

        The wire-sheet stand-in compares ``TSet`` (inA) to ``TZon`` (inB). The
        timed simulator still uses the official TimeSuppression algorithm via
        ``_sim_types`` / ``_sim_properties``, which are never written to the
        ``.bog`` file.
        """
        self.add_greater_than(name)
        self._sim_types[name] = "cdlSim:TimeSuppression"
        self._sim_properties[name] = {
            "chaRat": float(cha_rat),
            "dTHys": float(dt_hys),
            "maxTim": float(max_tim),
            "samplePeriod": float(sample_period),
        }

    def add_cdl_derivative(
        self,
        name: str,
        *,
        y_start: float = 0.0,
        k: float = 1.0,
    ) -> None:
        """Emit stock kitControl:Derivative; keep official CDL filtered derivative offline.

        The wire-sheet stand-in has input ``inA`` (u) and property ``k``. Inputs
        ``k`` and ``T`` used by the official algorithm are simulation-only
        (``inB`` / ``inC``) and are not written as Niagara slots. The timed
        simulator uses ``_sim_types`` / ``_sim_properties``, never written to
        the ``.bog`` file.
        """
        self.add_derivative(name, properties={"k": float(k)})
        self._sim_types[name] = "cdlSim:Derivative"
        self._sim_properties[name] = {"y_start": float(y_start)}

    def add_cdl_triggered_sampler(self, name: str, *, y_start: float = 0.0) -> None:
        """CDL Discrete.TriggeredSampler as a stock ``kitControl:NumericLatch``.

        ``y_start`` and the "no sample at initialization" rule apply to the
        offline simulator only (``_sim_properties`` is never saved).
        """
        self.add_numeric_latch(name)
        self._sim_properties[name] = {"out": float(y_start), "skip_initial_edge": True}

    def add_cdl_edge(self, name: str, *, pre_u_start: bool = False) -> None:
        """CDL rising edge as a stock ``kitControl:OneShot`` (one-step pulse offline)."""
        self.add_one_shot(name)
        self._sim_properties[name] = {"pre_in": bool(pre_u_start)}

    def add_cdl_time_table(
        self,
        name: str,
        *,
        table: str,
        smoothness: str = "LinearSegments",
        extrapolation: str = "Periodic",
        offset: float = 0.0,
        time_scale: float = 1.0,
    ) -> None:
        """Single-output CDL TimeTable source for offline replay. Not stock-saveable.

        ``table`` is a JSON list of ``[time, value]`` rows.
        """
        self._add_component(
            "cdlSim:TimeTable",
            name,
            properties={
                "table": table,
                "smoothness": smoothness,
                "extrapolation": extrapolation,
                "offset": float(offset),
                "timeScale": float(time_scale),
            },
        )

    def add_cdl_civil_time(self, name: str) -> None:
        """Civil time source for offline replay (simulation time). Not stock-saveable."""
        self._add_component("cdlSim:CivilTime", name)

    def add_cdl_calendar_time(
        self,
        name: str,
        *,
        zer_tim: str | int = "UnixTimeStamp",
        year_ref: int = 2016,
        offset: float = 0.0,
    ) -> None:
        """CDL ``Reals.Sources.CalendarTime`` for offline replay. Not stock-saveable."""
        self._add_component(
            "cdlSim:CalendarTime",
            name,
            properties={
                "zerTim": zer_tim,
                "yearRef": int(year_ref),
                "offset": float(offset),
            },
        )

    def add_cdl_triggered_max(self, name: str) -> None:
        """CDL ``Discrete.TriggeredMax`` for offline replay. Not stock-saveable."""
        self._add_component("cdlSim:TriggeredMax", name)

    def add_cdl_triggered_moving_mean(self, name: str, *, n: int = 1) -> None:
        """CDL ``Discrete.TriggeredMovingMean`` for offline replay. Not stock-saveable."""
        self._add_component(
            "cdlSim:TriggeredMovingMean",
            name,
            properties={"n": max(1, int(n))},
        )

    def add_cdl_periodic_time_table(
        self,
        name: str,
        *,
        table: str,
        period: float,
        time_scale: float = 1.0,
        as_boolean: bool = False,
        nout: int = 1,
    ) -> None:
        """CDL Integers/Logical ``Sources.TimeTable`` for offline replay.

        ``nout`` is the number of value columns (``y1..ynout``). ``out`` aliases
        ``y1`` for scalar consumers.
        """
        sim_type = (
            "cdlSim:PeriodicBooleanTimeTable"
            if as_boolean
            else "cdlSim:PeriodicTimeTable"
        )
        self._add_component(
            sim_type,
            name,
            properties={
                "table": table,
                "period": float(period),
                "timeScale": float(time_scale),
                "asBoolean": bool(as_boolean),
                "nout": max(1, int(nout)),
            },
        )

    def add_not(
        self, name: str, properties: dict | None = None, actions: dict | None = None
    ) -> None:
        self._add_component(
            "kitControl:Not", name, properties=properties, actions=actions
        )

    # Schedule wrappers
    def add_boolean_schedule(self, name: str, properties: dict) -> None:
        self._add_component("sch:BooleanSchedule", name, properties=properties)

    def add_numeric_schedule(self, name: str, properties: dict) -> None:
        self._add_component("sch:NumericSchedule", name, properties=properties)

    def add_enum_schedule(self, name: str, properties: dict) -> None:
        self._add_component("sch:EnumSchedule", name, properties=properties)

    # ------------------------------------------------------------------
    # Linking
    # ------------------------------------------------------------------
    def add_link(
        self,
        source_comp_name: str,
        source_slot: str,
        target_comp_name: str,
        target_slot: str,
        *,
        link_type: str | None = None,  # Allow None to let the method decide
        converter_type: str | None = None,
    ) -> None:
        """
        Adds a validated link between two components, automatically handling
        required type conversions.

        The four names are checked with :class:`bog_builder.models.LinkDefinition`
        (non-empty strings, surrounding whitespace removed, and a slot cannot be
        linked to itself). The components, slot names and slot types are then
        checked against :mod:`bog_builder.type_maps`.
        """
        # --- 1. Basic Validation ---
        try:
            link_def = LinkDefinition(
                source_name=source_comp_name,
                source_slot=source_slot,
                target_name=target_comp_name,
                target_slot=target_slot,
            )
        except ValidationError as ve:
            raise ValueError(str(ve)) from ve
        source_comp_name, source_slot = link_def.source_name, link_def.source_slot
        target_comp_name, target_slot = link_def.target_name, link_def.target_slot
        if source_comp_name not in self._components:
            raise ValueError(f"Source component '{source_comp_name}' not found.")
        if target_comp_name not in self._components:
            raise ValueError(f"Target component '{target_comp_name}' not found.")

        s_type = self._components[source_comp_name].get("type", "")
        t_type = self._components[target_comp_name].get("type", "")

        s_props = self._components[source_comp_name].get("properties")
        t_props = self._components[target_comp_name].get("properties")
        validate_link_slot(
            s_type,
            source_slot,
            as_source=True,
            component_name=source_comp_name,
            properties=s_props if isinstance(s_props, dict) else None,
        )
        validate_link_slot(
            t_type,
            target_slot,
            as_source=False,
            component_name=target_comp_name,
            properties=t_props if isinstance(t_props, dict) else None,
        )

        # --- 2. Determine Source and Target Data Types ---
        source_data_type = link_source_data_type(
            s_type, source_slot, s_props if isinstance(s_props, dict) else None
        )
        if source_data_type is None and s_type.split(":")[0] in (
            "kitControl",
            "control",
            "sch",
            "cdlSim",
        ):
            raise ValueError(
                f"Cannot determine data type for link source "
                f"'{source_comp_name}.{source_slot}' ({s_type}). "
                "Add the slot to bog_builder.type_maps."
            )
        target_data_type = expected_slot_type(t_type, target_slot)
        if target_data_type is None and t_type.split(":")[0] in (
            "kitControl",
            "control",
            "sch",
            "cdlSim",
        ):
            raise ValueError(
                f"Cannot determine data type for link target "
                f"'{target_comp_name}.{target_slot}' ({t_type}). "
                "Add the slot to bog_builder.type_maps."
            )
        if source_data_type is None or target_data_type is None:
            raise ValueError(
                f"Link '{source_comp_name}.{source_slot}' -> "
                f"'{target_comp_name}.{target_slot}' has unknown data types "
                f"(source={source_data_type!r}, target={target_data_type!r})."
            )

        # --- 3. Check for Mismatch and Find Converter ---
        if (
            self.strict_link_validation
            and converter_type is None
            and link_type != "b:ConversionLink"
            and (source_data_type, target_data_type) in IMPLICIT_CONVERSION_FORBIDDEN
        ):
            raise TypeError(
                f"Type mismatch: source output type '{source_data_type}' cannot connect to "
                f"slot expecting '{target_data_type}' on "
                f"'{target_comp_name}.{target_slot}' without an explicit converter_type. "
                f"Link: '{source_comp_name}.{source_slot}' -> "
                f"'{target_comp_name}.{target_slot}'."
            )
        try:
            final_link_type, final_converter_type = resolve_link_conversion(
                source_data_type,
                target_data_type,
                manual_converter=converter_type,
                manual_link_type=link_type,
            )
        except TypeError as exc:
            raise TypeError(
                f"{exc} Link: '{source_comp_name}.{source_slot}' -> "
                f"'{target_comp_name}.{target_slot}'."
            ) from exc

        if final_converter_type and self.debug:
            logger.debug(
                "Auto-applying %r for link %s.%s (%s) -> %s.%s (%s).",
                final_converter_type,
                source_comp_name,
                source_slot,
                source_data_type,
                target_comp_name,
                target_slot,
                target_data_type,
            )

        # --- 4. Store the Link ---
        self._assert_single_driver(source_comp_name, source_slot, target_comp_name, target_slot)
        link_data = {
            "source_name": source_comp_name,
            "source_slot": source_slot,
            "target_name": target_comp_name,
            "target_slot": target_slot,
            "link_type": final_link_type,
            "converter_type": final_converter_type,
        }
        self._links.append(link_data)

    def _assert_single_driver(
        self, source_name: str, source_slot: str, target_name: str, target_slot: str
    ) -> None:
        """Reject a second link into an input slot that already has a driver.

        Niagara accepts several links into one slot, but the slot then takes
        whichever source fired last, which is never what a CDL connection
        means. Fan-out (one source, many targets) and separate priority slots
        (``in1`` .. ``in16``) are unaffected.
        """
        for link in self._links:
            if link["target_name"] == target_name and link["target_slot"] == target_slot:
                raise ValueError(
                    f"Multiple drivers for {target_name}.{target_slot}: "
                    f"{link['source_name']}.{link['source_slot']} is already linked; "
                    f"refusing {source_name}.{source_slot}."
                )

    # ------------------------------------------------------------------
    # Reduction blocks
    # ------------------------------------------------------------------
    def add_reduction_block(
        self,
        block_type: str,
        final_output_name: str,
        input_names: list[str],
    ) -> None:
        """Constructs a reduction tree (Average/Minimum/Maximum) from multiple inputs.

        The reduction logic splits the inputs into manageable chunks, creates
        tiers of comparison or aggregation blocks, and finally writes the result
        to a new writable component.  Input validation ensures the block type,
        final output name and input names are well‑formed and that all
        referenced inputs exist within the builder state.

        Raises
        ------
        ValueError
            If the block type or names are invalid, if inputs are missing, or
            if the output name already exists.
        """
        try:
            red_def = ReductionBlockDefinition(
                block_type=block_type,
                final_output_name=final_output_name,
                input_names=input_names,
            )
        except ValidationError as ve:
            raise ValueError(str(ve)) from ve
        for inp in red_def.input_names:
            if inp not in self._components:
                raise ValueError(
                    f"Reduction block input '{inp}' does not exist. All inputs must refer to existing components."
                )
        if red_def.final_output_name in self._components:
            raise ValueError(
                f"A component with the name '{red_def.final_output_name}' already exists. The final output name must be unique."
            )
        MAX_INPUTS = 4
        tier = 1
        current_inputs = list(red_def.input_names)
        self.start_sub_folder(f"{red_def.block_type}Calc")
        while len(current_inputs) > MAX_INPUTS:
            tier_outputs: list[str] = []
            for i in range(0, len(current_inputs), MAX_INPUTS):
                chunk = current_inputs[i : i + MAX_INPUTS]
                node_name = f"{red_def.block_type}_T{tier}_{i // MAX_INPUTS}"
                self._add_component(f"kitControl:{red_def.block_type}", node_name)
                for j, input_name in enumerate(chunk):
                    self.add_link(input_name, "out", node_name, f"in{chr(65 + j)}")
                tier_outputs.append(node_name)
            current_inputs = tier_outputs
            tier += 1
        final_block = f"{red_def.block_type}_T{tier}_final"
        self._add_component(f"kitControl:{red_def.block_type}", final_block)
        for j, input_name in enumerate(current_inputs):
            self.add_link(input_name, "out", final_block, f"in{chr(65 + j)}")
        self.end_sub_folder()
        self.add_numeric_writable(name=red_def.final_output_name)
        self.add_link(final_block, "out", red_def.final_output_name, "in16")

    # ------------------------------------------------------------------
    # Saving
    # ------------------------------------------------------------------
    def save(self, file_path: str | os.PathLike[str]) -> None:
        """Constructs the XML and saves it to a `.bog` file.

        A valid Niagara `.bog` file is essentially a zip archive containing a
        single XML file named ``file.xml``.  This method serialises the XML
        representation of the current graph and writes it into a zip file at
        the specified path.  A ``.bog`` extension is required to ensure
        compatibility with Niagara Workbench.

        Raises
        ------
        ValueError
            If the ``file_path`` does not end with '.bog'.
        OSError
            If there is an error writing the file.
        """
        file_path = os.fspath(file_path)
        if not file_path.lower().endswith(".bog"):
            raise ValueError(
                f"Output file '{file_path}' must have a '.bog' extension to be recognised by Niagara. Try again with a .bog in the extension name."
            )
        illegal = [
            (name, data["type"])
            for name, data in self._components.items()
            if str(data.get("type", "")).startswith("cdlSim:")
        ]
        if illegal:
            detail = ", ".join(f"{n} ({t})" for n, t in illegal)
            raise ValueError(
                "Refusing to write non-stock Niagara types to a .bog file: "
                f"{detail}. Expand simulation-only types to kitControl (or another "
                "stock 4.15 module) before save()."
            )
        final_xml_root = self._build_xml_recursive()
        rough_string = ET.tostring(final_xml_root, "utf-8")
        # ElementTree writes a line break inside an attribute as "&#10;", but
        # minidom on older Pythons writes it back raw and XML parsers fold raw
        # newlines in attributes into spaces. Carry each break through minidom
        # as a private-use character that occurs nowhere else in the archive.
        token = unused_private_use_char(rough_string.decode("utf-8")).encode("utf-8")
        rough_string = rough_string.replace(b"&#10;", token)
        reparsed = minidom.parseString(rough_string)
        pretty_string = reparsed.toprettyxml(indent="  ", encoding="utf-8")
        pretty_string = pretty_string.replace(token, b"&#xa;")
        try:
            with zipfile.ZipFile(file_path, "w") as bog_zip:
                bog_zip.writestr("file.xml", pretty_string)
        except Exception as exc:
            raise OSError(f"Failed to write .bog file '{file_path}': {exc}") from exc

    # ------------------------------------------------------------------
    # XML construction helpers
    # ------------------------------------------------------------------
    def _build_xml_recursive(self) -> ET.Element:
        """Builds the entire XML structure, starting from the root."""
        root = ET.Element(
            "bajaObjectGraph",
            {
                "version": "4.0",
                "reversibleEncodingKeySource": "none",
                "FIPSEnabled": "false",
                "reversibleEncodingValidator": "[null.1]",
            },
        )
        unrestricted_folder = ET.SubElement(
            root, "p", {"t": "b:UnrestrictedFolder", "m": "b=baja"}
        )
        self._build_folder_contents(unrestricted_folder, (self.folder_name,))
        return root

    def _build_folder_contents(
        self, parent_xml_element: ET.Element, folder_path_tuple: tuple[str, ...]
    ) -> None:
        """Build XML for a single folder. Top-level:
        - no subfolders  -> tiered layout (place all logic)
        - has subfolders -> Inputs | Folders | Outputs layout
        Subfolders: always tiered.
        """
        folder_name = folder_path_tuple[-1]
        self.log(
            f"--- Building folder: {'/'.join(folder_path_tuple)} ---",
            is_layout_log=True,
        )
        folder_element = ET.SubElement(
            parent_xml_element, "p", {"n": folder_name, "t": "b:Folder"}
        )

        components_in_folder = {
            name: data
            for name, data in self._components.items()
            if self._component_to_folder.get(name) == folder_path_tuple
        }

        if len(folder_path_tuple) == 1:
            sub_folders_in_this_view = self._sub_folders.get(folder_path_tuple, [])
            if not sub_folders_in_this_view:
                levels = self._calculate_levels(components_in_folder)
                comp_coords = self._position_components_normally(levels)
            else:
                comp_coords = self._position_top_level_interface(
                    components_in_folder, sub_folders_in_this_view
                )
                for sf in sub_folders_in_this_view:
                    if sf in comp_coords:
                        x, _y = comp_coords[sf]
                        comp_coords[sf] = (x, self.START_Y)
        else:
            levels = self._calculate_levels(components_in_folder)
            comp_coords = self._position_components_normally(levels)

        self._add_component_xml_tags(folder_element, components_in_folder, comp_coords)

        links_targeting_this_folder = [
            l
            for l in self._links
            if self._component_to_folder.get(l["target_name"]) == folder_path_tuple
        ]
        self._add_link_xml_tags(folder_element, links_targeting_this_folder)
        self._add_text_note_xml(folder_element, folder_path_tuple, comp_coords)

        # Recurse into subfolders
        for sub_folder_name in self._sub_folders.get(folder_path_tuple, []):
            self.log(
                f"About to recurse into sub-folder: {sub_folder_name}",
                is_layout_log=True,
            )
            self._build_folder_contents(
                folder_element, folder_path_tuple + (sub_folder_name,)
            )

    def _add_text_note_xml(
        self,
        folder_element: ET.Element,
        folder_path_tuple: tuple[str, ...],
        comp_coords: dict[str, tuple[int, int]],
    ) -> None:
        """Write the folder's ``b:WsTextBlock`` below every component."""
        note = self._text_notes.get(folder_path_tuple)
        if not note:
            return
        lines = wrap_note_text(note["text"])
        width, height = note_box_size(lines)
        x, y = note_position(comp_coords, self.START_X, self.START_Y, self.Y_INCREMENT)
        taken = {child.get("n") for child in folder_element}
        name, suffix = note["name"], 1
        while name in taken:  # never shadow a component slot of the same name
            name, suffix = f"{note['name']}{suffix}", suffix + 1
        element = ET.SubElement(
            folder_element,
            "p",
            {"n": name, "h": note["handle"], "t": "b:WsTextBlock"},
        )
        ET.SubElement(element, "p", {"n": "text", "v": encode_note_text(lines)})
        ET.SubElement(element, "p", {"n": "border", "v": "true"})
        ET.SubElement(
            element,
            "p",
            {"n": "wsAnnotation", "t": "b:WsAnnotation", "v": f"{x},{y},{width},{height}"},
        )

    def _position_top_level_interface(
        self, components: dict[str, dict], sub_folders: list[str]
    ) -> dict[str, tuple[int, int]]:
        """
        Special layout for the root folder with column wrapping.
        Layout: Outputs (left, wraps) | Folders (center) | Inputs (right, wraps).
        """
        self.log("Using TOP-LEVEL interface layout.", is_layout_log=True)
        coords: dict[str, tuple[int, int]] = {}
        inputs: list[str] = []
        outputs: list[str] = []
        MAX_ITEMS_PER_COLUMN = 150

        all_links_sources = {l["source_name"] for l in self._links}
        all_links_targets = {l["target_name"] for l in self._links}
        for name, data in components.items():
            if data.get("type") == "folder":
                continue
            is_target = name in all_links_targets
            is_source = name in all_links_sources
            if is_target and not is_source:
                inputs.append(name)
            elif is_source and not is_target:
                outputs.append(name)
            else:
                outputs.append(name)

        self.log(f"Categorised as INPUTS: {sorted(inputs)}", is_layout_log=True)
        self.log(f"Categorisd as OUTPUTS: {sorted(outputs)}", is_layout_log=True)
        self.log(f"Found SUB-FOLDERS: {sorted(sub_folders)}", is_layout_log=True)

        # --- Position Outputs with wrapping ---
        x = self.START_X
        y = self.START_Y
        for i, name in enumerate(sorted(outputs)):
            if i > 0 and i % MAX_ITEMS_PER_COLUMN == 0:
                x += self.X_COLUMN_WIDTH
                y = self.START_Y
            coords[name] = (x, y)
            self.log(
                f"Positioned OUTPUT '{name}' at {coords[name]}", is_layout_log=True
            )
            y += self.Y_INCREMENT

        num_output_cols = (len(outputs) - 1) // MAX_ITEMS_PER_COLUMN + 1
        folder_x_start = self.START_X + (num_output_cols * self.X_COLUMN_WIDTH)

        # Position folders horizontally
        x = folder_x_start
        y = self.START_Y
        for name in sorted(sub_folders):
            coords[name] = (x, y)
            self.log(
                f"Positioned FOLDER '{name}' at {coords[name]}", is_layout_log=True
            )
            x += self.X_COLUMN_WIDTH  # Correctly increment X for horizontal layout

        # Calculate input start position after all folder columns
        num_folder_cols = len(sub_folders)
        input_x_start = folder_x_start + (num_folder_cols * self.X_COLUMN_WIDTH)

        # Position Inputs with wrapping
        x = input_x_start
        y = self.START_Y
        for i, name in enumerate(sorted(inputs)):
            if i > 0 and i % MAX_ITEMS_PER_COLUMN == 0:
                x += self.X_COLUMN_WIDTH
                y = self.START_Y
            coords[name] = (x, y)
            self.log(f"Positioned INPUT '{name}' at {coords[name]}", is_layout_log=True)
            y += self.Y_INCREMENT

        return coords

    def _position_components_normally(
        self, levels: list[list[str]]
    ) -> dict[str, tuple[int, int]]:
        """Calculates X,Y coordinates for components inside a logic folder."""
        self.log(
            f"Using NORMAL component layout across {len(levels)} tiers.",
            is_layout_log=True,
        )
        comp_coords: dict[str, tuple[int, int]] = {}
        current_x = self.START_X
        for i, level in enumerate(levels):
            y_pos = self.START_Y
            self.log(
                f"  Positioning Tier {i + 1} with {len(level)} components.",
                is_layout_log=True,
            )
            for name in level:
                comp_coords[name] = (current_x, y_pos)
                y_pos += self.Y_INCREMENT
            current_x += self.X_COLUMN_WIDTH
        return comp_coords

    def _calculate_levels(
        self, components_in_scope: dict[str, dict]
    ) -> list[list[str]]:
        """Group components into left-to-right tiers by data flow.

        Feedback loops are found as strongly connected components (SCCs). Each
        SCC is placed as one group in a single tier, and the SCCs are then
        layered like an acyclic graph, so blocks downstream of a loop land in
        later tiers instead of sharing the loop's column. For graphs without
        cycles the result is the same Kahn layering as before (same tiers, same
        order), so existing acyclic wire sheets keep their coordinates.
        """
        order = list(components_in_scope)
        index = {name: i for i, name in enumerate(order)}
        adj: dict[str, list[str]] = defaultdict(list)
        for link in self._links:
            source, target = link["source_name"], link["target_name"]
            if source in components_in_scope and target in components_in_scope:
                adj[source].append(target)

        comp_of = self._strongly_connected_components(order, adj)
        groups: dict[int, list[str]] = defaultdict(list)
        for name in order:
            groups[comp_of[name]].append(name)  # members keep insertion order

        # Condensation graph. Keep one entry per link so in-degree counting
        # matches the original Kahn pass on acyclic graphs.
        g_in: dict[int, int] = {g: 0 for g in groups}
        g_adj: dict[int, list[tuple[str, int]]] = defaultdict(list)
        for u in order:
            for v in adj.get(u, []):
                gu, gv = comp_of[u], comp_of[v]
                if gu == gv:
                    continue
                g_adj[gu].append((v, gv))
                g_in[gv] += 1

        first = {g: min(index[m] for m in members) for g, members in groups.items()}
        queue: deque[int] = deque(sorted((g for g, d in g_in.items() if d == 0), key=first.get))
        levels: list[list[str]] = []
        seen: set[int] = set()
        while queue:
            current: list[str] = []
            for _ in range(len(queue)):
                g = queue.popleft()
                if g in seen:
                    continue
                seen.add(g)
                current.extend(groups[g])
                # Same visiting order as before: targets sorted by name.
                for _v, gv in sorted(g_adj.get(g, []), key=lambda item: item[0]):
                    g_in[gv] -= 1
                    if g_in[gv] == 0:
                        queue.append(gv)
            if current:
                levels.append(current)
        return levels

    @staticmethod
    def _strongly_connected_components(
        order: list[str], adj: dict[str, list[str]]
    ) -> dict[str, int]:
        """Tarjan's algorithm (iterative, deterministic in *order*)."""
        index_of: dict[str, int] = {}
        low: dict[str, int] = {}
        on_stack: set[str] = set()
        stack: list[str] = []
        comp_of: dict[str, int] = {}
        counter = 0
        n_comp = 0
        for root in order:
            if root in index_of:
                continue
            work: list[tuple[str, int]] = [(root, 0)]
            while work:
                node, i = work.pop()
                if i == 0:
                    index_of[node] = low[node] = counter
                    counter += 1
                    stack.append(node)
                    on_stack.add(node)
                succ = adj.get(node, [])
                recurse = False
                while i < len(succ):
                    w = succ[i]
                    i += 1
                    if w not in index_of:
                        work.append((node, i))
                        work.append((w, 0))
                        recurse = True
                        break
                    if w in on_stack:
                        low[node] = min(low[node], index_of[w])
                if recurse:
                    continue
                if low[node] == index_of[node]:
                    while True:
                        w = stack.pop()
                        on_stack.discard(w)
                        comp_of[w] = n_comp
                        if w == node:
                            break
                    n_comp += 1
                if work:
                    parent = work[-1][0]
                    low[parent] = min(low[parent], low[node])
        return comp_of

    def _add_component_xml_tags(
        self,
        folder_element: ET.Element,
        components: dict[str, dict],
        coords: dict[str, tuple[int, int]],
    ) -> None:

        def _write_facets_if_enum(element, enum_range):
            # enum_range may be dict {"Occupied":0, ...} or already a "E:{...}" string
            if isinstance(enum_range, dict):
                pairs = ",".join(f"{k}={v}" for k, v in enum_range.items())
                v = f"range=E:{{{pairs}}}"
            else:
                s = str(enum_range)
                v = (
                    s
                    if s.startswith("range=E:{") and s.endswith("}")
                    else f"range=E:{s if s.startswith('{') else '{'+s+'}'}"
                )
            ET.SubElement(element, "p", {"n": "facets", "t": "b:Facets", "v": v})

        def _encode_dynamic_enum(value_index, enum_range):
            # enum_range may be dict or "{A=0,B=1}" string
            if isinstance(enum_range, dict):
                pairs = ",".join(f"{k}={v}" for k, v in enum_range.items())
                range_str = f"{{{pairs}}}"
            else:
                s = str(enum_range)
                # normalize: ensure single enclosing braces only
                range_str = (
                    s
                    if (s.startswith("{") and s.endswith("}"))
                    else "{" + s.strip("{}") + "}"
                )
            return f"{int(value_index)}@{range_str}"  # <-- no extra brace!

        for name, data in components.items():
            attrs = {"n": name, "t": data["type"], "h": data["handle"]}
            if ":" in data["type"]:
                prefix = data["type"].split(":")[0]
                if prefix == "sch":
                    attrs["m"] = "sch=schedule"
                else:
                    attrs["m"] = f"{prefix}={prefix}"
            element = ET.SubElement(folder_element, "p", attrs)

            if data["type"].startswith("cdlSim:"):
                raise ValueError(
                    f"Refusing to serialize simulation-only type {data['type']!r} "
                    f"for component {name!r}."
                )
            if data["type"] in _REFUSE_UNWRITTEN_PROPERTIES:
                # A property set after the component was added gets the same answer.
                unknown = _unwritten_properties(data["type"], data.get("properties", {}))
                if unknown:
                    raise ValueError(_unwritten_properties_message(data["type"], name, unknown))
            if data["type"] == "control:NumericWritable":
                default_val = data["properties"].get("defaultValue", 0.0)
                out_slot = ET.SubElement(
                    element, "p", {"n": "out", "f": "s", "t": "b:StatusNumeric"}
                )
                ET.SubElement(out_slot, "p", {"n": "value", "v": str(default_val)})
                ET.SubElement(
                    out_slot,
                    "p",
                    {"n": "status", "v": "0;activeLevel=e:17@control:PriorityLevel"},
                )
                fallback_slot = ET.SubElement(
                    element, "p", {"n": "fallback", "t": "b:StatusNumeric"}
                )
                ET.SubElement(fallback_slot, "p", {"n": "value", "v": str(default_val)})
                facets_prop = data["properties"].get("facets")
                if (
                    isinstance(facets_prop, dict)
                    and facets_prop.get("type") == "b:Facets"
                ):
                    ET.SubElement(
                        element,
                        "p",
                        {
                            "n": "facets",
                            "t": "b:Facets",
                            "v": str(facets_prop.get("value", "")),
                        },
                    )
                elif isinstance(facets_prop, str):
                    ET.SubElement(
                        element,
                        "p",
                        {"n": "facets", "t": "b:Facets", "v": facets_prop},
                    )
                ET.SubElement(element, "p", {"n": "in16", "f": "tsL"})
            elif data["type"] == "control:BooleanWritable":
                fallback_prop = data["properties"].get("fallback", {})
                fallback_val = fallback_prop.get("value", "false")
                fallback_slot = ET.SubElement(
                    element, "p", {"n": "fallback", "t": "b:StatusBoolean"}
                )
                ET.SubElement(
                    fallback_slot, "p", {"n": "value", "v": str(fallback_val).lower()}
                )
            elif data["type"] == "control:StringWritable":
                default_val = data["properties"].get("defaultValue", "")
                out_slot = ET.SubElement(
                    element, "p", {"n": "out", "f": "s", "t": "b:StatusString"}
                )
                ET.SubElement(out_slot, "p", {"n": "value", "v": str(default_val)})
                ET.SubElement(
                    out_slot,
                    "p",
                    {"n": "status", "v": "0;activeLevel=e:17@control:PriorityLevel"},
                )
                fallback_slot = ET.SubElement(
                    element, "p", {"n": "fallback", "t": "b:StatusString"}
                )
                ET.SubElement(fallback_slot, "p", {"n": "value", "v": str(default_val)})
                ET.SubElement(element, "p", {"n": "in16", "f": "tsL"})

            elif data["type"] == "kitControl:NumericConst":
                out = ET.SubElement(element, "p", {"n": "out", "t": "b:StatusNumeric"})
                props = data.get("properties", {})
                val = props.get("value")
                if val is None:
                    out_prop = props.get("out")
                    if isinstance(out_prop, dict):
                        val = out_prop.get("value", 0.0)
                    elif out_prop is not None:
                        val = out_prop
                    else:
                        val = 0.0
                ET.SubElement(out, "p", {"n": "value", "v": str(val)})

            elif data["type"] == "kitControl:BooleanConst":
                out = ET.SubElement(element, "p", {"n": "out", "t": "b:StatusBoolean"})
                val = data["properties"].get(
                    "value", data["properties"].get("out", {}).get("value", False)
                )
                ET.SubElement(out, "p", {"n": "value", "v": str(bool(val)).lower()})

            elif data["type"] == "control:EnumWritable":
                # facets (range)
                facets_str = data["properties"].get("facets")
                if facets_str is not None:
                    _write_facets_if_enum(element, facets_str)

                # fallback value
                fb = ET.SubElement(element, "p", {"n": "fallback", "t": "b:StatusEnum"})

                # Correctly get the default index from the 'value' key provided by add_enum_writable
                fallback_props = data["properties"].get("fallback", {})
                default_index = fallback_props.get("value", "0")

                # Extract just the "{...}" part from the facets string for the encoder
                range_only_str = "{}"
                if facets_str and isinstance(facets_str, str) and ":" in facets_str:
                    range_only_str = facets_str.split(":", 1)[-1]

                fb_val = _encode_dynamic_enum(default_index, range_only_str)
                ET.SubElement(fb, "p", {"n": "value", "v": fb_val})

            elif data["type"] == "kitControl:EnumConst":
                # facets required here too
                enum_range = data["properties"].get("facets")
                if enum_range is not None:
                    _write_facets_if_enum(element, enum_range)
                out = ET.SubElement(element, "p", {"n": "out", "t": "b:StatusEnum"})
                idx = data["properties"].get("index")
                if idx is None and "value" in data["properties"]:
                    raw_str = str(data["properties"]["value"])
                    # Split the string at the '@'
                    parts = raw_str.split("@", 1)
                    if len(parts) == 2:
                        index_part = parts[0]
                        # Aggressively strip all braces from the range part and add them back correctly
                        range_part = "{" + parts[1].strip("{}") + "}"
                        sanitized_value = f"{index_part}@{range_part}"
                    else:
                        # If format is unexpected, pass through, but this is the safe path
                        sanitized_value = raw_str
                    ET.SubElement(out, "p", {"n": "value", "v": sanitized_value})
                    # --- END OF NEW LOGIC ---
                else:
                    # preferred: index + range → encoded value
                    ET.SubElement(
                        out,
                        "p",
                        {
                            "n": "value",
                            "v": _encode_dynamic_enum(idx or 0, enum_range or {}),
                        },
                    )

            elif data["type"] == "kitControl:BooleanSwitch":
                # Not strictly required, but mirrors how we emit defaults for NumericSwitch
                in_switch_slot = ET.SubElement(
                    element, "p", {"n": "inSwitch", "f": "sL", "t": "b:StatusBoolean"}
                )
                ET.SubElement(in_switch_slot, "p", {"n": "value", "v": "false"})
                ET.SubElement(
                    in_switch_slot,
                    "p",
                    {"n": "status", "v": "0;activeLevel=e:17@control:PriorityLevel"},
                )
                # Defaults for inTrue/inFalse (boolean)
                in_true_slot = ET.SubElement(
                    element, "p", {"n": "inTrue", "f": "sL", "t": "b:StatusBoolean"}
                )
                ET.SubElement(in_true_slot, "p", {"n": "value", "v": "true"})
                in_false_slot = ET.SubElement(
                    element, "p", {"n": "inFalse", "f": "sL", "t": "b:StatusBoolean"}
                )
                ET.SubElement(in_false_slot, "p", {"n": "value", "v": "false"})

            elif data["type"] == "kitControl:NumericSwitch":
                in_switch_slot = ET.SubElement(
                    element, "p", {"n": "inSwitch", "f": "sL", "t": "b:StatusBoolean"}
                )
                ET.SubElement(in_switch_slot, "p", {"n": "value", "v": "false"})
                ET.SubElement(
                    in_switch_slot,
                    "p",
                    {"n": "status", "v": "0;activeLevel=e:17@control:PriorityLevel"},
                )
                in_true_slot = ET.SubElement(
                    element, "p", {"n": "inTrue", "f": "sL", "t": "b:StatusNumeric"}
                )
                ET.SubElement(in_true_slot, "p", {"n": "value", "v": "0.0"})
                in_false_slot = ET.SubElement(
                    element, "p", {"n": "inFalse", "f": "sL", "t": "b:StatusNumeric"}
                )
                ET.SubElement(in_false_slot, "p", {"n": "value", "v": "0.0"})
                for prop_name, prop_value in data["properties"].items():
                    ET.SubElement(element, "p", {"n": prop_name, "v": str(prop_value)})
            elif data["type"] == "kitControl:BooleanDelay":
                ET.SubElement(element, "p", {"n": "in", "f": "sL"})
                on_d = data["properties"].get("onDelay", "0")
                off_d = data["properties"].get("offDelay", "0")
                if isinstance(on_d, dict):
                    on_d = on_d.get("value", "0")
                if isinstance(off_d, dict):
                    off_d = off_d.get("value", "0")
                ET.SubElement(
                    element,
                    "p",
                    {"n": "onDelay", "f": "L", "t": "b:RelTime", "v": str(on_d)},
                )
                ET.SubElement(
                    element,
                    "p",
                    {"n": "offDelay", "f": "L", "t": "b:RelTime", "v": str(off_d)},
                )

            elif data["type"] == "control:TimeTrigger":
                tm = data["properties"].get("triggerMode")
                if isinstance(tm, dict) and "value" in tm:
                    ET.SubElement(
                        element,
                        "p",
                        {
                            "n": "triggerMode",
                            "t": "control:IntervalTriggerMode",
                            "v": str(tm["value"]),
                        },
                    )
                elif isinstance(tm, str):
                    ET.SubElement(
                        element,
                        "p",
                        {
                            "n": "triggerMode",
                            "t": "control:IntervalTriggerMode",
                            "v": tm,
                        },
                    )
                for prop_name, prop_value in data["properties"].items():
                    if prop_name == "triggerMode":
                        continue
                    ET.SubElement(element, "p", {"n": prop_name, "v": str(prop_value)})
            elif data["type"] == "kitControl:MultiVibrator":
                per = data["properties"].get("period", "10000")
                if isinstance(per, dict):
                    per = per.get("value", "10000")
                ET.SubElement(
                    element,
                    "p",
                    {"n": "period", "f": "L", "t": "b:RelTime", "v": str(per)},
                )
            elif data["type"] == "kitControl:NumericDelay":
                props = data.get("properties", {})
                max_step = props.get("maxStepSize", 0.0)
                if isinstance(max_step, dict):
                    max_step = max_step.get("value", 0.0)
                ET.SubElement(
                    element,
                    "p",
                    {
                        "n": "maxStepSize",
                        "f": "L",
                        "t": "b:Double",
                        "v": str(max_step),
                    },
                )
                update_time = props.get("updateTime")
                if isinstance(update_time, dict):
                    update_time = update_time.get("value")
                if update_time is not None:
                    ET.SubElement(
                        element,
                        "p",
                        {
                            "n": "updateTime",
                            "f": "L",
                            "t": "b:RelTime",
                            "v": str(update_time),
                        },
                    )
            elif data["type"] == "kitControl:OneShot":
                # Add the standard 'in' slot for the trigger
                ET.SubElement(element, "p", {"n": "in", "f": "sL"})

                # Get properties
                props = data.get("properties", {})

                # Check if a 'time' property was explicitly provided
                if "time" in props:
                    time = props.get("time")

                    # Handle cases where properties might be passed in a nested dict
                    if isinstance(time, dict):
                        time = time.get("value")

                    # Only add the element if a time value was actually found
                    if time is not None:
                        ET.SubElement(
                            element,
                            "p",
                            {"n": "time", "t": "b:RelTime", "v": str(time)},
                        )
            elif data["type"] == "kitControl:Counter":
                props = data.get("properties", {})

                # Create the 'out' slot
                out_slot = ET.SubElement(
                    element, "p", {"n": "out", "f": "s", "t": "b:StatusNumeric"}
                )
                if props.get("outValue") is not None:
                    ET.SubElement(
                        out_slot, "p", {"n": "value", "v": str(props.get("outValue"))}
                    )

                # Define all the input slots and actions for the Counter
                ET.SubElement(
                    element, "p", {"n": "countUp", "f": "sL", "t": "b:StatusBoolean"}
                )
                ET.SubElement(
                    element, "p", {"n": "countDown", "f": "sL", "t": "b:StatusBoolean"}
                )

                # CORRECTED: Create presetValue as a complex property with a nested value
                preset_val_slot = ET.SubElement(
                    element,
                    "p",
                    {"n": "presetValue", "f": "sL", "t": "b:StatusNumeric"},
                )
                ET.SubElement(
                    preset_val_slot, "p", {"n": "value", "v": "0.0"}
                )  # Default nested value

                ET.SubElement(element, "a", {"n": "clear", "f": "aL"})
                ET.SubElement(element, "a", {"n": "preset", "f": "aL"})

                # Handle static properties like countIncrement and initialValue
                if props.get("countIncrement") is not None:
                    ET.SubElement(
                        element,
                        "p",
                        {
                            "n": "countIncrement",
                            "f": "L",
                            "t": "b:Float",
                            "v": str(props.get("countIncrement")),
                        },
                    )
                if props.get("initialValue") is not None:
                    ET.SubElement(
                        element,
                        "p",
                        {
                            "n": "initialValue",
                            "f": "L",
                            "t": "b:Float",
                            "v": str(props.get("initialValue")),
                        },
                    )
            elif data["type"] == "kitControl:BooleanLatch":
                ET.SubElement(element, "p", {"n": "clock", "f": "tsoL"})
                in_slot = ET.SubElement(
                    element, "p", {"n": "in", "f": "sL", "t": "b:StatusBoolean"}
                )
                ET.SubElement(in_slot, "p", {"n": "value", "v": "false"})
                ET.SubElement(
                    in_slot,
                    "p",
                    {"n": "status", "v": "0;activeLevel=e:17@control:PriorityLevel"},
                )
            elif data["type"] == "kitControl:Reset":
                for slot_name in [
                    "inA",
                    "inputLowLimit",
                    "inputHighLimit",
                    "outputLowLimit",
                    "outputHighLimit",
                ]:
                    prop_val = data["properties"].get(slot_name)
                    if isinstance(prop_val, dict):
                        val = prop_val.get("value", 0.0)
                    elif prop_val is not None:
                        val = prop_val
                    else:
                        val = 0.0
                    slot_el = ET.SubElement(
                        element,
                        "p",
                        {"n": slot_name, "f": "L", "t": "b:StatusNumeric"},
                    )
                    ET.SubElement(slot_el, "p", {"n": "value", "v": str(val)})
                    ET.SubElement(
                        slot_el,
                        "p",
                        {
                            "n": "status",
                            "v": "0;activeLevel=e:17@control:PriorityLevel",
                        },
                    )
            elif data["type"] == "kitControl:LoopPoint":

                props = data.get("properties", {})
                loop_enable_val: bool = True
                loop_prop = props.get("loopEnable")
                if isinstance(loop_prop, dict):
                    loop_enable_val = bool(loop_prop.get("value", loop_enable_val))
                elif loop_prop is not None:
                    loop_enable_val = bool(loop_prop)
                enable_slot = ET.SubElement(
                    element,
                    "p",
                    {"n": "loopEnable", "f": "L", "t": "b:StatusBoolean"},
                )
                ET.SubElement(
                    enable_slot, "p", {"n": "value", "v": str(loop_enable_val).lower()}
                )
                ET.SubElement(
                    enable_slot,
                    "p",
                    {"n": "status", "v": "0;activeLevel=e:17@control:PriorityLevel"},
                )
                cv_val: float = 0.0
                cv_prop = props.get("controlledVariable")
                if isinstance(cv_prop, dict):
                    cv_val = float(cv_prop.get("value", cv_val))
                elif cv_prop is not None:
                    cv_val = float(cv_prop)
                cv_slot = ET.SubElement(
                    element,
                    "p",
                    {"n": "controlledVariable", "f": "L", "t": "b:StatusNumeric"},
                )
                ET.SubElement(cv_slot, "p", {"n": "value", "v": str(cv_val)})
                ET.SubElement(
                    cv_slot,
                    "p",
                    {"n": "status", "v": "0;activeLevel=e:17@control:PriorityLevel"},
                )
                sp_val: float = 0.0
                sp_prop = props.get("setpoint")
                if isinstance(sp_prop, dict):
                    sp_val = float(sp_prop.get("value", sp_val))
                elif sp_prop is not None:
                    sp_val = float(sp_prop)
                sp_slot = ET.SubElement(
                    element,
                    "p",
                    {"n": "setpoint", "f": "L", "t": "b:StatusNumeric"},
                )
                ET.SubElement(sp_slot, "p", {"n": "value", "v": str(sp_val)})
                ET.SubElement(
                    sp_slot,
                    "p",
                    {"n": "status", "v": "0;activeLevel=e:17@control:PriorityLevel"},
                )
                action_slot = ET.SubElement(element, "p", {"n": "loopAction", "f": "L"})
                # Direct is the stock default and is left unwritten, which is
                # the form that has been loaded on a station.
                if _loop_action(props.get("loopAction")) == "reverse":
                    action_slot.set("v", "reverse")
                pc_val: float = 0.0
                pc_prop = props.get("proportionalConstant")
                if isinstance(pc_prop, dict):
                    pc_val = float(pc_prop.get("value", pc_val))
                elif pc_prop is not None:
                    pc_val = float(pc_prop)
                ET.SubElement(
                    element,
                    "p",
                    {
                        "n": "proportionalConstant",
                        "f": "L",
                        "t": "b:Double",
                        "v": str(pc_val),
                    },
                )
                ic_val: float = 0.0
                ic_prop = props.get("integralConstant")
                if isinstance(ic_prop, dict):
                    ic_val = float(ic_prop.get("value", ic_val))
                elif ic_prop is not None:
                    ic_val = float(ic_prop)
                ET.SubElement(
                    element,
                    "p",
                    {
                        "n": "integralConstant",
                        "f": "L",
                        "t": "b:Double",
                        "v": str(ic_val),
                    },
                )
                dc_prop = props.get("derivativeConstant")
                if dc_prop is not None:
                    dc_val: float = 0.0
                    if isinstance(dc_prop, dict):
                        dc_val = float(dc_prop.get("value", 0.0))
                    else:
                        dc_val = float(dc_prop)
                    ET.SubElement(
                        element,
                        "p",
                        {
                            "n": "derivativeConstant",
                            "f": "L",
                            "t": "b:Double",
                            "v": str(dc_val),
                        },
                    )
                for limit_name in ("minimumOutput", "maximumOutput"):
                    limit_prop = props.get(limit_name)
                    if isinstance(limit_prop, dict):
                        limit_prop = limit_prop.get("value")
                    if limit_prop is None:
                        continue
                    ET.SubElement(
                        element,
                        "p",
                        {
                            "n": limit_name,
                            "f": "L",
                            "t": "b:Double",
                            "v": str(float(limit_prop)),
                        },
                    )
                for action_name in data.get("actions", {}):
                    ET.SubElement(element, "a", {"n": action_name, "f": "L"})

            elif data["type"] == "kitControl:LeadLagCycles":
                props = data.get("properties", {})
                for prop_name, prop_value in props.items():
                    # Check for time-based properties and parse them correctly
                    if prop_name.lower() in (
                        "maxruntime",
                        "feedbackdelay",
                        "clearalarmtime",
                    ):
                        ms_val = _parse_time_to_ms(prop_value)
                        ET.SubElement(
                            element,
                            "p",
                            {"n": prop_name, "t": "b:RelTime", "v": ms_val},
                        )
                    else:
                        ET.SubElement(
                            element, "p", {"n": prop_name, "v": str(prop_value)}
                        )

            elif data["type"] == "kitControl:LeadLagRuntime":
                props = data.get("properties", {})
                for prop_name, prop_value in props.items():
                    # Check for time-based properties and parse them correctly
                    if prop_name.lower() in (
                        "maxruntime",
                        "feedbackdelay",
                        "clearalarmtime",
                    ):
                        ms_val = _parse_time_to_ms(prop_value)
                        ET.SubElement(
                            element,
                            "p",
                            {"n": prop_name, "t": "b:RelTime", "v": ms_val},
                        )
                    else:
                        ET.SubElement(
                            element, "p", {"n": prop_name, "v": str(prop_value)}
                        )

            elif data["type"] == "sch:BooleanSchedule":
                self._build_schedule_xml(element, name, data, "Boolean", False)

            elif data["type"] == "sch:EnumSchedule":
                props = data.get("properties", {})
                facets_val = props.get("facets")
                if facets_val is not None:
                    ET.SubElement(
                        element,
                        "p",
                        {"n": "facets", "t": "b:Facets", "v": str(facets_val)},
                    )
                self._build_schedule_xml(element, name, data, "Enum", "0")

            elif data["type"] == "sch:NumericSchedule":
                self._build_schedule_xml(element, name, data, "Numeric", 0.0)

            elif data["type"] == "kitControl:Psychrometric":
                # Define the linkable INPUT slots. This is correct and necessary.
                in_temp_slot = ET.SubElement(
                    element, "p", {"n": "inTemp", "f": "sL", "t": "b:StatusNumeric"}
                )
                ET.SubElement(in_temp_slot, "p", {"n": "value", "v": "0.0"})
                ET.SubElement(
                    in_temp_slot,
                    "p",
                    {"n": "status", "v": "0;activeLevel=e:17@control:PriorityLevel"},
                )

                in_humidity_slot = ET.SubElement(
                    element, "p", {"n": "inHumidity", "f": "sL", "t": "b:StatusNumeric"}
                )
                ET.SubElement(in_humidity_slot, "p", {"n": "value", "v": "0.0"})
                ET.SubElement(
                    in_humidity_slot,
                    "p",
                    {"n": "status", "v": "0;activeLevel=e:17@control:PriorityLevel"},
                )

            else:
                for prop_name, prop_value in data["properties"].items():
                    ET.SubElement(element, "p", {"n": prop_name, "v": str(prop_value)})

            x, y = coords.get(name, (self.START_X, self.START_Y))
            ET.SubElement(
                element,
                "p",
                {
                    "n": "wsAnnotation",
                    "t": "b:WsAnnotation",
                    "v": f"{int(x)},{int(y)},8",
                },
            )

    def _build_schedule_xml(
        self,
        element: ET.Element,
        name: str,
        data: dict,
        value_type: Literal["Numeric", "Enum", "Boolean"],
        default_value: Any,
    ) -> None:
        """Shared helper to build the XML for any schedule type."""
        self.log(f"Building sch:{value_type}Schedule component '{name}'...")
        props = data.get("properties", {})
        status_type = f"b:Status{value_type}"

        # --- Value Formatting Helper for Enums ---
        def format_enum_value(val: Any, facets_str: str) -> str:
            if not facets_str:
                return str(val)
            if facets_str.startswith("range=E:"):
                facets_str = facets_str.split(":", 1)[1]
            return f"{val}@{facets_str}"

        # --- 1. Handle defaultOutput ---
        default_val = default_value
        default_prop = props.get("defaultOutput")
        if isinstance(default_prop, dict):
            default_val = default_prop.get("value", default_val)
        elif default_prop is not None:
            default_val = default_prop

        def_slot = ET.SubElement(element, "p", {"n": "defaultOutput", "t": status_type})

        if value_type == "Enum":
            final_def_val = format_enum_value(default_val, props.get("facets", ""))
        elif value_type == "Boolean":
            final_def_val = str(default_val).lower()
        else:  # Numeric
            final_def_val = str(float(default_val))
        ET.SubElement(def_slot, "p", {"n": "value", "v": final_def_val})
        self.log(f"  + Added defaultOutput with value: {final_def_val}")

        # --- 2. Build the <effective> block ---
        effective_data = props.get("effective")
        if effective_data:
            self.log("  + Building effective block...")
            eff = ET.SubElement(
                element, "p", {"n": "effective", "t": "sch:DateRangeSchedule"}
            )
            for edge in ("start", "end"):
                if edge in effective_data:
                    es = ET.SubElement(eff, "p", {"n": edge, "t": "sch:DateSchedule"})
                    ET.SubElement(
                        ET.SubElement(
                            es, "p", {"n": "yearSchedule", "t": "sch:YearSchedule"}
                        ),
                        "p",
                        {"n": "alwaysEffective", "v": "true"},
                    )
                    ET.SubElement(
                        ET.SubElement(
                            es, "p", {"n": "monthSchedule", "t": "sch:MonthSchedule"}
                        ),
                        "p",
                        {"n": "singleSelection", "v": "true"},
                    )
                    ET.SubElement(
                        ET.SubElement(
                            es, "p", {"n": "daySchedule", "t": "sch:DayOfMonthSchedule"}
                        ),
                        "p",
                        {"n": "singleSelection", "v": "true"},
                    )
                    ET.SubElement(
                        ET.SubElement(
                            es,
                            "p",
                            {"n": "weekdaySchedule", "t": "sch:WeekdaySchedule"},
                        ),
                        "p",
                        {"n": "singleSelection", "v": "true"},
                    )
                    self.log(f"    - Added effective/{edge} schedule")
        else:
            self.log("  - No 'effective' data found, skipping.")

        # --- 3. Build the <schedule> and <week> blocks ---
        schedule_data = props.get("schedule", {})
        if schedule_data:
            self.log("  + Building main schedule block...")
            sched = ET.SubElement(
                element, "p", {"n": "schedule", "t": "sch:CompositeSchedule"}
            )
            ET.SubElement(
                sched, "p", {"n": "specialEvents", "t": "sch:CompositeSchedule"}
            )

            week_data = schedule_data.get("week", {})
            if week_data:
                self.log("    - Building week schedule...")
                week = ET.SubElement(sched, "p", {"n": "week", "t": "sch:WeekSchedule"})

                days_order = [
                    "sunday",
                    "monday",
                    "tuesday",
                    "wednesday",
                    "thursday",
                    "friday",
                    "saturday",
                ]
                for idx, day_name in enumerate(days_order):
                    day_entry = week_data.get(day_name, {})
                    if not day_entry:
                        self.log(
                            f"      - Skipping day: {day_name.capitalize()} (not in props)"
                        )
                        continue

                    d = ET.SubElement(
                        week, "p", {"n": day_name, "t": "sch:DailySchedule"}
                    )
                    day_details = day_entry.get("day", {})
                    day_node = ET.SubElement(
                        d, "p", {"n": "day", "t": "sch:DaySchedule"}
                    )

                    # MODIFIED: Look for a list of 'times' or a single 'time'
                    time_entries = day_details.get("times", [])
                    if not time_entries and "time" in day_details:
                        time_entries = [day_details["time"]]

                    if time_entries:
                        for i, time_details in enumerate(time_entries):
                            value_details = time_details.get("effectiveValue", {})
                            val = value_details.get("value")
                            self.log(
                                f"      - Processing active day: {day_name.capitalize()} (Start: {time_details.get('start')}, Finish: {time_details.get('finish')}, Value: {val})"
                            )

                            time_node_name = "time" if i == 0 else f"time{i}"
                            tnode = ET.SubElement(
                                day_node,
                                "p",
                                {"n": time_node_name, "t": "sch:TimeSchedule"},
                            )
                            ET.SubElement(
                                tnode,
                                "p",
                                {
                                    "n": "start",
                                    "t": "b:Time",
                                    "v": time_details.get("start"),
                                },
                            )
                            ET.SubElement(
                                tnode,
                                "p",
                                {
                                    "n": "finish",
                                    "t": "b:Time",
                                    "v": time_details.get("finish"),
                                },
                            )

                            if val is not None:
                                ev = ET.SubElement(
                                    tnode,
                                    "p",
                                    {"n": "effectiveValue", "t": status_type},
                                )
                                if value_type == "Enum":
                                    final_val_str = format_enum_value(
                                        val, props.get("facets", "")
                                    )
                                elif value_type == "Boolean":
                                    final_val_str = str(val).lower()
                                else:  # Numeric
                                    final_val_str = str(float(val))
                                ET.SubElement(
                                    ev, "p", {"n": "value", "v": final_val_str}
                                )
                    else:
                        self.log(
                            f"      - Processing empty day: {day_name.capitalize()}"
                        )

                    days_node = ET.SubElement(
                        d, "p", {"n": "days", "t": "sch:WeekdaySchedule"}
                    )
                    ET.SubElement(
                        days_node, "p", {"n": "set", "t": "b:EnumSet", "v": str(idx)}
                    )
            else:
                self.log("    - No 'week' data found in schedule, skipping.")
        else:
            self.log("  - No 'schedule' data found, skipping.")

        # --- 4. Handle current 'out' value ---
        out_val = default_val
        out_prop = props.get("out")
        if isinstance(out_prop, dict):
            out_val = out_prop.get("value", out_val)
        elif out_prop is not None:
            out_val = out_prop

        out_slot = ET.SubElement(element, "p", {"n": "out", "t": status_type})
        if value_type == "Enum":
            final_out_val_str = format_enum_value(out_val, props.get("facets", ""))
        elif value_type == "Boolean":
            final_out_val_str = str(out_val).lower()
        else:  # Numeric
            final_out_val_str = str(float(out_val))
        ET.SubElement(out_slot, "p", {"n": "value", "v": final_out_val_str})
        self.log(f"  + Added out with value: {final_out_val_str}")
        self.log(f"Finished building sch:{value_type}Schedule '{name}'.")

    def _add_link_xml_tags(self, folder_element: ET.Element, links: list[dict]) -> None:
        """Adds nested link tags for all links targeting components in this folder.

        Niagara Workbench expects links to be represented as child ``<p>`` elements
        underneath the target component rather than as top‑level ``<l>`` tags.  Each
        link element receives a sequential name (``Link``, ``Link1``, …) based on
        how many links already exist for the target component.  The link
        definition includes ``sourceOrd``, ``sourceSlotName`` and
        ``targetSlotName`` properties.  If a conversion type is present, a
        ``converter`` property is added with the appropriate module prefix.

        Parameters
        ----------
        folder_element : ET.Element
            The XML element representing the current folder.  Links are only
            added for components defined directly in this folder.
        links : List[Dict]
            A list of dictionaries describing the links that target components in
            this folder.  Each dictionary contains ``source_name``,
            ``source_slot``, ``target_name``, ``target_slot``, and optional
            ``converter_type`` and ``link_type`` (defaults to ``"b:Link"``).
        """
        from collections import defaultdict

        link_counters: dict[str, int] = defaultdict(int)
        for link in links:
            target_name = link["target_name"]
            target_handle = self._handle_map.get(target_name)
            if not target_handle:
                continue
            target_element = folder_element.find(f"./p[@h='{target_handle}']")
            if target_element is None:
                continue
            count = link_counters[target_name]
            link_name = "Link" if count == 0 else f"Link{count}"
            link_counters[target_name] += 1
            link_type = link.get("link_type", "b:Link")
            link_element = ET.SubElement(
                target_element, "p", {"n": link_name, "t": link_type}
            )
            ET.SubElement(
                link_element,
                "p",
                {"n": "sourceOrd", "v": f"h:{self._handle_map[link['source_name']]}"},
            )
            ET.SubElement(link_element, "p", {"n": "relationTags", "v": ""})
            ET.SubElement(link_element, "p", {"n": "relationId", "v": "n:dataLink"})
            ET.SubElement(
                link_element, "p", {"n": "sourceSlotName", "v": link["source_slot"]}
            )
            ET.SubElement(
                link_element, "p", {"n": "targetSlotName", "v": link["target_slot"]}
            )
            conv_type = link.get("converter_type")
            if conv_type:
                ET.SubElement(
                    link_element,
                    "p",
                    {
                        "n": "converter",
                        "m": "conv=converters",
                        "t": conv_type,
                    },
                )
