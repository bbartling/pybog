import argparse
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from bog_builder.output_paths import default_output_dir

REPO_ROOT = Path(__file__).resolve().parent
EXAMPLES_DIR = REPO_ROOT / "examples"
STOP_ON_ERROR = True


def write_log(log_file: Path, lines: list[str]) -> None:
    with log_file.open("a", encoding="utf-8") as handle:
        handle.write(
            f"\n--- Log session: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ---\n"
        )
        handle.writelines(line + "\n" for line in lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run all example scripts.")
    parser.add_argument(
        "-o",
        "--output-dir",
        default=default_output_dir(),
        help="Directory for generated .bog files (PYBOG_OUTPUT_DIR).",
    )
    parser.add_argument(
        "--log-file",
        default=None,
        help="Optional log file path (defaults to <output-dir>/run_examples_log.txt).",
    )
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    log_file = Path(args.log_file) if args.log_file else output_dir / "run_examples_log.txt"

    scripts = sorted(EXAMPLES_DIR.rglob("*.py"))
    log_lines: list[str] = []
    print(f"Found {len(scripts)} example scripts. Output: {output_dir}\n")

    for script_path in scripts:
        module_name = script_path.relative_to(REPO_ROOT).with_suffix("").as_posix().replace(
            "/", "."
        )
        cmd = [sys.executable, "-m", module_name, "-o", str(output_dir)]
        log_lines.append(f"\n=== Running: {module_name} ===")
        print(f"[RUNNING] {module_name}")

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True, cwd=REPO_ROOT)
            msg = f"[SUCCESS] {module_name}\n{result.stdout}"
            print(msg)
            log_lines.append(msg)
        except subprocess.CalledProcessError as exc:
            err = (
                f"[ERROR] {module_name} halted execution.\n"
                f"Exit Code: {exc.returncode}\n"
                f"--- STDERR ---\n{exc.stderr}\n"
                f"--- STDOUT ---\n{exc.stdout}"
            )
            print(err)
            log_lines.append(err)
            write_log(log_file, log_lines)
            if STOP_ON_ERROR:
                sys.exit(exc.returncode)
        except Exception as exc:
            err_msg = f"[CRITICAL] Could not run {module_name} -> {exc}"
            print(err_msg)
            log_lines.append(err_msg)
            write_log(log_file, log_lines)
            if STOP_ON_ERROR:
                sys.exit(1)

    print("\nAll scripts completed successfully.")
    write_log(log_file, log_lines)


if __name__ == "__main__":
    main()