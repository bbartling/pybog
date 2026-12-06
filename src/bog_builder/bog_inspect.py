"""Read and validate Niagara ``.bog`` / ``.dist`` archives.

The validator checks what PyBog knows from its own slot schema
(:mod:`bog_builder.type_maps`). Anything it cannot decide (an unknown
component type or slot data type) is reported in
:attr:`BogInspection.unresolved` rather than silently passing. It is not a
substitute for decoding the archive in a Niagara runtime (see
``docs/headless-validation.md``).
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
import zipfile
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

from .type_maps import (
    COMPONENT_OUTPUT_TYPE,
    COMPONENT_SLOT_MAP,
    CONVERSION_MAP,
    expected_slot_type,
    link_source_slots,
    link_target_slots,
)

LINK_TYPES = ("b:Link", "b:ConversionLink")
TEXT_NOTE_TYPE = "b:WsTextBlock"
_WRITABLE_PRIORITY_SLOTS = frozenset({f"in{i}" for i in range(1, 17)})


@dataclass(frozen=True)
class BogLinkRecord:
    source_handle: str
    source_slot: str
    target_name: str
    target_slot: str
    link_type: str
    target_handle: str = ""
    converter: str | None = None
    link_name: str = ""


@dataclass
class BogInspection:
    """Result of :func:`inspect_bog_archive`."""

    errors: list[str] = field(default_factory=list)
    unresolved: list[str] = field(default_factory=list)
    links: list[BogLinkRecord] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def read_bog_xml(archive_path: str | Path) -> bytes:
    """Return raw ``file.xml`` bytes from a ``.bog`` or ``.dist`` zip archive."""
    path = Path(archive_path)
    with zipfile.ZipFile(path, "r") as zf:
        return zf.read("file.xml")


def normalize_bog_xml(xml_bytes: bytes) -> str:
    """Canonical XML text for golden-file comparisons."""
    root = ET.fromstring(xml_bytes)
    return ET.tostring(root, encoding="unicode")


def _is_component(element: ET.Element) -> bool:
    return element.tag == "p" and "t" in element.attrib and element.attrib["t"] not in LINK_TYPES


def _iter_components(element: ET.Element, handle_to_name: dict[str, str]) -> None:
    handle = element.attrib.get("h")
    name = element.attrib.get("n")
    if handle and name:
        handle_to_name[handle] = name
    for child in element:
        if child.tag == "p" and "t" in child.attrib:
            _iter_components(child, handle_to_name)


def _collect_handles(root: ET.Element) -> dict[str, tuple[str, str]]:
    """Map component handle -> (name, type) across every folder."""
    out: dict[str, tuple[str, str]] = {}

    def walk(element: ET.Element) -> None:
        for child in element:
            if not _is_component(child):
                continue
            handle = child.attrib.get("h")
            if handle:
                out[handle] = (child.attrib.get("n", ""), child.attrib["t"])
            walk(child)

    walk(root)
    return out


def _slot_text(link_el: ET.Element, slot_name: str) -> str | None:
    for child in link_el:
        if child.attrib.get("n") == slot_name:
            return child.attrib.get("v")
    return None


def _converter_type(link_el: ET.Element) -> str | None:
    for child in link_el:
        if child.attrib.get("n") == "converter":
            return child.attrib.get("t")
    return None


def extract_links(root: ET.Element) -> list[BogLinkRecord]:
    """Collect ordinary (``b:Link``) and conversion (``b:ConversionLink``) data links."""
    links: list[BogLinkRecord] = []

    def walk(element: ET.Element, current_name: str | None, current_handle: str) -> None:
        name = element.attrib.get("n", current_name)
        for child in element:
            if child.tag != "p" or "t" not in child.attrib:
                continue
            link_type = child.attrib["t"]
            if link_type in LINK_TYPES:
                source_ord = _slot_text(child, "sourceOrd") or ""
                handle = source_ord.split(":")[-1] if ":" in source_ord else source_ord
                links.append(
                    BogLinkRecord(
                        source_handle=handle,
                        source_slot=_slot_text(child, "sourceSlotName") or "",
                        target_name=name or "",
                        target_slot=_slot_text(child, "targetSlotName") or "",
                        link_type=link_type,
                        target_handle=current_handle,
                        converter=_converter_type(child) if link_type == "b:ConversionLink" else None,
                        link_name=child.attrib.get("n", ""),
                    )
                )
            else:
                walk(child, child.attrib.get("n", name), child.attrib.get("h", ""))

    walk(root, None, "")
    return links


def _source_data_type(comp_type: str, slot: str) -> str | None:
    explicit = expected_slot_type(comp_type, slot)
    if explicit is not None:
        return explicit
    if slot == "out":
        return COMPONENT_OUTPUT_TYPE.get(comp_type)
    return None


def _check_link(
    link: BogLinkRecord,
    handles: dict[str, tuple[str, str]],
    report: BogInspection,
) -> None:
    where = f"{link.link_type} {link.target_name}.{link.link_name or 'Link'}"
    if not link.source_handle:
        report.errors.append(f"{where}: missing sourceOrd")
        return
    if not link.source_slot:
        report.errors.append(f"{where}: missing sourceSlotName")
    if not link.target_slot:
        report.errors.append(f"{where}: missing targetSlotName")
    if link.source_handle not in handles:
        report.errors.append(f"Link references unknown handle h:{link.source_handle} ({where})")
        return
    if link.target_handle and link.target_handle == link.source_handle and link.source_slot == link.target_slot:
        report.errors.append(f"{where}: links a slot to itself")
    src_name, src_type = handles[link.source_handle]
    tgt_type = handles.get(link.target_handle, ("", ""))[1]
    if not link.source_slot or not link.target_slot:
        return
    label = f"{src_name}.{link.source_slot} -> {link.target_name}.{link.target_slot}"

    # Source slot must be an output the source type actually publishes.
    src_known = src_type in COMPONENT_SLOT_MAP or src_type in COMPONENT_OUTPUT_TYPE
    if src_known:
        allowed_src = link_source_slots(src_type)
        if link.source_slot not in allowed_src:
            report.errors.append(
                f"Link source slot {src_name}.{link.source_slot} is not an output of {src_type} "
                f"(known: {', '.join(sorted(allowed_src)) or 'none'})"
            )
            return
    else:
        report.unresolved.append(f"{label}: source type {src_type or '?'} not in PyBog slot schema")

    # Target slot must be an input/action on the target type.
    tgt_known = tgt_type in COMPONENT_SLOT_MAP
    if tgt_known:
        if link.target_slot not in link_target_slots(tgt_type) and not (
            link.target_slot in _WRITABLE_PRIORITY_SLOTS and expected_slot_type(tgt_type, link.target_slot)
        ):
            report.errors.append(
                f"Link targets unknown slot {link.target_name}.{link.target_slot} for type {tgt_type}"
            )
            return
    else:
        report.unresolved.append(f"{label}: target type {tgt_type or '?'} not in PyBog slot schema")

    # Data-type / converter compatibility.
    if link.link_type == "b:ConversionLink" and not link.converter:
        report.errors.append(f"{label}: b:ConversionLink has no converter")
        return
    s_dt = _source_data_type(src_type, link.source_slot) if src_known else None
    t_dt = expected_slot_type(tgt_type, link.target_slot) if tgt_type else None
    if s_dt is None or t_dt is None:
        if src_known and tgt_known:
            report.unresolved.append(f"{label}: data type unknown (source {s_dt}, target {t_dt})")
        return
    if link.link_type == "b:Link":
        if s_dt != t_dt:
            hint = CONVERSION_MAP.get((s_dt, t_dt))
            report.errors.append(
                f"{label}: b:Link joins {s_dt} to {t_dt}"
                + (f"; needs b:ConversionLink with {hint}" if hint else "; no converter defined")
            )
        return
    expected = CONVERSION_MAP.get((s_dt, t_dt))
    if expected is None:
        if s_dt == t_dt:
            report.unresolved.append(f"{label}: converter {link.converter} on a same-type ({s_dt}) link")
        else:
            report.errors.append(f"{label}: no known converter for {s_dt} -> {t_dt} (found {link.converter})")
    elif link.converter != expected:
        report.errors.append(f"{label}: converter {link.converter} does not convert {s_dt} -> {t_dt} (expected {expected})")


def _check_multiple_drivers(links: list[BogLinkRecord], handles: dict[str, tuple[str, str]], report: BogInspection) -> None:
    drivers: dict[tuple[str, str, str], list[str]] = {}
    for link in links:
        if not link.target_slot:
            continue
        key = (link.target_handle, link.target_name, link.target_slot)
        src = handles.get(link.source_handle, (f"h:{link.source_handle}", ""))[0]
        drivers.setdefault(key, []).append(f"{src}.{link.source_slot}")
    for (_, tgt_name, tgt_slot), sources in drivers.items():
        if len(sources) > 1:
            report.errors.append(
                f"Multiple drivers for {tgt_name}.{tgt_slot}: {', '.join(sources)}"
            )


def _annotation(element: ET.Element) -> list[int] | None:
    for child in element:
        if child.tag == "p" and child.attrib.get("n") == "wsAnnotation":
            try:
                return [int(v) for v in child.attrib.get("v", "").split(",")]
            except ValueError:
                return None
    return None


def _check_text_notes(root: ET.Element, report: BogInspection) -> None:
    """Wire-sheet notes need text, an x,y,width,height annotation, and no
    sibling component anchored inside their rectangle."""

    def walk(folder: ET.Element) -> None:
        children = [c for c in folder if _is_component(c)]
        for note in children:
            if note.attrib["t"] != TEXT_NOTE_TYPE:
                continue
            name = note.attrib.get("n", "?")
            text = next(
                (c.attrib.get("v", "") for c in note if c.attrib.get("n") == "text"), ""
            )
            if not text.strip():
                report.errors.append(f"Text note {name} has no text")
            box = _annotation(note)
            if box is None or len(box) != 4:
                report.errors.append(
                    f"Text note {name} wsAnnotation must be x,y,width,height (got {box})"
                )
                continue
            x, y, w, h = box
            for other in children:
                if other is note:
                    continue
                pos = _annotation(other)
                if pos and len(pos) >= 2 and x <= pos[0] <= x + w and y <= pos[1] <= y + h:
                    report.errors.append(
                        f"Text note {name} overlaps {other.attrib.get('n', '?')} at {pos[0]},{pos[1]}"
                    )
        for child in children:
            walk(child)

    walk(root)


def inspect_xml(xml_bytes: bytes) -> BogInspection:
    """Validate ``file.xml`` content (see :func:`inspect_bog_archive`)."""
    report = BogInspection()
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as exc:
        report.errors.append(f"Invalid XML: {exc}")
        return report
    handles = _collect_handles(root)
    report.links = extract_links(root)
    for link in report.links:
        _check_link(link, handles, report)
    _check_multiple_drivers(report.links, handles, report)
    _check_text_notes(root, report)
    return report


def inspect_bog_archive(archive_path: str | Path) -> BogInspection:
    """Decode the archive and check links against PyBog's slot schema.

    ``errors`` are definite problems (unknown handles, missing endpoints, bad
    source or target slots, incompatible link or converter types, more than one
    driver on an input slot). ``unresolved`` lists checks PyBog could not make
    because a type or slot is outside its schema.
    """
    try:
        xml_bytes = read_bog_xml(archive_path)
    except (OSError, zipfile.BadZipFile, KeyError) as exc:
        return BogInspection(errors=[f"Could not read archive: {exc}"])
    return inspect_xml(xml_bytes)


def validate_bog_archive(archive_path: str | Path) -> list[str]:
    """Parse the archive and return a list of validation errors (empty if valid)."""
    return inspect_bog_archive(archive_path).errors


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
