import argparse
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from bog_builder.output_paths import default_output_dir

REPO_ROOT = Path(__file__).resolve().parent
PLAYGROUNDS_DIR = REPO_ROOT / "playgrounds"
STOP_ON_ERROR = True


def write_log(log_file: Path, lines: list[str]) -> None:
    with log_file.open("a", encoding="utf-8") as handle:
        handle.write(
            f"\n--- Log session: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ---\n"
        )
        handle.writelines(line + "\n" for line in lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run all playground scripts.")
    parser.add_argument(
        "-o",
        "--output-dir",
        default=default_output_dir(),
        help="Directory for generated .bog files (PYBOG_OUTPUT_DIR).",
    )
    parser.add_argument(
        "--log-file",
        default=None,
        help="Optional log file path (defaults to <output-dir>/run_playgrounds_log.txt).",
    )
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    log_file = (
        Path(args.log_file) if args.log_file else output_dir / "run_playgrounds_log.txt"
    )

    scripts = sorted(PLAYGROUNDS_DIR.glob("*.py"))
    log_lines: list[str] = []
    print(f"Found {len(scripts)} playground scripts. Output: {output_dir}\n")

    for script_path in scripts:
        cmd = [sys.executable, str(script_path), "-o", str(output_dir)]
        rel = script_path.relative_to(REPO_ROOT)
        log_lines.append(f"\n=== Running: {rel} ===")
        print(f"[RUNNING] {rel}")

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True, cwd=REPO_ROOT)
            msg = f"[SUCCESS] {rel}\n{result.stdout}"
            print(msg)
            log_lines.append(msg)
        except subprocess.CalledProcessError as exc:
            err = (
                f"[ERROR] {rel} halted execution.\n"
                f"Exit Code: {exc.returncode}\n"
                f"--- STDERR ---\n{exc.stderr}\n"
                f"--- STDOUT ---\n{exc.stdout}"
            )
            print(err)
            log_lines.append(err)
            write_log(log_file, log_lines)
            if STOP_ON_ERROR:
                sys.exit(exc.returncode)

    print("\nAll playground scripts completed successfully.")
    write_log(log_file, log_lines)


if __name__ == "__main__":
    main()