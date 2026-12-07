"""The builder reports through ``logging`` and never writes to stdout."""

from __future__ import annotations

import io
import logging
import os
import subprocess
import sys
from pathlib import Path

import pytest

from bog_builder import BogFolderBuilder

REPO = Path(__file__).resolve().parents[1]
LOGGER = "bog_builder.builder"


def _build(tmp_path: Path, **kwargs) -> BogFolderBuilder:
    """A sheet that takes the top-level layout, a sub-folder and a converter link."""
    builder = BogFolderBuilder("Quiet", **kwargs)
    builder.add_numeric_writable("Seconds", default_value=60.0)
    builder.add_boolean_writable("Input")
    builder.start_sub_folder("Logic")
    builder.add_boolean_delay("Delay")
    builder.end_sub_folder()
    builder.add_link("Seconds", "out", "Delay", "onDelay")  # StatusNumeric -> RelTime
    builder.add_link("Input", "out", "Delay", "in")
    builder.save(tmp_path / "quiet.bog")
    return builder


def test_default_builder_prints_and_logs_nothing(tmp_path: Path, capsys, caplog) -> None:
    caplog.set_level(logging.DEBUG, logger=LOGGER)
    _build(tmp_path)
    captured = capsys.readouterr()
    assert captured.out == "" and captured.err == ""
    assert caplog.records == []


def test_debug_is_off_unless_asked_for() -> None:
    assert BogFolderBuilder("Default").debug is False


def test_debug_builder_logs_at_debug_level_without_printing(tmp_path: Path, capsys, caplog) -> None:
    caplog.set_level(logging.DEBUG, logger=LOGGER)
    _build(tmp_path, debug=True)
    assert capsys.readouterr().out == ""
    assert caplog.records
    assert {(r.name, r.levelno) for r in caplog.records} == {(LOGGER, logging.DEBUG)}
    messages = [r.getMessage() for r in caplog.records]
    assert "--- Building folder: Quiet ---" in messages
    assert "--- Building folder: Quiet/Logic ---" in messages
    assert any(
        m.startswith("Auto-applying 'conv:StatusNumericToRelTime' for link Seconds.out")
        for m in messages
    )


def test_debug_trace_stays_hidden_at_the_default_log_level(tmp_path: Path, caplog) -> None:
    caplog.set_level(logging.WARNING, logger=LOGGER)
    _build(tmp_path, debug=True)
    assert caplog.records == []


def test_layout_trace_can_be_written_to_a_cp1252_stream(tmp_path: Path) -> None:
    raw = io.BytesIO()
    handler = logging.StreamHandler(io.TextIOWrapper(raw, encoding="cp1252"))
    failures: list[logging.LogRecord] = []
    handler.handleError = failures.append  # an unencodable message lands here
    log = logging.getLogger(LOGGER)
    level = log.level
    log.addHandler(handler)
    log.setLevel(logging.DEBUG)
    try:
        _build(tmp_path, debug=True)
    finally:
        log.removeHandler(handler)
        log.setLevel(level)
    handler.flush()
    assert failures == []
    written = raw.getvalue()
    assert b"Using TOP-LEVEL interface layout." in written
    assert b"Found SUB-FOLDERS: ['Logic']" in written


@pytest.mark.parametrize("debug", [False, True])
def test_unknown_component_type_is_a_warning_whatever_debug_is(debug: bool, caplog) -> None:
    caplog.set_level(logging.WARNING, logger=LOGGER)
    builder = BogFolderBuilder("Unknown", debug=debug)
    builder._add_component("vendor:Thing", "thing")
    (record,) = caplog.records
    assert (record.name, record.levelno) == (LOGGER, logging.WARNING)
    assert "'vendor:Thing'" in record.getMessage() and "'thing'" in record.getMessage()
    assert "COMPONENT_SLOT_MAP" in record.getMessage()


def test_known_component_type_does_not_warn(caplog) -> None:
    caplog.set_level(logging.WARNING, logger=LOGGER)
    BogFolderBuilder("Known").add_add("sum")
    assert caplog.records == []


def test_script_without_logging_setup_sees_the_warning_on_stderr_only(tmp_path: Path) -> None:
    """No handler is installed by the package, so Python's default applies:
    warnings reach stderr, the debug trace goes nowhere, stdout stays empty."""
    script = (
        "from bog_builder import BogFolderBuilder\n"
        "b = BogFolderBuilder('Script', debug=True)\n"
        "b.add_numeric_writable('u')\n"
        "b._add_component('vendor:Thing', 'thing')\n"
        f"b.save({str(tmp_path / 'script.bog')!r})\n"
    )
    env = dict(os.environ, PYTHONPATH=str(REPO / "src"))
    proc = subprocess.run(
        [sys.executable, "-c", script], capture_output=True, text=True, env=env, check=False
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == ""
    assert "Component type 'vendor:Thing'" in proc.stderr
    assert "Building folder" not in proc.stderr
    assert (tmp_path / "script.bog").is_file()
