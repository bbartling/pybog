"""Mocked Windows path mapping. These tests do not run Windows or Docker Desktop."""

import pytest

from bog_builder.windows_paths import container_path, normalize_windows_path


def test_backslash_spaces_and_unicode_map_under_the_project():
    project = r"C:\Users\tech\Documents\PyBog Projects\冷却"
    source = project + r"\models\Fan Enable.mo"
    assert normalize_windows_path(source).endswith("models/Fan Enable.mo")
    assert container_path(source, project) == "/work/models/Fan Enable.mo"


def test_path_outside_the_project_is_rejected():
    with pytest.raises(ValueError, match="outside"):
        container_path(r"C:\Users\tech\Documents\other\Fan.mo", r"C:\Users\tech\Documents\job")


def test_relative_project_path_maps_from_the_given_root():
    assert container_path(r"job\Fan.mo", "job") == "/work/Fan.mo"


def test_onedrive_nested_and_parent_paths():
    project = r"C:\Users\tech\OneDrive\Documents\site\job"
    source = project + r"\models\nested\Fan.mo"
    assert container_path(source, project) == "/work/models/nested/Fan.mo"
    with pytest.raises(ValueError, match="outside|leaves"):
        container_path(project + r"\..\other\Fan.mo", project)
