"""The LLM context bundle is CDL-first and never includes archived sequences."""

from __future__ import annotations

from pathlib import Path

from bog_builder.generate_llm_docs import generate_docs, iter_example_files

REPO = Path(__file__).resolve().parents[1]


def test_bundle_skips_archive_and_includes_cdl_sources(tmp_path: Path) -> None:
    (tmp_path / "archive").mkdir()
    (tmp_path / "archive" / "old_sequence.py").write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "cdl_bogs" / "sources").mkdir(parents=True)
    (tmp_path / "cdl_bogs" / "sources" / "seq.json").write_text("{}", encoding="utf-8")
    (tmp_path / "cdl_bogs" / "notes.json").write_text("{}", encoding="utf-8")
    (tmp_path / "pid_example.py").write_text("y = 2\n", encoding="utf-8")
    names = [p.name for p in iter_example_files(tmp_path)]
    assert names == ["pid_example.py", "seq.json"]


def test_committed_context_matches_generator(tmp_path: Path) -> None:
    generate_docs(REPO / "examples", tmp_path)
    for name in ("llms.txt", "llms-full.txt"):
        expected = (tmp_path / name).read_text(encoding="utf-8")
        committed = (REPO / "context" / name).read_text(encoding="utf-8")
        assert committed.replace("\r\n", "\n") == expected.replace("\r\n", "\n"), (
            f"context/{name} is stale; run python src/bog_builder/generate_llm_docs.py"
        )


def test_archived_sequences_are_not_ai_context() -> None:
    archived = {p.stem for p in (REPO / "archive").rglob("*.py")}
    assert archived
    index = (REPO / "context" / "llms.txt").read_text(encoding="utf-8")
    full = (REPO / "context" / "llms-full.txt").read_text(encoding="utf-8")
    for stem in archived:
        assert f"{stem}.py" not in index
        assert f"=== FILE: {stem}.py ===" not in full