"""Build every CDL example under examples/cdl_bogs/."""

from __future__ import annotations

import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from bog_builder.bog_inspect import assert_valid_bog, read_bog_xml
from validation.validation_note import pin_labels

REPO = Path(__file__).resolve().parents[2]
CDL_BOGS = REPO / "examples" / "cdl_bogs"

STOCK_MODULE_PREFIXES = frozenset(
    {"b", "baja", "control", "conv", "converters", "kitControl", "sch", "schedule"}
)


def _module_prefixes(xml_bytes: bytes) -> set[str]:
    root = ET.fromstring(xml_bytes)
    found: set[str] = set()
    for el in root.iter("p"):
        type_name = el.attrib.get("t")
        if type_name and ":" in type_name:
            found.add(type_name.split(":", 1)[0])
        module = el.attrib.get("m")
        if module and "=" in module:
            left, right = module.split("=", 1)
            found.add(left)
            found.add(right)
    return found


def test_build_cdl_bogs_script() -> None:
    script = CDL_BOGS / "build_cdl_bogs.py"
    result = subprocess.run(
        [sys.executable, str(script)],
        cwd=REPO,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr + result.stdout
    bogs = sorted(CDL_BOGS.rglob("*.bog"))
    assert len(bogs) >= 45
    for bog in bogs:
        assert_valid_bog(bog)
        xml = read_bog_xml(bog)
        text = xml.decode("utf-8")
        assert "cdlSim" not in text, bog
        unexpected = _module_prefixes(xml) - STOCK_MODULE_PREFIXES
        assert not unexpected, f"{bog} uses non-stock modules: {unexpected}"
        assert 't="control:StringWritable"' not in text, bog
        assert 't="b:WsTextBlock"' in text, bog
        assert "Validation (cross-engine)" in text, bog
        assert "Validation (cross-engine)" in text, bog
        assert "PyBog:" in text, bog
        _, obc_label = pin_labels()
        assert f"obc ({obc_label}):" in text, bog
        assert "OCE (v0.7.0 75386ae):" in text, bog