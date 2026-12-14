"""Niagara root / component name rules (IllegalNameException guard)."""

from __future__ import annotations

import pytest

from bog_builder import BogFolderBuilder
from bog_builder.cdl import import_cdl_json
from bog_builder.models import validate_niagara_name


@pytest.mark.parametrize(
    "name",
    [
        "Buildings.Controls.OBC.Demo",
        "my seq-1",
        "1abc",
        "a/b",
        "",
    ],
)
def test_invalid_root_folder_name_rejected(name: str) -> None:
    with pytest.raises(ValueError, match="root folder name|non-empty"):
        BogFolderBuilder(name)


def test_valid_root_folder_name_accepted() -> None:
    b = BogFolderBuilder("Demo_Seq")
    assert b.folder_name == "Demo_Seq"


def test_import_cdl_json_sanitizes_illegal_document_name() -> None:
    doc = {
        "name": "Buildings.Controls.OBC.Demo",
        "inputs": [],
        "outputs": [],
        "blocks": [],
        "connections": [],
    }
    builder = import_cdl_json(doc, policy="exploratory", dev_note=False)
    assert builder.folder_name == "Buildings_Controls_OBC_Demo"


def test_validate_niagara_name_helper() -> None:
    assert validate_niagara_name("ok_name") == "ok_name"
    with pytest.raises(ValueError, match="dots"):
        validate_niagara_name("a.b", kind="root folder name")


def test_negative_handle_base_rejected() -> None:
    with pytest.raises(ValueError, match="handle_base"):
        BogFolderBuilder("ok", handle_base=-1)
