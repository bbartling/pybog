"""README.md: short professional overview; counts live in linked docs."""

from __future__ import annotations

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
README = (REPO / "README.md").read_text(encoding="utf-8")


def _table(path: str) -> dict[str, int]:
    text = (REPO / path).read_text(encoding="utf-8")
    return {m[1].strip(): int(m[2]) for m in re.finditer(r"^\| ([^|]+) \| (\d+) \|$", text, re.M)}


def test_icon_comes_before_any_text() -> None:
    first = next(line for line in README.splitlines() if line.strip())
    assert first.startswith("![") and "pybog_image.png" in first


def test_flow_gif_is_present() -> None:
    assert "docs/media/pybog-flow-v4.gif" in README


def test_block_counts_match_the_coverage_table() -> None:
    kinds = _table("docs/kitcontrol/index.md")
    exact = kinds["exact"]
    approximate = kinds["approximate"]
    simulation = kinds["simulation-only"]
    unsupported = kinds["unsupported"]
    total = kinds["total v14 classes"]
    assert total == exact + approximate + simulation + unsupported
    assert "bbartling.github.io/pybog" in README


def test_guideline_36_docs_are_linked_from_where_to_look() -> None:
    # G36 counts live in the sweep report; README stays short and links coverage.
    steps = _table("docs/g36-official-sweep.md")
    assert steps["G36 block classes"] > 0
    assert "documentation site" in README or "bbartling.github.io/pybog" in README


def test_linked_repository_files_exist() -> None:
    absolute = re.findall(r"https://github\.com/bbartling/pybog/blob/develop/([^)#\s]+)", README)
    missing = [link for link in absolute if not (REPO / link).is_file()]
    assert missing == []
