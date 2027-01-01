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
    image_stat = importorskip("PIL.ImageStat")
    media = REPO / "docs/media"
    gifs = sorted(media.glob("pybog-flow*.gif"))
    assert [p.name for p in gifs] == ["pybog-flow-v5.gif"]

    def difference(a: object, b: object) -> float:
        diff = importorskip("PIL.ImageChops").difference(a, b)
        mean = image_stat.Stat(diff).mean
        return sum(mean) / len(mean)

    def contains(frame: object, asset: str, area: tuple[int, int, int, int]) -> bool:
        crop = frame.crop(area)
        # Compare against the source logo composited at the same size and position.
        with image.open(media / "src/logos" / (asset + ".png")) as logo:
            logo = logo.convert("RGBA")
            scale = min(crop.width / logo.width, crop.height / logo.height)
            logo = logo.resize(
                (round(logo.width * scale), round(logo.height * scale)),
                image.Resampling.LANCZOS,
            )
        expected = image.new("RGB", logo.size, (255, 255, 255))
        expected.paste(logo, (0, 0), logo)
        cx = (crop.width - logo.width) // 2
        cy = (crop.height - logo.height) // 2
        actual = crop.crop((cx, cy, cx + logo.width, cy + logo.height))
        return difference(actual, expected) < 30

    with image.open(media / "src/claude-runs-pybog.webp") as source:
        claude = []
        for i in range(source.n_frames):
            source.seek(i)
            claude.append(source.convert("RGB"))
    assert len(claude) == 53

    with image.open(gifs[0]) as gif:
        frames = {}
        agent_frames = []
        claude_matches = 0
        for i in range(gif.n_frames):
            gif.seek(i)
            frame = gif.convert("RGB")
            if i in (20, 49):
                frames[i] = frame
            if (
                50 <= i < 103
                and difference(frame.resize((96, 54)), claude[i - 50].resize((96, 54))) < 8
            ):
                claude_matches += 1
                frames[102] = frame
            if gif.info.get("duration") == 3600:
                agent_frames.append(i)
                frames[i] = frame
        last = gif.n_frames - 1
        gif.seek(last)
        final = gif.convert("RGB")
        final_duration = gif.info.get("duration", 0)

    assert contains(frames[20], "claude", (554, 122, 590, 158))
    assert contains(frames[49], "claude", (500, 23, 536, 59))
    assert claude_matches == 53
    assert contains(frames[102], "claude", (82, 413, 111, 442))

    assert len(agent_frames) == 1
    index = agent_frames[0]
    assert 102 < index < last
    agents = frames[index]
    for name, area in [
        ("gemini", (125, 222, 210, 306)),
        ("codex", (341, 230, 409, 298)),
        ("chatgpt", (542, 219, 633, 309)),
        ("grok", (755, 224, 840, 300)),
    ]:
        assert contains(agents, name, area), name

    assert final_duration >= 3000
    assert all(abs(a - b) < 12 for a, b in zip(final.getpixel((0, 0)), (23, 45, 54), strict=True))
    # The closing card shows the company name, a gold underline and the tagline.
    title = final.crop((85, 195, 780, 245)).convert("L")
    assert sum(title.histogram()[220:]) > 3000
    underline = final.getpixel((480, 303))
    assert all(abs(a - b) < 35 for a, b in zip(underline, (255, 202, 75), strict=True))
    tagline = final.crop((140, 335, 820, 375))
    teal = sum(
        1
        for y in range(tagline.height)
        for x in range(tagline.width)
        if tagline.getpixel((x, y))[1] > 150 and tagline.getpixel((x, y))[0] < 200
    )
    assert teal > 1000
