"""Build a .bog that exercises AbsValue, Modulus, and Power math blocks."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

from bog_builder import BogFolderBuilder


def build_math_example(output_directory: str) -> str:
    builder = BogFolderBuilder("AbsModulusPower", debug=False)

    builder.add_numeric_writable("Input_A", default_value=-8.0)
    builder.add_numeric_writable("Input_B", default_value=3.0)
    builder.add_numeric_writable("Abs_Out")
    builder.add_numeric_writable("Mod_Out")
    builder.add_numeric_writable("Pow_Out")

    builder.start_sub_folder("MathLogic")
    builder.add_abs_value("Abs")
    builder.add_modulus("Mod")
    builder.add_power("Pow")
    builder.end_sub_folder()

    builder.add_link("Input_A", "out", "Abs", "inA")
    builder.add_link("Abs", "out", "Abs_Out", "in16")

    builder.add_link("Input_A", "out", "Mod", "inA")
    builder.add_link("Input_B", "out", "Mod", "inB")
    builder.add_link("Mod", "out", "Mod_Out", "in16")

    builder.add_link("Input_A", "out", "Pow", "inA")
    builder.add_link("Input_B", "out", "Pow", "inB")
    builder.add_link("Pow", "out", "Pow_Out", "in16")

    out_dir = Path(output_directory)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "AbsModulusPower.bog"
    builder.save(str(out_path))
    return str(out_path)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate a .bog demonstrating kitControl AbsValue, Modulus, and Power."
    )
    parser.add_argument(
        "-o",
        "--output_dir",
        default=os.environ.get("PYBOG_OUTPUT_DIR", "examples"),
        help="Output directory for .bog files (env: PYBOG_OUTPUT_DIR).",
    )
    args = parser.parse_args()
    path = build_math_example(args.output_dir)
    print(f"Created {path}")


if __name__ == "__main__":
    main()
