"""README.md: short professional overview; counts live in linked docs."""

from __future__ import annotations

import re
from pathlib import Path

from pytest import importorskip

REPO = Path(__file__).resolve().parents[1]
README = (REPO / "README.md").read_text(encoding="utf-8")


def _table(path: str) -> dict[str, int]:
    text = (REPO / path).read_text(encoding="utf-8")
    return {m[1].strip(): int(m[2]) for m in re.finditer(r"^\| ([^|]+) \| (\d+) \|$", text, re.M)}


def test_icon_comes_before_any_text() -> None:
    first = next(line for line in README.splitlines() if line.strip())
    assert first.startswith("![") and "pybog_image.png" in first


def test_flow_gif_is_present() -> None:
    assert "docs/media/pybog-flow-v5.gif" in README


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


def test_flow_gif_restores_agent_scenes_and_ends_with_closing_card() -> None:
    image = importorskip("PIL.Image")
    media = REPO / "docs/media"
    gifs = sorted(media.glob("pybog-flow*.gif"))
    assert [p.name for p in gifs] == ["pybog-flow-v5.gif"]
    for name in ("claude", "gemini", "codex", "chatgpt", "grok"):
        with image.open(media / "src/logos" / (name + ".png")) as logo:
            assert logo.mode == "RGBA"
            assert logo.getchannel("A").getbbox() is not None

    def close(pixel: tuple[int, ...], expected: tuple[int, ...]) -> bool:
        return all(abs(a - b) < 35 for a, b in zip(pixel, expected, strict=True))

    with image.open(gifs[0]) as gif:
        # Claude spark on the opening laptop screen.
        gif.seek(20)
        opening = gif.convert("RGB").crop((550, 118, 594, 162))
        assert sum(close(opening.getpixel((x, y)), (217, 119, 87))
                   for x in range(opening.width) for y in range(opening.height)) > 100

        agent_frames = []
        for i in range(gif.n_frames):
            gif.seek(i)
            if gif.info.get("duration") == 3600:
                agent_frames.append(i)
        assert len(agent_frames) == 1
        gif.seek(agent_frames[0])
        agents = gif.convert("RGB")
        assert close(agents.getpixel((73, 288)), (21, 43, 49))
        assert close(agents.getpixel((165, 265)), (49, 134, 255))

        gif.seek(gif.n_frames - 1)
        assert gif.info.get("duration", 0) >= 3000
        assert close(gif.convert("RGB").getpixel((0, 0)), (23, 45, 54))
        assert agent_frames[0] < gif.n_frames - 1
