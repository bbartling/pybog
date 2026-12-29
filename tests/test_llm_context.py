"""The LLM context bundle is CDL-first and never includes archived sequences."""

from __future__ import annotations

import importlib.util
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

_SPEC = importlib.util.spec_from_file_location(
    "generate_llm_docs", REPO / "tools" / "generate_llm_docs.py"
)
_tool = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_tool)
generate_docs, iter_example_files = _tool.generate_docs, _tool.iter_example_files


def test_bundle_skips_archive_and_includes_cdl_sources(tmp_path: Path) -> None:
    (tmp_path / "archive").mkdir()
    (tmp_path / "archive" / "old_sequence.py").write_text("x = 1\n", encoding="utf-8")
    for sub in ("elementary", "official", "importer_fixtures"):
        (tmp_path / "cdl_bogs" / "sources" / sub).mkdir(parents=True)
    (tmp_path / "cdl_bogs" / "sources" / "elementary" / "seq.json").write_text("{}", encoding="utf-8")
    (tmp_path / "cdl_bogs" / "sources" / "official" / "big.json").write_text("{}", encoding="utf-8")
    (tmp_path / "cdl_bogs" / "sources" / "importer_fixtures" / "toy.json").write_text("{}", encoding="utf-8")
    (tmp_path / "cdl_bogs" / "notes.json").write_text("{}", encoding="utf-8")
    (tmp_path / "pid_example.py").write_text("y = 2\n", encoding="utf-8")
    (tmp_path / "scratch").mkdir()
    (tmp_path / "scratch" / "not_allowlisted.py").write_text("z = 3\n", encoding="utf-8")
    names = [p.name for p in iter_example_files(tmp_path)]
    assert names == ["pid_example.py", "seq.json", "big.json"]


def test_official_sequences_are_indexed_not_inlined(tmp_path: Path) -> None:
    generate_docs(REPO / "examples", tmp_path)
    full = (tmp_path / "llms-full.txt").read_text(encoding="utf-8")
    index = (tmp_path / "llms.txt").read_text(encoding="utf-8")
    assert "\tcdl_bogs/sources/official" in index
    assert "=== OFFICIAL CDL SEQUENCES (index only) ===" in full
    assert "DIR: cdl_bogs/sources/official" not in full
    assert "importer_fixtures" not in index


def test_bundle_starts_with_the_three_paths(tmp_path: Path) -> None:
    generate_docs(REPO / "examples", tmp_path)
    for name in ("llms.txt", "llms-full.txt"):
        head = (tmp_path / name).read_text(encoding="utf-8")[:600]
        assert "Three paths" in head and "dev note" in head and "stock kitControl" in head


def test_ai_rules_teach_cdl_paths_and_dev_notes() -> None:
    rules = (REPO / "context" / "kitControlIntrol.txt").read_text(encoding="utf-8")
    workflow = (REPO / "docs" / "ai-agent-workflow.md").read_text(encoding="utf-8")
    agents = (REPO / "AGENTS.md").read_text(encoding="utf-8")
    for text in (rules, workflow):
        assert "import_cdl_json" in text
        assert "append_text_note" in text and "set_text_note" in text
        assert "stock kitControl" in text
    assert "cdl-kitcontrol-glossary.md" in workflow
    assert "simulation-only" in agents
    assert "cdl-kitcontrol-glossary.md" in agents
    assert "agent_worked_example.py" in rules and "agent_worked_example.py" in workflow


def test_worked_agent_example_builds_a_commissioning_bog(tmp_path: Path) -> None:
    import importlib.util
    import zipfile

    path = REPO / "examples" / "cdl_bogs" / "agent_worked_example.py"
    spec = importlib.util.spec_from_file_location("agent_worked_example", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    out = module.build(tmp_path)
    with zipfile.ZipFile(out) as archive:
        xml = archive.read(archive.namelist()[0]).decode("utf-8")
    assert 'n="DevNote"' in xml and "b:WsTextBlock" in xml
    assert "Request: run the exhaust fan" in xml.replace("&#xa;", " ")


def test_committed_context_matches_generator(tmp_path: Path) -> None:
    generate_docs(REPO / "examples", tmp_path)
    for name in ("llms.txt", "llms-full.txt"):
        expected = (tmp_path / name).read_text(encoding="utf-8")
        committed = (REPO / "context" / name).read_text(encoding="utf-8")
        assert committed.replace("\r\n", "\n") == expected.replace("\r\n", "\n"), (
            f"context/{name} is stale; run python tools/generate_llm_docs.py"
        )


def test_archived_sequences_are_not_ai_context() -> None:
    archived = {p.stem for p in (REPO / "archive").rglob("*.py")}
    assert archived
    index = (REPO / "context" / "llms.txt").read_text(encoding="utf-8")
    full = (REPO / "context" / "llms-full.txt").read_text(encoding="utf-8")
    for stem in archived:
        assert f"{stem}.py" not in index
        assert f"=== FILE: {stem}.py ===" not in full