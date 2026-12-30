"""The toolchain lock is complete and the image build reads the same pins."""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCK = json.loads((ROOT / "toolchain" / "lock.json").read_text(encoding="utf-8"))


def test_lock_pins_both_profiles():
    assert LOCK["default_profile"] == "buildings14"
    buildings14 = LOCK["profiles"]["buildings14"]["libraries"]
    standard = LOCK["profiles"]["standard231"]["libraries"]
    assert buildings14["Buildings"]["version"] == "14.0.0"
    assert buildings14["Modelica"]["version"] == "4.1.0"
    assert buildings14["Buildings"]["commit"] == "ad48324b74e9751e2e49dac5fe3c4dcb546755a2"
    assert standard["Buildings"]["version"] == "12.1.0"
    assert standard["Modelica"]["version"] == "4.0.0"
    assert LOCK["profiles"]["buildings14"]["standard_231_normative"] is False
    assert LOCK["profiles"]["standard231"]["standard_231_normative"] is True


def test_lock_checksums_are_sha256():
    digests = [
        LOCK["base_image"]["index_digest"],
        LOCK["base_image"]["linux_amd64_digest"],
        "sha256:" + LOCK["node"]["sha256"],
        "sha256:" + LOCK["modelica_json"]["npm_lockfile_sha256"],
    ]
    for profile in LOCK["profiles"].values():
        for library in profile["libraries"].values():
            digests.append("sha256:" + library["sha256"])
            assert library["url"].startswith("https://")
    for digest in digests:
        assert digest.startswith("sha256:")
        assert len(digest) == len("sha256:") + 64


def test_dockerfile_uses_locked_base_and_parser():
    dockerfile = (ROOT / "toolchain" / "Dockerfile").read_text(encoding="utf-8")
    base = LOCK["base_image"]
    assert f"{base['reference']}@{base['index_digest']}" in dockerfile
    assert LOCK["modelica_json"]["commit"] in dockerfile
    assert LOCK["node"]["version"] in dockerfile
    assert LOCK["node"]["sha256"] in dockerfile
    assert "org.opencontainers.image.revision" in dockerfile
    workflow = (ROOT / ".github" / "workflows" / "toolchain.yml").read_text(encoding="utf-8")
    assert "PYBOG_REVISION=${GITHUB_SHA}" in workflow
    assert 'docker push "${image}:sha-${GITHUB_SHA}"' in workflow
    assert ":dev" not in workflow
    # latest is a quick-start convenience, moved only by develop builds.
    assert 'if [ "${GITHUB_REF}" = "refs/heads/develop" ]' in workflow
    assert workflow.count('"${image}:latest"') == 2
    lockfile = (ROOT / "toolchain" / "modelica-json.package-lock.json").read_bytes()
    assert hashlib.sha256(lockfile).hexdigest() == LOCK["modelica_json"]["npm_lockfile_sha256"]
    packaged = json.loads((ROOT / "src" / "bog_builder" / "toolchain_lock.json").read_text(encoding="utf-8"))
    assert packaged == LOCK


def test_existing_cxf_pin_matches_toolchain_lock():
    pins = json.loads((ROOT / "tools" / "cxf" / "pins.json").read_text(encoding="utf-8"))
    assert pins["modelica_buildings"]["commit"] == LOCK["profiles"]["buildings14"]["libraries"][
        "Buildings"
    ]["commit"]
    assert LOCK["modelica_json"]["commit"].startswith(pins["modelica_json"]["commit"])
