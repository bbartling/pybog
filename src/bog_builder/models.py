"""Pydantic models and helper functions for validating components, links and reduction blocks."""

from __future__ import annotations

import re
import sys
from typing import Any

if sys.version_info >= (3, 11):
    from typing import Self
else:
    from typing_extensions import Self

try:
    from pydantic import BaseModel, Field, ValidationInfo, field_validator, model_validator
except ImportError as exc:
    raise ImportError(
        "pydantic is required for bog_builder models. Please install pydantic>=2."
    ) from exc

from .type_maps import (
    COMPONENT_OUTPUT_TYPE,
    COMPONENT_SLOT_MAP,
    CONVERSION_MAP,
    SLOT_TYPE_MAPPING,
    expected_slot_type,
    link_source_data_type,
    resolve_link_conversion,
    validate_link_slot,
)

# Niagara folder / component names: letter-or-underscore start, then alnum/underscore.
# Dots, spaces, hyphens, and leading digits raise IllegalNameException in Workbench.
NIAGARA_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def validate_niagara_name(name: str, *, kind: str = "name") -> str:
    """Return *name* if it is a legal Niagara identifier, else raise ``ValueError``."""
    if not isinstance(name, str) or not name:
        raise ValueError(f"{kind} must be a non-empty string.")
    if not NIAGARA_NAME_RE.match(name):
        suggestion = f"Calc_{re.sub(r'[^A-Za-z0-9_]', '_', name)}"
        if suggestion[0].isdigit():
            suggestion = f"Calc_{suggestion}"
        raise ValueError(
            f"Invalid {kind} '{name}'. Names must start with a letter or underscore "
            f"and contain only letters, digits or underscores (Niagara rejects dots, "
            f"spaces, hyphens, and leading digits). Consider renaming it to '{suggestion}'."
        )
    return name

# Re-exported for backward compatibility (historically defined in this module).
__all__ = [
    "COMPONENT_OUTPUT_TYPE",
    "COMPONENT_SLOT_MAP",
    "CONVERSION_MAP",
    "SLOT_TYPE_MAPPING",
    "ComponentDefinition",
    "LinkDefinition",
    "ReductionBlockDefinition",
    "_parse_time_to_ms",
    "expected_slot_type",
    "link_source_data_type",
    "resolve_link_conversion",
    "validate_link_slot",
]

# ==========================================================================
# Legacy placement: type maps now live in ``bog_builder.type_maps``.
# ==========================================================================


def _parse_time_to_ms(value) -> str:
    """
    Convert various human‑friendly time strings into a millisecond string.  Accepts
    numeric values (assumed milliseconds), strings with units (ms, s, m, min, h),
    or floats.  If parsing fails, the original value is returned as a string.

    Examples:
        ``_parse_time_to_ms(1) -> "1"``
        ``_parse_time_to_ms("500ms") -> "500"``
        ``_parse_time_to_ms("2s") -> "2000"``
        ``_parse_time_to_ms("1m") -> "60000"``
    """
    if isinstance(value, dict) and "value" in value:
        value = value["value"]
    if isinstance(value, (int, float)):
        return str(int(float(value)))
    if isinstance(value, str):
        s = value.strip().lower()
        if s.isdigit():
            return s
        match = re.fullmatch(r"(\d+(?:\.\d+)?)(ms|s|m|min|h)", s)
        if match:
            num_str, unit = match.groups()
            num = float(num_str)
            # Convert based on unit
            if unit == "ms":
                return str(int(num))
            elif unit == "s":
                return str(int(num * 1000))
            elif unit in ("m", "min"):
                return str(int(num * 60000))
            elif unit == "h":
                return str(int(num * 3600000))
    # Fallback – return original value converted to string
    return str(value)


