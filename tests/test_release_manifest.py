"""Release metadata is generated after the image digest exists."""

import json
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = spec_from_file_location("release_manifest", ROOT / "toolchain" / "release_manifest.py")
release_manifest = module_from_spec(SPEC)
SPEC.loader.exec_module(release_manifest)
LOCK = json.loads((ROOT / "toolchain" / "lock.json").read_text(encoding="utf-8"))


def test_missing_digest_cannot_publish_manifest():
    with pytest.raises(ValueError, match="digest"):
        release_manifest.build_manifest(
            LOCK,
            revision="a" * 40,
            digest="",
            package_version="0.3.1",
            lock_sha256=release_manifest.lock_checksum(ROOT / "toolchain" / "lock.json"),
        )


def test_manifest_binds_lock_revision_and_digest():
    digest = "sha256:" + ("b" * 64)
    manifest = release_manifest.build_manifest(
        LOCK,
        revision="c" * 40,
        digest=digest,
        package_version="0.3.1",
        lock_sha256=release_manifest.lock_checksum(ROOT / "toolchain" / "lock.json"),
    )
    checksum = release_manifest.lock_checksum(ROOT / "toolchain" / "lock.json")
    release_manifest.verify_manifest(manifest, LOCK, checksum, digest)
    manifest["image_digest"] = "sha256:" + ("d" * 64)
    with pytest.raises(ValueError, match="image_digest"):
        release_manifest.verify_manifest(manifest, LOCK, checksum, digest)
