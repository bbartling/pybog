"""Regression guards for the station-check .bog pack (handle collision, link graph)."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from bog_builder import BogFolderBuilder
from bog_builder.bog_inspect import (
    discover_bog_files,
    inspect_bog_archive,
    read_bog_xml,
    validate_bog_archive,
)
from examples.station_checks.build_station_checks import (
    BOG_NAMES,
    HANDLE_BASE_BY_NAME,
    HANDLE_STRIDE,
    build_all,
    populate_pid_reset,
    populate_pid_scaling,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
BOG_DIR = REPO_ROOT / "examples" / "station_checks" / "bogs"
PACK_BOG_FILES = tuple(f"{name}.bog" for name in BOG_NAMES) + ("station_checks_all.bog",)


def _all_handles(root: ET.Element) -> list[str]:
    return [el.attrib["h"] for el in root.iter("p") if el.attrib.get("h")]


def _handle_to_name(root: ET.Element) -> dict[str, str]:
    return {
        el.attrib["h"]: el.attrib["n"]
        for el in root.iter("p")
        if el.attrib.get("h") and el.attrib.get("n")
    }


def _assert_disjoint_handle_ranges(paths: list[Path]) -> None:
    seen: set[int] = set()
    for path in paths:
        name = path.stem
        base = HANDLE_BASE_BY_NAME.get(name, 0)
        root = ET.fromstring(read_bog_xml(path))
        for h in _all_handles(root):
            hid = int(h, 16)
            if name in HANDLE_BASE_BY_NAME:
                assert hid > base, f"{path.name}: handle {h} not above base {base:#x}"
                assert hid < base + HANDLE_STRIDE, f"{path.name}: handle {h} outside stride"
            assert hid not in seen, f"handle {h} reused across pack ({path.name})"
            seen.add(hid)


def _assert_unique_handles(path: Path) -> None:
    root = ET.fromstring(read_bog_xml(path))
    handles = _all_handles(root)
    assert len(handles) == len(set(handles)), f"{path.name}: duplicate handles"


def _assert_link_sources_resolve(path: Path) -> None:
    root = ET.fromstring(read_bog_xml(path))
    h2n = _handle_to_name(root)
    report = inspect_bog_archive(path)
    assert report.ok, report.errors
    for link in report.links:
        src = link.source_handle.lstrip("h:")
        if src not in h2n:
            pytest.fail(f"{path.name}: link source handle h:{src} missing in archive")


def test_pack_build_assigns_disjoint_handle_bases(tmp_path: Path) -> None:
    out = tmp_path / "out"
    build_all(out)
    individuals = [out / f"{n}.bog" for n in BOG_NAMES]
    _assert_disjoint_handle_ranges(individuals)
    _assert_unique_handles(out / "station_checks_all.bog")


def test_default_handle_bases_collide_without_stride() -> None:
    """Without handle_base, separate builders reuse h:1..h:N (the multi-import bug)."""
    b1 = BogFolderBuilder("pid_scaling_check", debug=False)
    b2 = BogFolderBuilder("pid_reset_check", debug=False)
    populate_pid_scaling(b1)
    populate_pid_reset(b2)
    overlap = set(b1._handle_map.values()) & set(b2._handle_map.values())
    assert overlap, "expected overlapping handles when handle_base defaults to 0"


def test_committed_station_check_pack_headless_decode() -> None:
    """CI stand-in for BogCheck: PyBog schema decode + link graph on every committed pack .bog."""
    assert BOG_DIR.is_dir(), "missing committed examples/station_checks/bogs/"
    paths = sorted(discover_bog_files(BOG_DIR))
    assert {p.name for p in paths} == set(PACK_BOG_FILES)
    individuals = [p for p in paths if p.name != "station_checks_all.bog"]
    _assert_disjoint_handle_ranges(individuals)
    _assert_unique_handles(BOG_DIR / "station_checks_all.bog")
    for path in paths:
        errors = validate_bog_archive(path)
        assert errors == [], f"{path.name}: {errors}"
        inspection = inspect_bog_archive(path)
        assert inspection.ok, inspection.errors
        _assert_link_sources_resolve(path)


@pytest.mark.skipif(
    not (__import__("os").environ.get("NIAGARA_HOME") or "").strip(),
    reason="BogCheck requires NIAGARA_HOME with a licensed Niagara 4 install",
)
def test_station_checks_bogcheck_when_niagara_home_set(tmp_path: Path) -> None:
    """Optional: run tools/bogcheck under nre when NIAGARA_HOME is configured (local/Windows)."""
    import os
    import subprocess

    niagara = Path(os.environ["NIAGARA_HOME"])
    nre = niagara / "bin" / "nre.exe"
    if not nre.is_file():
        nre = niagara / "bin" / "nre"
    if not nre.is_file():
        pytest.skip("nre not found under NIAGARA_HOME/bin")

    out = tmp_path / "bogs"
    build_all(out)
    # BogCheck JAR must be built separately via tools/bogcheck/build.ps1 on Windows.
    jar = REPO_ROOT / "tools" / "bogcheck" / "bogcheck.jar"
    if not jar.is_file():
        pytest.skip("bogcheck.jar not built (run tools/bogcheck/build.ps1)")

    proc = subprocess.run(
        [str(nre), "-classpath", str(jar), "bogcheck.Launch", str(out)],
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "failed=0" in proc.stdout.lower() or "failed=0" in proc.stderr.lower()