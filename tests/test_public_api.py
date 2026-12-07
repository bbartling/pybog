"""Package-level API: what ``import bog_builder`` promises."""

from __future__ import annotations

import re
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path

import pytest

import bog_builder
import bog_builder.cdl
from bog_builder import BogFolderBuilder
from bog_builder.bog_inspect import assert_valid_bog


def _builder() -> BogFolderBuilder:
    builder = BogFolderBuilder("Api", debug=False)
    builder.add_numeric_writable("a", default_value=1.0)
    return builder


def test_save_accepts_a_path_object(tmp_path: Path) -> None:
    out = tmp_path / "api.bog"
    _builder().save(out)
    assert_valid_bog(out)


@pytest.mark.parametrize("as_type", [str, Path])
def test_save_rejects_another_extension(tmp_path: Path, as_type) -> None:
    with pytest.raises(ValueError, match=r"must have a '\.bog' extension"):
        _builder().save(as_type(tmp_path / "api.zip"))
    assert not (tmp_path / "api.zip").exists()


def test_version_is_the_installed_distribution_version() -> None:
    assert bog_builder.__version__ == version("pybog")


@pytest.mark.parametrize("module", [bog_builder, bog_builder.cdl])
def test_every_exported_name_is_defined(module) -> None:
    missing = [name for name in module.__all__ if getattr(module, name, None) is None]
    assert missing == []


def test_analyzer_module_runs_without_a_double_import_warning() -> None:
    proc = subprocess.run(
        [sys.executable, "-W", "error::RuntimeWarning", "-m", "bog_builder.analyzer", "--help"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert "analyze" in proc.stdout


def test_changelog_leads_with_the_package_version() -> None:
    repo = Path(__file__).resolve().parents[1]
    declared = re.search(r'^version = "([^"]+)"$', (repo / "pyproject.toml").read_text(), re.M)[1]
    newest = re.search(r"^## \[([^\]]+)\]", (repo / "CHANGELOG.md").read_text(), re.M)[1]
    assert newest == declared
