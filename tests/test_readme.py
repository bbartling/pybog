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
    assert "docs/media/pybog-flow.gif" in README


def test_block_counts_match_the_coverage_table() -> None:
    kinds = _table("docs/kitcontrol-coverage.md")
    exact, approximate, offline = kinds["exact"], kinds["approximate"], kinds["offline only"]
    assert kinds["total"] == exact + approximate + offline + kinds["not mapped"]
    # Short README quotes the total and points at the coverage docs for detail.
    assert str(kinds["total"]) in README
    assert "docs/kitcontrol-coverage.md" in README
    assert "docs/approximate-65.md" in README


def test_guideline_36_docs_are_linked_from_where_to_look() -> None:
    # G36 counts live in the sweep report; README stays short and links coverage.
    steps = _table("docs/g36-official-sweep.md")
    assert steps["G36 block classes"] > 0
    assert "docs/kitcontrol-coverage.md" in README


def test_linked_repository_files_exist() -> None:
    absolute = re.findall(r"https://github\.com/bbartling/pybog/blob/develop/([^)#\s]+)", README)
    relative = re.findall(r"(?<!\()(?<!\[)(?<![/\w])((?:docs|AGENTS|CONTRIBUTING|LICENSE|CHANGELOG)[^)\s#]*)", README)
    # Prefer relative markdown links used by the short README.
    rel_links = re.findall(r"\]\((?!https?://)([^)#\s]+)\)", README)
    paths = absolute + [p for p in rel_links if not p.startswith("#")]
    assert paths
    missing = [link for link in paths if not (REPO / link).is_file()]
    assert missing == []
