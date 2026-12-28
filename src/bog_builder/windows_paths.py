"""Windows path text mapped to the Linux paths used inside the toolchain image.

These helpers are string rules. They are not a Windows runtime test.
"""

from __future__ import annotations


def normalize_windows_path(path: str) -> str:
    text = path.strip().replace("\\", "/")
    while "//" in text and not text.startswith("//"):
        text = text.replace("//", "/")
    return text


def container_path(path: str, project: str, mount: str = "/work") -> str:
    """Map a Windows or POSIX path under project to a container path."""
    normalized = normalize_windows_path(path)
    root = normalize_windows_path(project).rstrip("/")
    if ".." in normalized.split("/"):
        raise ValueError(f"{path} leaves the project directory")
    if normalized.lower() == root.lower():
        return mount
    prefix = root + "/"
    if not normalized.lower().startswith(prefix.lower()):
        raise ValueError(f"{path} is outside the project directory {project}")
    relative = normalized[len(root) :].lstrip("/")
    return mount if not relative else f"{mount}/{relative}"
