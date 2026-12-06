#!/usr/bin/env python3
"""Worked agent example: a plain-English request, written as CDL, imported to a .bog.

Request: "Run the exhaust fan when the space is occupied and the space
temperature is high. Start it above 78 degF and stop it below 76 degF so it
does not short-cycle."

The sequence has memory (a deadband), so it is written as CDL rather than
hand-wired Python. CDL Hysteresis gives the deadband and CDL And gates it with
occupancy. Commissioning mode refuses the export when a block has a known
blocking difference between the offline result and the archive (Hysteresis
here is an approximate mapping with no blocking finding, so it is accepted);
the result still needs station validation. The importer writes a TextBlock
developer note on the sheet.
The agent appends the original request to that note.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[2] / "src"))

from bog_builder.cdl import import_cdl_json  # noqa: E402

CDL = "Buildings.Controls.OBC.CDL"

REQUEST = (
    "Request: run the exhaust fan when occupied and the space is warm "
    "(on above 78 degF, off below 76 degF)."
)

EXHAUST_FAN = {
    "name": "exhaust_fan_enable",
    "inputs": [
        {"name": "TZon", "type": "real", "default": 74.0},
        {"name": "uOcc", "type": "boolean", "default": False},
    ],
    "outputs": [{"name": "yFan", "type": "boolean"}],
    "blocks": [
        {
            "id": "hysTZon",
            "class": f"{CDL}.Reals.Hysteresis",
            "parameters": {"uLow": 76.0, "uHigh": 78.0},
        },
        {"id": "andOcc", "class": f"{CDL}.Logical.And", "parameters": {}},
    ],
    "connections": [
        {"from": "TZon", "to": "hysTZon.u"},
        {"from": "hysTZon", "to": "andOcc.u1"},
        {"from": "uOcc", "to": "andOcc.u2"},
        {"from": "andOcc", "to": "yFan"},
    ],
}


def build(output_dir: Path) -> Path:
    """Import the CDL in commissioning mode, annotate the note, and save to output_dir."""
    builder = import_cdl_json(EXHAUST_FAN, policy="commissioning")
    builder.append_text_note(REQUEST)
    out = output_dir / "exhaust_fan_enable.bog"
    out.parent.mkdir(parents=True, exist_ok=True)
    builder.save(str(out))
    return out


def main() -> None:
    print(f"wrote {build(Path.cwd())}")


if __name__ == "__main__":
    main()
