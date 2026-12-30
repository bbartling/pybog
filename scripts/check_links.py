#!/usr/bin/env python3
"""Find broken relative links in Markdown (README, docs site sources, AGENTS)."""
from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
DEFAULT = ["README.md", "AGENTS.md", "CHANGELOG.md", "CONTRIBUTING.md"]
LINK = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
FENCE = re.compile(r"^(```|~~~)")


def is_excluded(path: Path) -> bool:
    rel = path.relative_to(DOCS).as_posix()
    return rel.startswith(("vendor/", "_site/", "kitcontrol/blocks/"))


def targets(path: Path):
    in_fence = False
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if FENCE.match(line.strip()):
            in_fence = not in_fence
        if in_fence:
            continue
        for m in LINK.finditer(re.sub(r"`[^`]*`", "", line)):
            yield n, m.group(1)


def exists(base: Path, link: str) -> bool:
    cand = (base / link).resolve()
    if cand.exists():
        return True
    if cand.suffix == ".html" and cand.with_suffix(".md").exists():
        return True
    return (cand / "index.md").exists()


def main(argv: list[str]) -> int:
    files = [Path(a).resolve() for a in argv] or (
        [ROOT / f for f in DEFAULT if (ROOT / f).is_file()]
        + [f for f in sorted(DOCS.rglob("*.md")) if not is_excluded(f)]
    )
    bad = 0
    total = 0
    for f in files:
        for n, link in targets(f):
            if re.match(r"^(https?:|mailto:|#|\{\{)", link):
                continue
            total += 1
            rel = unquote(link.split("#")[0].split("?")[0])
            if rel and not exists(f.parent, rel):
                bad += 1
                print(f"{f.relative_to(ROOT)}:{n}: broken -> {link}")
    print(f"checked {total} links in {len(files)} files: {bad} broken")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))