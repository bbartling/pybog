"""Golden XML snapshots for every script under ``examples/``."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from bog_builder.bog_inspect import (
    assert_valid_bog,
    discover_bog_files,
    normalize_bog_xml,
    read_bog_xml,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
EXAMPLES_DIR = REPO_ROOT / "examples"
GOLDEN_DIR = REPO_ROOT / "tests" / "golden" / "examples"


def _example_scripts() -> list[Path]:
    return sorted(EXAMPLES_DIR.glob("*.py"))


def _golden_name(script: Path, bog_file: Path) -> str:
    return f"{script.stem}__{bog_file.stem}.xml"


@pytest.fixture(scope="session")
def built_examples(tmp_path_factory) -> dict[str, list[Path]]:
    """Run each example once and map script stem -> generated .bog paths."""
    out_root = tmp_path_factory.mktemp("example_bogs")
    produced: dict[str, list[Path]] = {}
    for script in _example_scripts():
        before = set(discover_bog_files(out_root))
        result = subprocess.run(
            [sys.executable, str(script), "-o", str(out_root)],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, (
            f"{script.name} failed:\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
        )
        after = set(discover_bog_files(out_root))
        new_files = sorted(after - before, key=lambda p: p.name)
        assert new_files, f"{script.name} did not create a .bog in {out_root}"
        produced[script.stem] = new_files
    return produced


@pytest.mark.parametrize("script", _example_scripts(), ids=lambda p: p.stem)
def test_example_bog_matches_golden(script: Path, built_examples, tmp_path: Path) -> None:
    bog_paths = built_examples[script.stem]
    for bog_path in bog_paths:
        assert_valid_bog(bog_path)
        xml_norm = normalize_bog_xml(read_bog_xml(bog_path))
        golden_path = GOLDEN_DIR / _golden_name(script, bog_path)
        if os.environ.get("PYBOG_UPDATE_GOLDEN") == "1":
            golden_path.parent.mkdir(parents=True, exist_ok=True)
            golden_path.write_text(xml_norm, encoding="utf-8")
        assert golden_path.exists(), (
            f"Missing golden file {golden_path}. "
            "Re-run with PYBOG_UPDATE_GOLDEN=1 to create it."
        )
        expected = golden_path.read_text(encoding="utf-8")
        assert xml_norm == expected, f"Golden mismatch for {bog_path.name}"