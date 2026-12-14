"""Fail when several .bog files share Niagara h: handles (AD link remapping).

Paste into one station folder with colliding handles → Application Director
SEVERE: type mismatches / Source slot does not exist. BogCheck still PASSes
because each archive is decoded alone.
"""

from __future__ import annotations

import zipfile
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path


def _handles_in_bog(path: Path) -> set[str]:
    with zipfile.ZipFile(path) as zf:
        root = ET.fromstring(zf.read("file.xml"))
    out: set[str] = set()

    def walk(el: ET.Element) -> None:
        if el.tag == "p" and "t" in el.attrib and el.attrib["t"] not in (
            "b:Link",
            "b:ConversionLink",
        ):
            h = el.attrib.get("h")
            if h:
                out.add(h)
        for child in el:
            walk(child)

    walk(root)
    return out


def audit_handle_collisions(
    targets: list[Path],
    *,
    label: str = "handle audit",
) -> list[str]:
    """Return human-readable clash lines (empty = ok).

    ``targets`` may be .bog files and/or directories (every ``*.bog`` inside).
    """
    ownership: dict[str, list[str]] = defaultdict(list)
    for target in targets:
        bogs: list[Path]
        if target.is_dir():
            bogs = sorted(target.glob("*.bog"))
        elif target.suffix.lower() == ".bog" and target.is_file():
            bogs = [target]
        else:
            continue
        for bog in bogs:
            # Duplicate "committed" copies intentionally share handles with the live rebuild.
            if "committed" in bog.stem.lower():
                continue
            for h in _handles_in_bog(bog):
                ownership[h].append(str(bog))
    clashes: list[str] = []
    for h, files in sorted(ownership.items(), key=lambda kv: int(kv[0], 16) if all(c in "0123456789abcdef" for c in kv[0].lower()) else kv[0]):
        uniq = sorted(set(files))
        if len(uniq) > 1:
            clashes.append(f"h:{h} reused by {len(uniq)} archives: " + "; ".join(Path(f).name for f in uniq))
    if clashes:
        print(f"{label}: FAIL — {len(clashes)} colliding handle(s) (paste into one folder will break AD)")
        for line in clashes[:40]:
            print(" ", line)
        if len(clashes) > 40:
            print(f"  ... and {len(clashes) - 40} more")
    else:
        n = sum(1 for t in targets for _ in (t.glob("*.bog") if t.is_dir() else [t] if t.suffix.lower()=='.bog' else []))
        print(f"{label}: OK — no shared h: handles across {n} archive(s)")
    return clashes
