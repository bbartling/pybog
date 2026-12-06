"""Build the LLM context bundle (``context/llms.txt`` and ``context/llms-full.txt``).

CDL comes first: the bundle lists the CDL-JSON sources under
``examples/cdl_bogs/sources`` (author sequences in CDL and import them with
``bog_builder.cdl.import_cdl_json``) and the kitControl primitive examples.
Any ``archive`` directory is skipped, so retired hand-written sequences never
become AI context.
"""

from __future__ import annotations

import argparse
import os
from collections.abc import Iterable
from pathlib import Path

#: Directory names never included in the bundle.
EXCLUDED_DIRS = frozenset({"archive", "__pycache__"})

#: src/bog_builder/generate_llm_docs.py -> repository root.
_REPO_ROOT = Path(__file__).resolve().parents[2]


def _is_cdl_source(path: Path) -> bool:
    return path.suffix == ".json" and "sources" in path.parts


def iter_example_files(examples_dir: Path) -> Iterable[Path]:
    """Yield the example files for the bundle, in sorted order.

    Includes ``.py`` scripts and CDL-JSON sources (``.json`` under a
    ``sources`` directory). Hidden files, ``UNVERIFIED_`` scripts and any
    directory named in :data:`EXCLUDED_DIRS` (``archive`` included) are skipped.
    Traversal is recursive and deterministic.

    :param examples_dir: Directory containing example scripts.
    :return: An iterable of Path objects.
    """
    for root, dirnames, filenames in os.walk(examples_dir):
        dirnames[:] = sorted(d for d in dirnames if d not in EXCLUDED_DIRS and not d.startswith("."))
        for filename in sorted(filenames):
            if filename.startswith("."):
                continue
            path = Path(root) / filename
            if filename.endswith(".py"):
                if filename.startswith("UNVERIFIED_"):
                    print(f"[LLM DOC MAKER] Skipping {filename}")
                    continue
                yield path
            elif _is_cdl_source(path.relative_to(examples_dir)):
                yield path


def generate_docs(examples_dir: Path, output_dir: Path) -> None:
    """Generate LLM‑friendly documentation files from example scripts.

    :param examples_dir: Path to the directory containing example scripts.
    :param output_dir: Path to the directory where documentation will be written.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    llms_path = output_dir / "llms.txt"
    full_path = output_dir / "llms-full.txt"

    with llms_path.open("w", encoding="utf-8") as llms_f, full_path.open(
        "w", encoding="utf-8"
    ) as full_f:
        for file_path in iter_example_files(examples_dir):
            rel_dir = file_path.parent.relative_to(examples_dir)
            file_name = file_path.name
            # Write entry to sitemap
            llms_f.write(f"{file_name}\t{rel_dir.as_posix()}\n")

            # Read file contents safely
            try:
                code = file_path.read_text(encoding="utf-8")
            except Exception as exc:  # pragma: no cover - file reading errors
                code = f"<<Error reading {file_path}: {exc}>>"

            # Write full code with delimiters
            full_f.write(f"=== FILE: {file_name} ===\n")
            full_f.write(f"DIR: {rel_dir.as_posix()}\n")
            full_f.write("=== CODE START ===\n")
            full_f.write(code)
            if not code.endswith("\n"):
                full_f.write("\n")
            full_f.write("=== CODE END ===\n\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__ or "Generate LLM docs")
    parser.add_argument(
        "--examples",
        type=str,
        default=str(_REPO_ROOT / "examples"),
        help="Path to the examples directory. Defaults to the repository's examples folder.",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=str(_REPO_ROOT / "context"),
        help="Directory where the llms.txt and llms-full.txt files will be created. Defaults to the repository's context folder.",
    )
    args = parser.parse_args()
    examples_dir = Path(args.examples).resolve()
    output_dir = Path(args.output).resolve()

    if not examples_dir.is_dir():
        raise SystemExit(f"Examples directory not found: {examples_dir}")

    generate_docs(examples_dir, output_dir)
    print(f"Generated LLM docs in {output_dir}")


if __name__ == "__main__":  # pragma: no cover
    main()
