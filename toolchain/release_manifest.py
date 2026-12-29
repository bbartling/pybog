"""Host-side release manifest written after an image digest is known.

The image cannot contain its own digest. This file is generated afterward
and binds the Python package, lock, revision, and image together.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

_DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")


def lock_checksum(lock_path: Path) -> str:
    return hashlib.sha256(lock_path.read_bytes()).hexdigest()


def build_manifest(
    lock: dict,
    *,
    revision: str,
    digest: str,
    package_version: str,
    lock_sha256: str,
) -> dict:
    if not _DIGEST.fullmatch(digest):
        raise ValueError("image digest must be sha256:<64 hex characters>")
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("revision must be a full git commit")
    return {
        "schema": "pybog-release-manifest/1",
        "package_version": package_version,
        "toolchain_version": lock["toolchain_version"],
        "revision": revision,
        "image": lock["image"],
        "image_digest": digest,
        "platform": lock["platform"],
        "lock_sha256": lock_sha256,
        "profiles": sorted(lock["profiles"]),
    }


def verify_manifest(manifest: dict, lock: dict, lock_sha256: str, expected_digest: str) -> None:
    expected = build_manifest(
        lock,
        revision=manifest.get("revision", ""),
        digest=expected_digest,
        package_version=manifest.get("package_version", ""),
        lock_sha256=lock_sha256,
    )
    for key, value in expected.items():
        if manifest.get(key) != value:
            raise ValueError(f"release manifest {key} does not match the lock")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--lock", type=Path, required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--digest", required=True)
    parser.add_argument("--package-version", default="0.3.1")
    parser.add_argument("-o", "--output", type=Path, required=True)
    args = parser.parse_args()
    lock = json.loads(args.lock.read_text(encoding="utf-8"))
    manifest = build_manifest(
        lock,
        revision=args.revision,
        digest=args.digest,
        package_version=args.package_version,
        lock_sha256=lock_checksum(args.lock),
    )
    args.output.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
