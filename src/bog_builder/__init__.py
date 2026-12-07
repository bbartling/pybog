"""Bog Builder package.

This package provides a :class:`BogFolderBuilder` class for constructing Niagara
`.bog` files programmatically, along with Pydantic models for validating
inputs.  To use it, simply import :class:`BogFolderBuilder` from the package:

```
from bog_builder import BogFolderBuilder

builder = BogFolderBuilder("MyFolder")
builder.add_numeric_writable("Input1", 42.0)
...
builder.save("my_logic.bog")
```
"""

from importlib.metadata import PackageNotFoundError, version

from .builder import BogFolderBuilder
from .models import (
    COMPONENT_SLOT_MAP,
    ComponentDefinition,
    LinkDefinition,
    ReductionBlockDefinition,
    _parse_time_to_ms,  # noqa: F401  (kept importable from the package root)
)

try:
    __version__ = version("pybog")
except PackageNotFoundError:  # source tree that was never installed
    __version__ = "0+unknown"

__all__ = [
    "BogFolderBuilder",
    "ComponentDefinition",
    "LinkDefinition",
    "ReductionBlockDefinition",
    "COMPONENT_SLOT_MAP",
    "__version__",
]
