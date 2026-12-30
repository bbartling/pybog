#!/usr/bin/env python3
"""Phase 1 markdown audit (excludes research/)."""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen

REPO = Path(__file__).resolve().parents[1]
CURRENT_VERSION = "0.4.1"
LINK_RE = re.compile(r"\[([^\]]*)\]\(([^)]+)\)")
REF_RE = re.compile(r"`(python -m [^`]+|pybog [^`]+)`")
OLD_VER_RE = re.compile(r"\b0\.[0-3]\.[0-9]+\b")
BLOAT_PHRASES = (
    "as an AI",
    "large language model",
    "Codex review",
    "AI-generated",
)

# Phase 2 style (for audit notes only)
PHASE2_STYLE_NOTE = (
    "GH Pages: plain prose, minimal bold, at most one purposeful link per table cell."
)

CLI_COMMANDS = {
    "convert",
    "doctor",
    "bootstrap",
    "check",
    "simulate",
    "build",
    "validate",
    "report",
    "generate-test-pack",
}

CLEANUP_DELETE_PREFIXES = (
    "archive/",
    "pilot/",
    "research/ai-modelica-bench/tasks/",
    "research/ai-modelica-bench/results/",
    "research/ai-modelica-bench/submissions/",
)


def md_files() -> list[Path]:
    out: list[Path] = []
    for p in REPO.rglob("*.md"):
        rel = p.relative_to(REPO).as_posix()
        if rel.startswith("research/"):
            continue
        out.append(p)
    return sorted(out)


def word_count(text: str) -> int:
    return len(re.findall(r"\S+", text))


def resolve_internal(target: str, source: Path) -> Path | None:
    target = target.split("#", 1)[0].strip()
    if not target or target.startswith("#"):
        return source
    if target.startswith("<") and target.endswith(">"):
        target = target[1:-1]
    source_rel = source.relative_to(REPO)
    if target.startswith("/"):
        cand = REPO / target.lstrip("/")
    else:
        cand = (source.parent / target).resolve()
        try:
            cand.relative_to(REPO.resolve())
        except ValueError:
            return None
    return cand


def check_url(url: str, timeout: float = 15.0) -> tuple[str, str]:
    """Return (status, detail)."""
    try:
        req = Request(url, method="HEAD", headers={"User-Agent": "pybog-doc-audit/1"})
        with urlopen(req, timeout=timeout) as resp:
            code = resp.status
        if code >= 400:
            req = Request(url, method="GET", headers={"User-Agent": "pybog-doc-audit/1"})
            with urlopen(req, timeout=timeout) as resp:
                code = resp.status
        if code >= 400:
            return "dead", f"HTTP {code}"
        return "ok", f"HTTP {code}"
    except Exception as exc:  # noqa: BLE001
        return "dead", str(exc)[:120]


def cli_help_text() -> str:
    env = {**dict(subprocess.os.environ), "PYTHONPATH": str(REPO / "src")}
    proc = subprocess.run(
        [sys.executable, "-m", "bog_builder.cli", "--help"],
        capture_output=True,
        text=True,
        env=env,
        check=True,
    )
    return proc.stdout + proc.stderr


def audit_link_clutter(text: str, file: str) -> list[tuple[str, str, str]]:
    rows: list[tuple[str, str, str]] = []
    words = max(word_count(text), 1)
    bold_count = text.count("**")
    links = len(LINK_RE.findall(text))
    bold_per_500 = bold_count / (words / 500)

    if file.startswith("docs/") and bold_per_500 >= 12:
        rows.append(
            (
                file,
                f"Heavy bold use (~{bold_count} `**` pairs, {bold_per_500:.0f} per 500 words)",
                "trim bold for GH Pages",
            )
        )
    if file.startswith("docs/") and links >= 25:
        rows.append(
            (
                file,
                f"High link density ({links} markdown links in ~{words} words)",
                "reduce inline links; link once from nav or footer",
            )
        )

    multi_link_lines = 0
    table_multi_cell = 0
    for line in text.splitlines():
        line_links = len(LINK_RE.findall(line))
        if line_links >= 4:
            multi_link_lines += 1
        if line.strip().startswith("|") and "|" in line[1:]:
            for cell in line.split("|")[1:-1]:
                if len(LINK_RE.findall(cell)) > 1:
                    table_multi_cell += 1

    if multi_link_lines:
        rows.append(
            (
                file,
                f"{multi_link_lines} line(s) with 4+ inline links (link-list clutter)",
                "collapse to prose + one link",
            )
        )
    if table_multi_cell:
        rows.append(
            (
                file,
                f"{table_multi_cell} table cell(s) with multiple links (max 1 per cell on site)",
                "fix in Phase 2",
            )
        )

    # README link bar pattern
    if file == "README.md" and text.count(" · ") >= 3 and links >= 8:
        rows.append(
            (
                file,
                "README uses dense ` · ` link bars; duplicates later GH Pages nav",
                "replace with short prose + single docs site link",
            )
        )
    return rows


