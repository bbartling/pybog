"""Resolve pybog repo root and the local bogs-final working tree."""

from __future__ import annotations

import os
from pathlib import Path

# tools/wb_queue -> tools -> pybog
PYBOG = Path(__file__).resolve().parents[2]
BOGCHECK_DIR = PYBOG / "tools" / "bogcheck"

_DEFAULT_BOGS = Path.home() / "Documents" / "bogs-final"
BOGS_FINAL = Path(os.environ.get("BOGS_FINAL", str(_DEFAULT_BOGS))).expanduser().resolve()
