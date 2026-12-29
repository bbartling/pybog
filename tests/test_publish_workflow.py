"""publish.yml: one published GitHub Release uploads to PyPI exactly once."""

from __future__ import annotations

import re
from pathlib import Path

WORKFLOW = (
    Path(__file__).resolve().parents[1] / ".github" / "workflows" / "publish.yml"
).read_text(encoding="utf-8")


def _triggers() -> dict[str, str]:
    """Top-level keys of the ``on:`` mapping, each with its indented body."""
    block = re.search(r"^on:\n((?:[ \t]+.*\n|\n)+)", WORKFLOW, re.M)[1]
    return {m[1]: m[2] for m in re.finditer(r"^  (\w+):\n((?:    .*\n)*)", block, re.M)}


def test_release_retry_and_pull_request_triggers() -> None:
    triggers = _triggers()
    assert set(triggers) == {"release", "pull_request", "workflow_dispatch"}
    assert triggers["release"].strip() == "types: [published]"


def test_publish_job_runs_for_releases_only() -> None:
    publish = WORKFLOW[WORKFLOW.index("\n  publish:\n") :]
    assert (
        "if: github.event_name == 'release' || (github.event_name == 'workflow_dispatch' && github.ref_type == 'tag')"
        in publish
    )
    assert 'test "$GITHUB_REF_TYPE" = tag' in WORKFLOW
    assert 'gh release view "$GITHUB_REF_NAME" --json isDraft --jq .isDraft' in WORKFLOW
    assert "needs: build" in publish
    assert "pypa/gh-action-pypi-publish" in publish
    assert "name: pypi" in publish
    assert "'push'" not in WORKFLOW


def test_release_tag_is_checked_against_the_package_version() -> None:
    build = WORKFLOW[WORKFLOW.index("\n  build:\n") : WORKFLOW.index("\n  publish:\n")]
    check = build.index("Check release tag matches package version")
    assert check < build.index("python -m build")
    assert "RELEASE_TAG: ${{ github.event.release.tag_name || github.ref_name }}" in build
    assert 'os.environ["RELEASE_TAG"].removeprefix("v") != version' in build
