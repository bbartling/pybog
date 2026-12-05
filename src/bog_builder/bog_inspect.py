"""Read and validate Niagara ``.bog`` / ``.dist`` archives."""

from __future__ import annotations

import xml.etree.ElementTree as ET
import zipfile
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from .type_maps import COMPONENT_SLOT_MAP


@dataclass(frozen=True)
class BogLinkRecord:
    source_handle: str
    source_slot: str
    target_name: str
    target_slot: str
    link_type: str


def read_bog_xml(archive_path: str | Path) -> bytes:
    """Return raw ``file.xml`` bytes from a ``.bog`` or ``.dist`` zip archive."""
    path = Path(archive_path)
    with zipfile.ZipFile(path, "r") as zf:
        return zf.read("file.xml")


def normalize_bog_xml(xml_bytes: bytes) -> str:
    """Canonical XML text for golden-file comparisons."""
    root = ET.fromstring(xml_bytes)
    return ET.tostring(root, encoding="unicode")


def _iter_components(element: ET.Element, handle_to_name: dict[str, str]) -> None:
    handle = element.attrib.get("h")
    name = element.attrib.get("n")
    if handle and name:
        handle_to_name[handle] = name
    for child in element:
        if child.tag == "p" and "t" in child.attrib:
            _iter_components(child, handle_to_name)


def extract_links(root: ET.Element) -> list[BogLinkRecord]:
    """Collect data links declared on components."""
    links: list[BogLinkRecord] = []

    def walk(element: ET.Element, current_name: str | None) -> None:
        name = element.attrib.get("n", current_name)
        for child in element:
            if child.tag == "p" and child.attrib.get("t") == "b:Link":
                source_ord = _slot_text(child, "sourceOrd") or ""
                handle = source_ord.split(":")[-1] if ":" in source_ord else source_ord
                links.append(
                    BogLinkRecord(
                        source_handle=handle,
                        source_slot=_slot_text(child, "sourceSlotName") or "",
                        target_name=name or "",
                        target_slot=_slot_text(child, "targetSlotName") or "",
                        link_type="b:Link",
                    )
                )
            elif child.tag == "p" and "t" in child.attrib:
                walk(child, child.attrib.get("n", name))

    walk(root, None)
    return links


def _slot_text(link_el: ET.Element, slot_name: str) -> str | None:
    for child in link_el:
        if child.attrib.get("n") == slot_name:
            return child.attrib.get("v")
    return None


def validate_bog_archive(archive_path: str | Path) -> list[str]:
    """Parse the archive and return a list of validation errors (empty if valid)."""
    errors: list[str] = []
    try:
        xml_bytes = read_bog_xml(archive_path)
    except (OSError, zipfile.BadZipFile, KeyError) as exc:
        return [f"Could not read archive: {exc}"]

    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as exc:
        return [f"Invalid XML: {exc}"]

    handle_to_name: dict[str, str] = {}
    _iter_components(root, handle_to_name)

    name_to_type: dict[str, str] = {}

    def collect_types(element: ET.Element, comp_name: str | None) -> None:
        name = element.attrib.get("n", comp_name)
        comp_type = element.attrib.get("t")
        if comp_type and name:
            name_to_type[name] = comp_type
        for child in element:
            if child.tag == "p" and "t" in child.attrib:
                collect_types(child, child.attrib.get("n", name))

    collect_types(root, None)

    writable_priority_slots = {"in10", "in16"}

    for link in extract_links(root):
        if link.source_handle and link.source_handle not in handle_to_name:
            errors.append(f"Link references unknown handle h:{link.source_handle}")
            continue
        if not link.target_name or not link.target_slot:
            continue
        if link.target_slot in writable_priority_slots:
            continue
        comp_type = name_to_type.get(link.target_name)
        if not comp_type or comp_type not in COMPONENT_SLOT_MAP:
            continue
        allowed = set(COMPONENT_SLOT_MAP[comp_type].get("inputs", []))
        allowed.update(COMPONENT_SLOT_MAP[comp_type].get("outputs", []))
        if link.target_slot not in allowed:
            errors.append(
                f"Link targets unknown slot {link.target_name}.{link.target_slot} "
                f"for type {comp_type}"
            )

    return errors


def assert_valid_bog(archive_path: str | Path) -> None:
    """Raise :class:`AssertionError` when validation fails."""
    errors = validate_bog_archive(archive_path)
    if errors:
        joined = "\n".join(errors)
        raise AssertionError(f"Bog validation failed for {archive_path}:\n{joined}")


def discover_bog_files(directory: str | Path) -> Iterable[Path]:
    """Yield ``.bog`` files directly under *directory*."""
    root = Path(directory)
    yield from sorted(root.glob("*.bog"))