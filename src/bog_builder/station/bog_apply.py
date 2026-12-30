"""Apply a pybog-generated ``.bog`` subtree to a live station folder via BOX."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from collections.abc import Callable
from pathlib import Path
from typing import Any

from ..bog_inspect import read_bog_xml
from .client import Box, BoxError

LINK_TYPES = frozenset({"b:Link", "b:ConversionLink"})


def _escape_name(name: str) -> str:
    out: list[str] = []
    for index, char in enumerate(name):
        if char.isascii() and (char.isalpha() or char == "_" or (char.isdigit() and index > 0)):
            out.append(char)
        else:
            code = ord(char)
            out.append(f"${code:02x}" if code < 0x100 else f"$u{code:04x}")
    return "".join(out)


def _element_to_bson(element: ET.Element, path: str) -> dict[str, Any]:
    bson: dict[str, Any] = {"nm": "p"}
    if "n" in element.attrib:
        bson["n"] = _escape_name(element.attrib["n"])
    for key in ("t", "v", "f", "x", "c"):
        if key in element.attrib:
            bson[key] = element.attrib[key]
    if "h" in element.attrib:
        bson["h"] = element.attrib["h"]
    kids: list[dict[str, Any]] = []
    for child in element:
        if child.tag != "p":
            continue
        child_type = child.attrib.get("t")
        if child_type in LINK_TYPES:
            continue
        kids.append(_element_to_bson(child, f"{path}/{child.attrib.get('n', '')}"))
    if kids:
        bson["s"] = kids
    return bson


def _collect_links(element: ET.Element, path: str, links: list[tuple[str, dict[str, str]]]) -> None:
    for child in element:
        if child.tag != "p":
            continue
        child_name = child.attrib.get("n", "")
        child_path = f"{path}/{_escape_name(child_name)}"
        if child.attrib.get("t") in LINK_TYPES:
            fields = {slot.attrib["n"]: slot.attrib.get("v", "") for slot in child if slot.tag == "p"}
            links.append((child_path.rsplit("/", 1)[0], fields))
            continue
        if "h" in child.attrib:
            _collect_links(child, child_path, links)


def _src_path(source: str, by_handle: dict[str, str]) -> str | None:
    if source.startswith("h:"):
        return by_handle.get(source[2:])
    for prefix in ("station:|slot:/", "slot:/"):
        if source.startswith(prefix):
            return "/" + source[len(prefix) :]
    return None


def apply_bog_archive(
    box: Box,
    archive: Path,
    parent: str,
    *,
    replace: bool = True,
    log: Callable[[str], None] | None = None,
) -> list[str]:
    """Insert the generated archive's root children under ``parent`` on the station.

    Returns absolute slot paths of each top-level component added (for cleanup).
    """
    emit = log or (lambda _message: None)
    root = ET.fromstring(read_bog_xml(archive))
    parent = "/" + parent.strip("/")
    base = "" if parent == "/" else parent
    by_handle: dict[str, str] = {}
    links: list[tuple[str, dict[str, str]]] = []

    def register_handles(element: ET.Element, path: str) -> None:
        handle = element.attrib.get("h")
        if handle:
            by_handle[handle] = path
        for child in element:
            if child.tag == "p" and "t" in child.attrib and child.attrib["t"] not in LINK_TYPES:
                name = child.attrib.get("n")
                if name:
                    register_handles(child, f"{path}/{_escape_name(name)}")

    for top in root:
        if top.tag != "p" or "t" not in top.attrib:
            continue
        name = top.attrib.get("n")
        if not name:
            continue
        top_path = base + "/" + _escape_name(name)
        register_handles(top, top_path)
        _collect_links(top, top_path, links)

    tops: list[tuple[str, dict[str, Any]]] = []
    for top in root:
        if top.tag != "p" or "t" not in top.attrib:
            continue
        name = top.attrib.get("n")
        if not name:
            continue
        tops.append((_escape_name(name), _element_to_bson(top, base + "/" + _escape_name(name))))

    made = ""
    for segment in [part for part in parent.split("/") if part]:
        candidate = f"{made}/{segment}" if made else f"/{segment}"
        if not box.exists(candidate):
            box.add(made or "/", segment, {"nm": "p", "t": "baja:Folder"})
            emit(f"added folder {candidate}")
        made = candidate

    parent_handle = box.handle(parent)
    for name, bson in tops:
        target = f"{base}/{name}"
        if box.exists(target):
            if not replace:
                raise BoxError(f"{target} already exists (use replace=True)")
            box.sync({"nm": "v", "h": parent_handle, "n": name})
            emit(f"removed {target}")
        payload = dict(bson)
        payload.pop("n", None)
        box.sync({"nm": "a", "h": parent_handle, "n": name, "b": payload})
        emit(f"added {target} [{payload.get('t')}]")

    ops: list[dict[str, Any]] = []
    handle_cache: dict[str, str] = {}
    for target_path, fields in links:
        source = fields.get("sourceOrd") or ""
        source_path = _src_path(source, by_handle)
        if not source_path:
            emit(f"skipped link with external source {source} -> {target_path}")
            continue
        for path in (source_path, target_path):
            if path not in handle_cache:
                handle_cache[path] = box.handle(path)
        link_slots = [{"nm": "p", "n": "sourceOrd", "v": f"h:{handle_cache[source_path]}"}]
        link_slots.extend(
            {"nm": "p", "n": key, "v": value}
            for key, value in fields.items()
            if key != "sourceOrd" and value not in (None, "")
        )
        ops.append(
            {
                "nm": "a",
                "h": handle_cache[target_path],
                "n": "Link?",
                "b": {"nm": "p", "t": "baja:Link", "s": link_slots},
            }
        )
    if ops:
        box.sync(*ops)
    emit(f"applied {len(tops)} top component(s), {len(ops)} link(s)")
    return [f"{base}/{name}" for name, _ in tops]