class ComponentDefinition(BaseModel):
    """Pydantic model to validate and normalise component definitions."""

    comp_type: str
    name: str
    properties: dict[str, Any] = Field(default_factory=dict)
    actions: dict[str, Any] = Field(default_factory=dict)

    @field_validator("name")
    @classmethod
    def name_is_valid(cls, v: str) -> str:
        return validate_niagara_name(v, kind="component name")

    @field_validator("comp_type")
    @classmethod
    def comp_type_format(cls, v: str) -> str:
        if not isinstance(v, str) or ":" not in v:
            raise ValueError(
                f"Invalid component type '{v}'. Component types must be of the form 'palette:TypeName', "
                f"e.g., 'kitControl:Add' or 'control:NumericWritable'."
            )
        return v

    @field_validator("properties")
    @classmethod
    def properties_must_be_dict(cls, v: Any) -> dict[str, Any]:
        if v is None:
            return {}
        if not isinstance(v, dict):
            raise ValueError("The 'properties' field must be a dictionary.")
        return v

    @field_validator("actions")
    @classmethod
    def actions_must_be_dict(cls, v: Any) -> dict[str, Any]:
        if v is None:
            return {}
        if not isinstance(v, dict):
            raise ValueError("The 'actions' field must be a dictionary.")
        return v

    @model_validator(mode="after")
    def validate_enum_properties(self) -> Self:
        """Applies strict validation for EnumWritable and EnumConst components."""
        props = self.properties

        if self.comp_type == "control:EnumWritable":
            if "facets" not in props:
                raise ValueError(
                    "EnumWritable requires a 'facets' property (e.g., 'range=E:{...}')."
                )
            if "fallback" not in props or "value" not in props.get("fallback", {}):
                raise ValueError(
                    "EnumWritable requires a 'fallback' property with a 'value' key holding the default index."
                )

            fallback_val = props["fallback"]["value"]
            if "@" in str(fallback_val):
                raise ValueError(
                    f"EnumWritable fallback value must be a simple index (e.g., '3'), not a pre-formatted string ('{fallback_val}'). "
                    "Use the add_enum_writable() helper."
                )
            try:
                int(fallback_val)
            except (ValueError, TypeError) as e:
                raise ValueError(
                    f"EnumWritable fallback value must be a valid integer index, but got '{fallback_val}'."
                ) from e

        if self.comp_type == "kitControl:EnumConst":
            if "facets" not in props:
                raise ValueError(
                    "kitControl:EnumConst requires a 'facets' property (e.g., 'range=E:{...}')."
                )
            if "value" not in props:
                raise ValueError(
                    "kitControl:EnumConst requires a 'value' property holding the pre-formatted DynamicEnum string (e.g., '3@{...}')."
                )

            val = props["value"]
            if "@" not in str(val):
                raise ValueError(
                    f"kitControl:EnumConst 'value' property must be a pre-formatted DynamicEnum string containing '@' (e.g., '3@{{...}}'), but got '{val}'."
                )

        return self


class LinkDefinition(BaseModel):
    """The four names of a link between two components.

    :meth:`bog_builder.BogFolderBuilder.add_link` builds one for every link, so
    these rules apply to every link in an archive: each name is a non-empty
    string (surrounding whitespace is removed), and a slot cannot be linked to
    itself.

    The model only sees names. Whether the components exist, the slots exist on
    their types and the slot types are compatible depends on the builder's
    components, so ``add_link`` checks those next with
    :mod:`bog_builder.type_maps`.
    """

    source_name: str
    source_slot: str
    target_name: str
    target_slot: str

    @field_validator("source_name", "source_slot", "target_name", "target_slot")
    @classmethod
    def non_empty(cls, v: str, info: ValidationInfo) -> str:
        """Ensure each part of the link definition is a non‑empty string."""
        if not isinstance(v, str) or not v.strip():
            field = info.field_name or "field"
            raise ValueError(f"The '{field}' must be a non‑empty string.")
        return v.strip()

    @model_validator(mode="after")
    def no_self_link(self) -> Self:
        """Prevent linking a component to the exact same slot on itself."""
        if self.source_name == self.target_name and self.source_slot == self.target_slot:
            raise ValueError(
                f"Invalid link: source ({self.source_name}:{self.source_slot}) and target "
                f"({self.target_name}:{self.target_slot}) are identical."
            )
        return self


class ReductionBlockDefinition(BaseModel):
    """Validate inputs for reduction blocks (Average/Minimum/Maximum)."""

    block_type: str
    final_output_name: str
    input_names: list[str]

    @field_validator("block_type")
    @classmethod
    def block_type_allowed(cls, v: str) -> str:
        allowed = {"Average", "Minimum", "Maximum"}
        if v not in allowed:
            raise ValueError(
                f"Invalid reduction block type '{v}'. Must be one of {sorted(allowed)}."
            )
        return v

    @field_validator("final_output_name")
    @classmethod
    def output_name_valid(cls, v: str) -> str:
        if not isinstance(v, str) or not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", v):
            suggestion = f"Calc_{re.sub(r'[^A-Za-z0-9_]', '_', v)}"
            raise ValueError(
                f"Invalid final output name '{v}'. Names must start with a letter or underscore "
                f"and contain only letters, digits or underscores. Consider renaming it to '{suggestion}'."
            )
        return v

    @field_validator("input_names")
    @classmethod
    def inputs_must_be_nonempty(cls, v: list[str]) -> list[str]:
        if not isinstance(v, (list, tuple)) or len(v) < 2:
            raise ValueError("Input names must be a list with at least two entries.")
        for name in v:
            if not isinstance(name, str) or not name:
                raise ValueError(
                    "All input names must be non‑empty strings. Found an invalid entry."
                )
        return list(v)