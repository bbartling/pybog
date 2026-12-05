"""Build every CDL example under examples/cdl_bogs/."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from bog_builder.bog_inspect import assert_valid_bog, discover_bog_files

REPO = Path(__file__).resolve().parents[2]
CDL_BOGS = REPO / "examples" / "cdl_bogs"


def test_build_cdl_bogs_script() -> None:
    script = CDL_BOGS / "build_cdl_bogs.py"
    result = subprocess.run(
        [sys.executable, str(script)],
        cwd=REPO,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr + result.stdout
    bogs = list(discover_bog_files(CDL_BOGS))
    assert len(bogs) >= 8
    for bog in bogs:
        assert_valid_bog(bog)