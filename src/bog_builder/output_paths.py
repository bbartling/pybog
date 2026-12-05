"""Shared helpers for example/playground output directories."""

from __future__ import annotations

import os
from pathlib import Path

_ENV_VAR = "PYBOG_OUTPUT_DIR"
_DEFAULT = "examples"


def default_output_dir() -> str:
    """Directory for generated ``.bog`` files (``PYBOG_OUTPUT_DIR`` or ``examples``)."""
    return os.environ.get(_ENV_VAR, _DEFAULT)


def add_output_dir_argument(parser) -> None:
    """Register ``-o`` / ``--output_dir`` on an :class:`argparse.ArgumentParser`."""
    parser.add_argument(
        "-o",
        "--output_dir",
        default=default_output_dir(),
        help=f"Output directory for .bog files (env: {_ENV_VAR}).",
    )


def resolve_output_path(output_dir: str, filename: str) -> Path:
    """Ensure *output_dir* exists and return the path to *filename* inside it."""
    path = Path(output_dir)
    path.mkdir(parents=True, exist_ok=True)
    return path / filename