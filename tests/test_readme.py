"""README.md: the counts it quotes come from the generated documents."""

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


def test_block_counts_match_the_coverage_table() -> None:
    kinds = _table("docs/kitcontrol-coverage.md")
    exact, approximate, offline = kinds["exact"], kinds["approximate"], kinds["offline only"]
    assert kinds["total"] == exact + approximate + offline + kinds["not mapped"]
    assert f"Of the {kinds['total']} elementary block classes in the CDL package" in README
    assert (
        f"{exact + approximate + offline} classes are mapped: {exact} exact, "
        f"{approximate} with a documented difference, and {offline} that only run"
    ) in README
    assert f"The other {kinds['not mapped']} are not mapped" in README


def test_guideline_36_counts_match_the_sweep_report() -> None:
    steps = _table("docs/g36-official-sweep.md")
    assert (
        f"Of {steps['G36 block classes']} sequence classes, "
        f"{steps['Flattened to CDL-JSON']} flatten to elementary blocks, "
        f"{steps['Exploratory archive saved (stock types only)']} save as a `.bog`, "
        f"and {steps['Commissioning import passes']} pass the `commissioning` policy"
    ) in README


def test_linked_repository_files_exist() -> None:
    links = re.findall(r"https://github\.com/bbartling/pybog/blob/develop/([^)#\s]+)", README)
    assert links
    assert [link for link in links if not (REPO / link).is_file()] == []
