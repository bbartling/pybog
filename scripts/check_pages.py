#!/usr/bin/env python3
"""PyBog docs site guardrails (word budgets and nav)."""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
BASEURL = "/pybog"
SECTIONS = [
    "Getting started",
    "Writing CDL with an agent",
    "CXF input",
    "Build & verification",
    "Toolchain",
    "kitControl block reference",
    "AI benchmark",
    "Changelog",
]
HIDDEN_OK = {"index.md"}
DEFAULT_BUDGET = 800
BUDGETS = {
    "kitcontrol/index.md": 1200,
    "kitcontrol/unsupported.md": 900,
    "changelog.md": 200,
}
TOTAL_BUDGET = 10000


def front_matter(text: str) -> tuple[dict, str]:
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end < 0:
        return {}, text
    meta = {}
    for line in text[3:end].splitlines():
        m = re.match(r"^([A-Za-z_]+):\s*(.*?)\s*$", line)
        if m:
            meta[m.group(1)] = m.group(2).strip("\"'")
    return meta, text[end + 4 :]


def excludes() -> list[str]:
    out, on = [], False
    for line in (DOCS / "_config.yml").read_text(encoding="utf-8").splitlines():
        if line.strip() == "exclude:":
            on = True
        elif on and line.startswith("  - "):
            out.append(line[4:].strip())
        elif on and line.strip() and not line.startswith(" "):
            on = False
    return out


def is_excluded(rel: str, patterns: list[str]) -> bool:
    import fnmatch

    return any(rel == p or fnmatch.fnmatchcase(rel, p) for p in patterns)


def prose_words(body: str) -> int:
    body = re.sub(r"```.*?```", " ", body, flags=re.S)
    text = "\n".join(ln for ln in body.splitlines() if not ln.lstrip().startswith("|"))
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"`[^`]*`", " ", text)
    return len(re.findall(r"[A-Za-z][A-Za-z'-]*", text))


def published_pages() -> dict[str, dict]:
    pats = excludes()
    pages = {}
    for path in sorted(DOCS.rglob("*.md")):
        rel = path.relative_to(DOCS).as_posix()
        if rel.startswith(("vendor/", "_site/")) or is_excluded(rel, pats):
            continue
        if rel.startswith("kitcontrol/blocks/"):
            continue
        meta, body = front_matter(path.read_text(encoding="utf-8"))
        pages[rel] = {"meta": meta, "words": prose_words(body)}
    return pages


def main() -> int:
    errors: list[str] = []
    pages = published_pages()
    tops = []
    for rel, p in pages.items():
        m = p["meta"]
        hidden = m.get("nav_exclude", "").lower() == "true"
        if hidden and rel not in HIDDEN_OK and not rel.startswith("kitcontrol/blocks/"):
            if not m.get("parent"):
                errors.append(f"{rel}: nav_exclude only allowed for home or block detail pages")
        if not hidden and not m.get("parent"):
            title = m.get("title", "")
            if title:
                tops.append((float(m.get("nav_order", "999")), title))
    got = [t for _, t in sorted(tops)]
    if got != SECTIONS:
        errors.append(f"top nav is {got}, expected {SECTIONS}")
    total = 0
    for rel, p in pages.items():
        budget = BUDGETS.get(rel, DEFAULT_BUDGET)
        total += p["words"]
        if p["words"] > budget:
            errors.append(f"{rel}: {p['words']} words > budget {budget}")
    if total > TOTAL_BUDGET:
        errors.append(f"site total {total} words > {TOTAL_BUDGET}")
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"docs check passed: {len(pages)} pages, {total} prose words")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())