"""The wheel and sdist: what they hold, and that the wheel works outside the repository.

One build per test session (``python -m build``, as publish.yml runs it). The
wheel is then installed into an empty folder and used from a working directory
outside the repository by an interpreter that cannot see ``src``.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import sysconfig
import tarfile
import zipfile
from pathlib import Path, PurePosixPath

import pytest

REPO = Path(__file__).resolve().parents[1]

#: The third-party license texts, exactly as their projects publish them.
BUILDINGS_LICENSE = "LICENSE-modelica-buildings.html"
BUILDINGS_LICENSE_SHA256 = "79ad0f2d053b92d93a7e7b200b9d7ef4c1bb2097aad695cda31ad9a23a57e921"
MODELICA_JSON_LICENSE_SHA256 = "3ae84963c62d7b148740fe1f79c230ba44ed7a75f4e267ba1384be7aea3fa8a4"

#: Modules that read the repository's folders and so cannot be in the wheel (#70).
REPOSITORY_ONLY_MODULES = (
    "bog_builder/generate_llm_docs.py",
    "bog_builder/output_paths.py",
    "bog_builder/evidence.py",
    "bog_builder/cdl/validation_note.py",
)

#: Everything in the wheel that is not Python source.
WHEEL_DATA_FILES = {"bog_builder/cdl/cdl_class_docs.json", "bog_builder/toolchain_lock.json"}

SDIST_TOP_LEVEL = {
    "CHANGELOG.md",
    "LICENSE",
    BUILDINGS_LICENSE,
    "MANIFEST.in",
    "PKG-INFO",
    "README.md",
    "pyproject.toml",
    "setup.cfg",
    "src",
}


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@pytest.fixture(scope="session")
def dists(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Path]:
    if importlib.util.find_spec("build") is None:
        if os.environ.get("CI"):
            pytest.fail("the 'build' package is missing; install the dev extra")
        pytest.skip("needs the 'build' package (pip install -e '.[dev]')")
    out = tmp_path_factory.mktemp("dist")
    result = subprocess.run(
        [sys.executable, "-m", "build", "--outdir", str(out), str(REPO)],
        capture_output=True,
        text=True,
        cwd=out,
    )
    assert result.returncode == 0, result.stdout[-4000:] + result.stderr[-4000:]
    wheels, sdists = sorted(out.glob("*.whl")), sorted(out.glob("*.tar.gz"))
    assert len(wheels) == 1 and len(sdists) == 1, sorted(p.name for p in out.iterdir())
    return {"wheel": wheels[0], "sdist": sdists[0]}


@pytest.fixture(scope="session")
def wheel_files(dists: dict[str, Path]) -> dict[str, bytes]:
    with zipfile.ZipFile(dists["wheel"]) as zf:
        return {name: zf.read(name) for name in zf.namelist() if not name.endswith("/")}


@pytest.fixture(scope="session")
def sdist_files(dists: dict[str, Path]) -> dict[str, bytes]:
    """Path inside the sdist's top folder -> bytes."""
    files: dict[str, bytes] = {}
    with tarfile.open(dists["sdist"]) as tf:
        for member in tf.getmembers():
            if member.isfile():
                rel = PurePosixPath(member.name).relative_to(PurePosixPath(member.name).parts[0])
                files[rel.as_posix()] = tf.extractfile(member).read()
    return files


@pytest.fixture(scope="session")
def installed(dists: dict[str, Path], tmp_path_factory: pytest.TempPathFactory) -> dict[str, Path]:
    """The wheel installed into an empty folder, with a working directory beside it."""
    root = tmp_path_factory.mktemp("installed")
    site, cwd = root / "site", root / "cwd"
    cwd.mkdir()
    result = subprocess.run(
        [
            sys.executable, "-m", "pip", "install", "--quiet", "--no-deps", "--no-index",
            "--target", str(site), str(dists["wheel"]),
        ],
        capture_output=True,
        text=True,
        cwd=cwd,
    )
    assert result.returncode == 0, result.stdout[-4000:] + result.stderr[-4000:]
    return {"site": site, "cwd": cwd}


def _run_installed(installed: dict[str, Path], *args: str) -> subprocess.CompletedProcess:
    """Run Python against the installed wheel from outside the repository.

    ``-S`` keeps the ``site`` module from loading, so no ``.pth`` file runs and
    the editable install of this checkout is not importable. The interpreter
    sees the installed wheel and the folders that hold pybog's dependencies.
    """
    paths = sysconfig.get_paths()
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    env["PYTHONPATH"] = os.pathsep.join(
        dict.fromkeys([str(installed["site"]), paths["purelib"], paths["platlib"]])
    )
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        [sys.executable, "-S", *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=installed["cwd"],
        env=env,
    )


# --------------------------------------------------------------------------
# Wheel contents
# --------------------------------------------------------------------------


def test_wheel_holds_only_the_package_and_its_metadata(wheel_files: dict[str, bytes]) -> None:
    stray = [
        name
        for name in wheel_files
        if not name.startswith("bog_builder/") and ".dist-info/" not in name
    ]
    assert stray == []