def audit_cli_invocations(text: str, file: str) -> list[tuple[str, str, str]]:
    rows: list[tuple[str, str, str]] = []
    for m in REF_RE.finditer(text):
        cmd = m.group(1)
        if "pybog" not in cmd and "bog_builder.cli" not in cmd:
            continue
        # normalize to subcommand check
        if "pybog " in cmd:
            parts = cmd.replace("pybog ", "").split()
        else:
            parts = cmd.replace("python -m bog_builder.cli ", "").replace(
                "python -m bog_builder ", ""
            ).split()
        if not parts:
            continue
        sub = parts[0]
        if sub in ("--help", "-h", "--version"):
            continue
        if sub not in CLI_COMMANDS:
            rows.append(
                (
                    file,
                    f"Unknown pybog subcommand `{sub}` in backtick: `{cmd}`",
                    "fix",
                )
            )
    # common obsolete invocations
    obsolete_patterns = [
        (r"python -m bog_builder\.convert", "obsolete module path"),
        (r"pybog commissioning", "commissioning is --policy on convert, not a subcommand"),
        (r"pip install pybog==0\.4\.0", "pin to 0.4.1 or unpinned current"),
    ]
    for pat, msg in obsolete_patterns:
        if re.search(pat, text):
            rows.append((file, msg, "fix"))
    return rows


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check-external", action="store_true")
    args = parser.parse_args()

    rows: list[tuple[str, str, str]] = []
    file_words: dict[str, int] = {}
    link_cache: dict[str, tuple[str, str]] = {}

    for path in md_files():
        rel = path.relative_to(REPO).as_posix()
        text = path.read_text(encoding="utf-8", errors="replace")
        file_words[rel] = word_count(text)

        for prefix in CLEANUP_DELETE_PREFIXES:
            if rel.startswith(prefix.rstrip("/")) or rel == prefix.rstrip("/"):
                rows.append((rel, "Marked for deletion in parallel cleanup PR", "delete"))
                break

        if OLD_VER_RE.search(text) and rel not in ("CHANGELOG.md", "docs/modelica-first-checklist.md"):
            vers = sorted(set(OLD_VER_RE.findall(text)))
            if any(v != "0.4.0" or rel != "pilot/RELEASE-0.4.0.md" for v in vers):
                stale = [v for v in vers if v < CURRENT_VERSION]
                if stale and rel not in ("CHANGELOG.md",):
                    rows.append(
                        (
                            rel,
                            f"References older package versions: {', '.join(stale)} (current {CURRENT_VERSION})",
                            "fix",
                        )
                    )

        for phrase in BLOAT_PHRASES:
            if phrase.lower() in text.lower():
                rows.append((rel, f'AI-review / meta phrasing ("{phrase}")', "trim or delete"))

        if not rel.startswith("research/"):
            if "research/ai-modelica-bench" in text and "round2/REPORT.md" not in text:
                if "research/ai-modelica-bench/README.md" in text or "/results/" in text:
                    rows.append(
                        (
                            rel,
                            "Points at AI bench round 1 / landing README; site should link only round2/REPORT.md",
                            "fix",
                        )
                    )
            if "archive/" in text and rel != "archive/README.md":
                rows.append(
                    (
                        rel,
                        "References `archive/` (parallel cleanup PR removes tree)",
                        "delete ref or replace with CDL examples",
                    )
                )
            if "playgrounds/" in text and rel.startswith("docs/"):
                rows.append(
                    (
                        rel,
                        "References `playgrounds/` (cleanup may remove stale playgrounds)",
                        "verify path or point to examples/",
                    )
                )

        rows.extend(audit_cli_invocations(text, rel))
        if rel.startswith("docs/") or rel in ("README.md", "AGENTS.md", "CONTRIBUTING.md"):
            rows.extend(audit_link_clutter(text, rel))

        for _label, raw in LINK_RE.findall(text):
            url = raw.strip()
            if url.startswith("mailto:") or url.startswith("data:"):
                continue
            if url.startswith("http://") or url.startswith("https://"):
                if not args.check_external:
                    continue
                if url not in link_cache:
                    link_cache[url] = check_url(url)
                status, detail = link_cache[url]
                if status == "dead":
                    rows.append((rel, f"Dead external link {url} ({detail})", "fix or remove"))
                continue

            resolved = resolve_internal(url, path)
            if resolved is None:
                rows.append((rel, f"Internal link escapes repo: `{url}`", "fix"))
                continue
            if not resolved.exists():
                rows.append((rel, f"Broken internal link → missing `{url}`", "fix or delete"))

    # Duplication hints (same H1 title in docs/)
    titles: dict[str, list[str]] = defaultdict(list)
    for path in md_files():
        rel = path.relative_to(REPO).as_posix()
        if not rel.startswith("docs/"):
            continue
        for line in path.read_text(encoding="utf-8").splitlines()[:5]:
            if line.startswith("# "):
                titles[line[2:].strip()].append(rel)
                break
    dup_groups = {t: files for t, files in titles.items() if len(files) > 1}

    # Overlap: kitcontrol docs
    kit_docs = [
        "docs/kitcontrol-coverage.md",
        "docs/kitcontrol-components.md",
        "docs/cdl-kitcontrol-glossary.md",
        "docs/CDL_COVERAGE.md",
        "docs/approximate-65.md",
    ]
    for f in kit_docs:
        if f in file_words and file_words[f] > 1200:
            rows.append(
                (f, f"Very long ({file_words[f]} words); overlaps other kitControl tables", "merge for GH Pages")
            )

    long_pages = [(f, w) for f, w in file_words.items() if w > 800 and f.startswith("docs/")]
    for f, w in sorted(long_pages, key=lambda x: -x[1]):
        rows.append((f, f"{w} words (GH Pages target 300–500, max 800)", "split or merge"))

    if file_words.get("README.md", 0) > 900:
        rows.append(("README.md", f"{file_words['README.md']} words (target ~800)", "trim; link to site"))

    # Print markdown table
    print("| File | Problem | Recommendation |")
    print("|------|---------|----------------|")
    seen: set[tuple[str, str]] = set()
    for file, problem, rec in sorted(rows, key=lambda r: (r[0], r[1])):
        key = (file, problem)
        if key in seen:
            continue
        seen.add(key)
        problem_esc = problem.replace("|", "\\|")
        print(f"| `{file}` | {problem_esc} | **{rec}** |")

    print("\n## Duplicated titles (docs/)\n")
    if dup_groups:
        for title, files in sorted(dup_groups.items()):
            print(f"- **{title}**: {', '.join(f'`{f}`' for f in files)}")
    else:
        print("- (none in first H1)")

    print("\n## GH Pages nav merge hints\n")
    merge_plan = [
        ("Getting started", "README trim + docs/installation-and-examples.md + docs/toolchain.md (short)"),
        ("Writing CDL", "docs/making-cdl.md + docs/ai-agent-workflow.md + docs/agent-build.md"),
        ("CXF", "docs/CXF.md (post-cleanup trim)"),
        ("Build & verification", "docs/export-policy.md + docs/station-parse-check.md + docs/headless-validation.md"),
        ("kitControl reference", "docs/kitcontrol-coverage.md (generated block pages) — retire kitcontrol-components.md"),
        (
            "AI benchmark",
            "Single site page linking only to `research/ai-modelica-bench/round2/REPORT.md` "
            "(do not fork or reformat README.md / round2 copy; PR #167 owns those)",
        ),
    ]
    for nav, src in merge_plan:
        print(f"- **{nav}**: {src}")

    print(f"\n_{PHASE2_STYLE_NOTE}_")
    print(f"\n_Audit scanned {len(md_files())} markdown files outside `research/`._")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())