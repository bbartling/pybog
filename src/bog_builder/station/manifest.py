"""Station I/O mapping for replaying a reference trajectory on a live bench."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_station_manifest(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: manifest must be a JSON object")
    parent = data.get("parent")
    if not isinstance(parent, str) or not parent.startswith("/"):
        raise ValueError(f"{path}: parent must be an absolute slot path such as /Config/PyBogBench")
    inputs = data.get("inputs")
    outputs = data.get("outputs")
    if not isinstance(inputs, dict) or not inputs:
        raise ValueError(f"{path}: inputs must be a non-empty object (trace column -> slot)")
    if not isinstance(outputs, dict) or not outputs:
        raise ValueError(f"{path}: outputs must be a non-empty object (trace column -> slot)")
    for mapping in (inputs, outputs):
        for key, slot in mapping.items():
            if not isinstance(key, str) or not isinstance(slot, str) or not slot:
                raise ValueError(f"{path}: invalid mapping {key!r} -> {slot!r}")
    data["parent"] = parent.rstrip("/") or "/"
    data.setdefault("settle_seconds", 1.0)
    data.setdefault("folder_name", None)
    return data


def station_path(manifest: dict[str, Any], slot: str) -> str:
    parent = manifest["parent"].rstrip("/")
    folder = manifest.get("folder_name")
    slot = slot.lstrip("/")
    if folder:
        return f"{parent}/{folder}/{slot}"
    return f"{parent}/{slot}"