def test_wheel_modules_are_the_package_sources(wheel_files: dict[str, bytes]) -> None:
    shipped = {name for name in wheel_files if name.endswith(".py")}
    sources = {
        f"bog_builder/{p.relative_to(REPO / 'src' / 'bog_builder').as_posix()}"
        for p in (REPO / "src" / "bog_builder").rglob("*.py")
    }
    assert shipped == sources
    assert "bog_builder/__init__.py" in shipped and "bog_builder/cli.py" in shipped


def test_wheel_has_no_repository_only_modules(wheel_files: dict[str, bytes]) -> None:
    assert [name for name in REPOSITORY_ONLY_MODULES if name in wheel_files] == []


def test_package_has_no_repository_only_modules() -> None:
    present = [
        name for name in REPOSITORY_ONLY_MODULES if (REPO / "src" / name).exists()
    ]
    assert present == []


def test_wheel_data_files_are_the_expected_ones(wheel_files: dict[str, bytes]) -> None:
    data = {
        name
        for name in wheel_files
        if name.startswith("bog_builder/") and not name.endswith(".py")
    }
    assert data == WHEEL_DATA_FILES


def test_wheel_carries_both_licenses_unchanged(wheel_files: dict[str, bytes]) -> None:
    licenses = {
        name.split(".dist-info/licenses/", 1)[1]: data
        for name, data in wheel_files.items()
        if ".dist-info/licenses/" in name
    }
    assert set(licenses) == {"LICENSE", BUILDINGS_LICENSE}
    assert licenses["LICENSE"] == (REPO / "LICENSE").read_bytes()
    assert _sha256(licenses[BUILDINGS_LICENSE]) == BUILDINGS_LICENSE_SHA256


def test_wheel_metadata_names_both_license_files(wheel_files: dict[str, bytes]) -> None:
    metadata = next(d for n, d in wheel_files.items() if n.endswith(".dist-info/METADATA"))
    lines = metadata.decode("utf-8").splitlines()
    assert [ln for ln in lines if ln.startswith("License-File:")] == [
        "License-File: LICENSE",
        f"License-File: {BUILDINGS_LICENSE}",
    ]
    assert "License-Expression: MIT" in lines


def test_wheel_declares_the_pybog_command(wheel_files: dict[str, bytes]) -> None:
    entry_points = next(d for n, d in wheel_files.items() if n.endswith("entry_points.txt"))
    assert "pybog = bog_builder.cli:main" in entry_points.decode("utf-8")


# --------------------------------------------------------------------------
# Sdist contents
# --------------------------------------------------------------------------


def test_sdist_top_level_is_the_expected_set(sdist_files: dict[str, bytes]) -> None:
    assert {PurePosixPath(name).parts[0] for name in sdist_files} == SDIST_TOP_LEVEL


def test_sdist_source_tree_is_the_package(sdist_files: dict[str, bytes]) -> None:
    under_src = {name for name in sdist_files if name.startswith("src/")}
    stray = [
        name
        for name in under_src
        if not name.startswith(("src/bog_builder/", "src/pybog.egg-info/"))
    ]
    assert stray == []
    data = {
        name
        for name in under_src
        if name.startswith("src/bog_builder/") and not name.endswith(".py")
    }
    assert data == {f"src/{name}" for name in WHEEL_DATA_FILES}
    assert [n for n in REPOSITORY_ONLY_MODULES if f"src/{n}" in sdist_files] == []


def test_sdist_carries_both_licenses_unchanged(sdist_files: dict[str, bytes]) -> None:
    assert sdist_files["LICENSE"] == (REPO / "LICENSE").read_bytes()
    assert _sha256(sdist_files[BUILDINGS_LICENSE]) == BUILDINGS_LICENSE_SHA256


@pytest.mark.parametrize("kind", ["wheel", "sdist"])
def test_no_documents_or_archives_are_distributed(
    kind: str, wheel_files: dict[str, bytes], sdist_files: dict[str, bytes]
) -> None:
    names = wheel_files if kind == "wheel" else sdist_files
    suffixes = (".pdf", ".bog", ".jsonld", ".mo", ".jar", ".class")
    assert [name for name in names if name.lower().endswith(suffixes)] == []


# --------------------------------------------------------------------------
# Third-party material in the repository
# --------------------------------------------------------------------------


def test_buildings_license_copies_are_the_upstream_text() -> None:
    copies = [
        REPO / BUILDINGS_LICENSE,
        REPO / "tests" / "fixtures" / "modelica_json" / BUILDINGS_LICENSE,
        REPO / "examples" / "cdl_bogs" / "sources" / "official" / BUILDINGS_LICENSE,
    ]
    assert {p.relative_to(REPO).as_posix(): _sha256(p.read_bytes()) for p in copies} == {
        p.relative_to(REPO).as_posix(): BUILDINGS_LICENSE_SHA256 for p in copies
    }


