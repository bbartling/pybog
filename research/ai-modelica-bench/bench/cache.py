"""Reference trajectory cache keys (benchmark wrapper sources)."""

from __future__ import annotations

import hashlib
from pathlib import Path

from config import BLOCK, PACKAGE


def reference_trajectory_cache_key(reference_root: Path, task: str) -> str:
    block = BLOCK[task]
    ref_mo = reference_root / PACKAGE / f"{block}.mo"
    digest = hashlib.sha256(ref_mo.read_bytes()).hexdigest() if ref_mo.is_file() else ""
    return f"{task}:{digest}"