def test_modelica_json_license_copies_are_the_upstream_text() -> None:
    copies = [
        REPO / "tests" / "fixtures" / "modelica_json" / "LICENSE-modelica-json.md",
        REPO / "examples" / "cdl_bogs" / "sources" / "official" / "LICENSE-modelica-json.md",
    ]
    assert {p.relative_to(REPO).as_posix(): _sha256(p.read_bytes()) for p in copies} == {
        p.relative_to(REPO).as_posix(): MODELICA_JSON_LICENSE_SHA256 for p in copies
    }


def test_repository_tracks_no_pdf() -> None:
    if not (REPO / ".git").exists():
        pytest.skip("not a git checkout")
    tracked = subprocess.run(
        ["git", "ls-files", "-z"], capture_output=True, text=True, cwd=REPO, check=True
    ).stdout.split("\0")
    assert [name for name in tracked if name.lower().endswith(".pdf")] == []


def test_documents_do_not_point_at_a_removed_guide_copy() -> None:
    for rel in ("docs/kitcontrol-components.md", "tools/kitcontrol_coverage.py"):
        assert "docKitControl" not in (REPO / rel).read_text(encoding="utf-8"), rel


# --------------------------------------------------------------------------
# The installed wheel, used outside the repository
# --------------------------------------------------------------------------

_IMPORT_EVERYTHING = """
import importlib, json, pkgutil, sys
import bog_builder

names = sorted(
    m.name
    for m in pkgutil.walk_packages(bog_builder.__path__, "bog_builder.")
    if not m.name.endswith("__main__")
)
for name in names:
    importlib.import_module(name)
print(json.dumps({
    "file": bog_builder.__file__,
    "version": bog_builder.__version__,
    "modules": names,
    "path": sys.path,
    "exports": sorted(bog_builder.__all__),
}))
"""

_BUILD_AND_CONVERT = """
import json, sys
from pathlib import Path
from bog_builder import BogFolderBuilder
from bog_builder.bog_inspect import assert_valid_bog
from bog_builder.cdl import import_cdl_json
from bog_builder.cdl.dev_note import _DOCS

builder = BogFolderBuilder("Installed")
builder.add_numeric_writable("A", default_value=1.0)
builder.add_numeric_writable("B", default_value=2.0)
builder.add_numeric_writable("Sum")
builder.add_add("Adder")
builder.add_link("A", "out", "Adder", "inA")
builder.add_link("B", "out", "Adder", "inB")
builder.add_link("Adder", "out", "Sum", "in16")
builder.save("installed.bog")
assert_valid_bog("installed.bog")

imported = import_cdl_json(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")))
imported.save("imported.bog")
assert_valid_bog("imported.bog")
print(json.dumps({
    "docs": str(_DOCS),
    "docs_exist": Path(_DOCS).is_file(),
    "note": imported.get_text_note(),
}))
"""


def _last_json(result: subprocess.CompletedProcess) -> dict:
    assert result.returncode == 0, result.stdout[-2000:] + result.stderr[-4000:]
    return json.loads(result.stdout.strip().splitlines()[-1])


def test_installed_wheel_imports_outside_the_repository(installed: dict[str, Path]) -> None:
    info = _last_json(_run_installed(installed, "-c", _IMPORT_EVERYTHING))
    module_file = Path(info["file"]).resolve()
    assert installed["site"].resolve() in module_file.parents
    assert REPO / "src" not in module_file.parents
    # The checkout's import roots are off the path. A virtualenv kept inside the
    # checkout is fine: it only supplies pybog's dependencies.
    import_roots = {REPO, REPO / "src"}
    assert [e for e in info["path"] if e and Path(e).resolve() in import_roots] == []
    assert "bog_builder.cli" in info["modules"] and "bog_builder.cdl.importer" in info["modules"]
    assert {"BogFolderBuilder", "LinkDefinition"} <= set(info["exports"])

    import bog_builder

    assert info["version"] == bog_builder.__version__


def test_installed_wheel_builds_and_converts_outside_the_repository(
    installed: dict[str, Path],
) -> None:
    source = REPO / "examples" / "cdl_bogs" / "sources" / "elementary" / "reals_add.json"
    info = _last_json(_run_installed(installed, "-c", _BUILD_AND_CONVERT, str(source)))
    assert (installed["cwd"] / "installed.bog").is_file()
    assert (installed["cwd"] / "imported.bog").is_file()
    docs = Path(info["docs"]).resolve()
    assert info["docs_exist"] and installed["site"].resolve() in docs.parents
    assert info["note"].strip(), "the developer note is written from the packaged class docs"


def test_installed_command_runs_outside_the_repository(installed: dict[str, Path]) -> None:
    import bog_builder

    version = _run_installed(installed, "-m", "bog_builder", "--version")
    assert version.returncode == 0, version.stderr
    assert version.stdout.strip() == f"pybog {bog_builder.__version__}"

    source = REPO / "examples" / "cdl_bogs" / "sources" / "elementary" / "reals_add.json"
    out = installed["cwd"] / "cli.bog"
    convert = _run_installed(installed, "-m", "bog_builder", "convert", str(source), "-o", str(out))
    assert convert.returncode == 0, convert.stdout[-2000:] + convert.stderr[-4000:]
    assert out.is_file() and zipfile.is_zipfile(out)
