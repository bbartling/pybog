"""Optional Niagara BogCheck (nre archive decode) after building .bog files.

Requires a licensed Niagara 4 install with bin\\nre.exe. Uses
pybog/tools/bogcheck/{build,run}.ps1.

  Default Niagara home: C:\\JENEsys\\JENEsys-ProBuilder-N4.15.3.28
  NIAGARA_HOME / --niagara-home override that default
  --bogcheck       — require BogCheck (fail if NRE missing; default)
  --no-bogcheck    — skip even when a home is set
  --bogcheck-auto  — run when nre is findable, else skip with a note
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from paths import BOGCHECK_DIR, PYBOG  # noqa: E402

DEFAULT_OUT = Path(os.environ.get("TEMP", os.environ.get("TMP", "/tmp"))) / "bogcheck"
JAR_CACHE = DEFAULT_OUT / "cache"
# Ben's Niagara 4.15 *product* install (has bin\nre.exe). User/stations home is
# C:\Users\ben\Niagara4.15\JENEsys — that is not enough for BogCheck.
# Override with NIAGARA_HOME if the ProBuilder build number changes.
DEFAULT_NIAGARA_HOME = Path(r"C:\JENEsys\JENEsys-ProBuilder-N4.15.3.28")


def _has_nre(root: Path) -> Path | None:
    """Return the install root that contains bin\\nre.exe, or None."""
    nre = root / "bin" / "nre.exe"
    if nre.is_file():
        return root
    # User home folders sometimes nest the product tree one level down.
    for child in sorted(root.glob("Niagara*")):
        nested = child / "bin" / "nre.exe"
        if nested.is_file():
            return child
    # Also check immediate subdirs (e.g. JENEsys is stations-only; skip).
    for child in sorted(root.iterdir()) if root.is_dir() else []:
        if not child.is_dir():
            continue
        nested = child / "bin" / "nre.exe"
        if nested.is_file():
            return child
    return None


def _running_workbench_homes() -> list[Path]:
    """If wb/wb_w/nre is running, its ...\\bin\\*.exe parent is a product home."""
    try:
        import subprocess as _sp

        out = _sp.check_output(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "(Get-CimInstance Win32_Process -EA SilentlyContinue |"
                " Where-Object { $_.Name -match '^(wb_w|wb|nre|station)\\.exe$' } |"
                " Select-Object -ExpandProperty ExecutablePath)",
            ],
            text=True,
            stderr=_sp.DEVNULL,
            timeout=15,
        )
    except (OSError, subprocess.SubprocessError):
        return []
    homes: list[Path] = []
    for line in out.splitlines():
        line = line.strip()
        if not line:
            continue
        exe = Path(line)
        # .../bin/wb_w.exe -> product root
        if exe.parent.name.lower() == "bin":
            homes.append(exe.parent.parent)
    return homes


def resolve_niagara_home(explicit: str | None = None) -> Path | None:
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit))
    env = os.environ.get("NIAGARA_HOME")
    if env:
        candidates.append(Path(env))
    candidates.append(DEFAULT_NIAGARA_HOME)
    candidates.extend(_running_workbench_homes())
    # Common ProBuilder / Tridium product trees (not user Niagara4.15\\JENEsys)
    candidates.extend(sorted(Path(r"C:\JENEsys").glob("JENEsys-ProBuilder-N4.15*"), reverse=True))
    home = Path.home()
    for pattern in ("Niagara-4.15*", "Niagara4.15*", "Niagara-4.*", "Niagara4.*"):
        candidates.extend(sorted(home.glob(pattern), reverse=True))
        candidates.extend(sorted(Path("C:/").glob(pattern), reverse=True))
    seen: set[Path] = set()
    for raw in candidates:
        try:
            root = raw.resolve()
        except OSError:
            continue
        if root in seen or not root.exists():
            continue
        seen.add(root)
        found = _has_nre(root)
        if found is not None:
            return found
    return None


def ensure_built(niagara_home: Path, out_dir: Path = JAR_CACHE) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    launch = out_dir / "launch.jar"
    bogcheck = out_dir / "bogcheck.jar"
    if launch.is_file() and bogcheck.is_file():
        return
    build = BOGCHECK_DIR / "build.ps1"
    if not build.is_file():
        raise FileNotFoundError(f"missing {build}")
    subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-File",
            str(build),
            "-NiagaraHome",
            str(niagara_home),
            "-OutDir",
            str(out_dir),
        ],
        check=True,
    )


def _stamp_run_dir(target: Path) -> Path:
    """Unique per-run log directory: %TEMP%/bogcheck/runs/YYYYMMDD_HHMMSS_<slug>/."""
    from datetime import datetime

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    slug = target.name.replace(" ", "_")[:40] or "bogcheck"
    run_dir = DEFAULT_OUT / "runs" / f"{stamp}_{slug}"
    run_dir.mkdir(parents=True, exist_ok=True)
    return run_dir


def run_bogcheck(
    target: Path,
    *,
    niagara_home: Path | None = None,
    out_dir: Path | None = None,
    timeout_sec: int = 900,
) -> int:
    """Decode target (.bog or directory). Returns process exit code (0 = all PASS).

    Logs land in a unique timestamped folder under %TEMP%/bogcheck/runs/ so
    successive runs do not overwrite each other.
    """
    home = niagara_home or resolve_niagara_home()
    if home is None:
        raise FileNotFoundError(
            "Niagara nre.exe not found. Set NIAGARA_HOME to your Niagara 4.15 install root."
        )
    ensure_built(home, JAR_CACHE)
    run_dir = out_dir or _stamp_run_dir(target)
    run_dir.mkdir(parents=True, exist_ok=True)
    for name in ("launch.jar", "bogcheck.jar"):
        src = JAR_CACHE / name
        dst = run_dir / name
        if src.is_file() and (not dst.is_file() or dst.stat().st_mtime < src.stat().st_mtime):
            shutil.copy2(src, dst)
    run = BOGCHECK_DIR / "run.ps1"
    if not run.is_file():
        raise FileNotFoundError(f"missing {run}")
    target = target.resolve()
    print(f"BogCheck: NiagaraHome={home}")
    print(f"BogCheck: target={target}")
    print(f"BogCheck: logDir={run_dir}")
    proc = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-File",
            str(run),
            "-NiagaraHome",
            str(home),
            "-Target",
            str(target),
            "-OutDir",
            str(run_dir),
            "-TimeoutSec",
            str(timeout_sec),
        ]
    )
    return int(proc.returncode)


def maybe_bogcheck(
    targets: list[Path],
    *,
    mode: str = "on",
    niagara_home: str | None = None,
) -> int:
    """mode: auto | on | off. Returns 0 on success/skip, nonzero on BogCheck failure.

    ``on`` (default for wb_queue runners) fails closed when nre is missing.
    ``auto`` runs when findable, otherwise skips with a note.
    When ``--niagara-home`` points at a path that exists but has no ``bin\\nre.exe``,
    fail instead of silently falling back to another install.
    """
    mode = mode.lower()
    if mode in ("off", "no", "false", "0"):
        print("BogCheck: skipped (--no-bogcheck)")
        return 0
    explicit_raw = (niagara_home or "").strip() or None
    # Treat the hard-coded default as non-explicit so discovery can still search.
    explicit_is_override = bool(
        explicit_raw
        and Path(explicit_raw).resolve() != DEFAULT_NIAGARA_HOME.resolve()
        and explicit_raw != str(DEFAULT_NIAGARA_HOME)
    )
    if explicit_is_override:
        explicit_root = Path(explicit_raw)
        if explicit_root.exists() and _has_nre(explicit_root) is None:
            print(
                f"BogCheck: --niagara-home {explicit_root} has no bin\\nre.exe "
                "(refusing silent fallback)",
                file=sys.stderr,
            )
            return 3
        if not explicit_root.exists():
            print(
                f"BogCheck: --niagara-home {explicit_root} does not exist "
                "(refusing silent fallback)",
                file=sys.stderr,
            )
            return 3
    home = resolve_niagara_home(niagara_home)
    if home is None:
        tried = Path(explicit_raw) if explicit_raw else DEFAULT_NIAGARA_HOME
        msg = (
            "BogCheck: skipped — need the Niagara *product* install (folder with "
            f"bin\\nre.exe), not the user/stations home.\n"
            f"  looked under: {tried}\n"
            "  tip: in Workbench Help → About, or the Start Menu Workbench shortcut "
            "→ Properties → Open file location, then pass that folder:\n"
            "  python ...\\build_all_packets.py --niagara-home C:\\path\\to\\Niagara-4.15.xxx"
        )
        if mode in ("on", "yes", "true", "1", "require"):
            print(msg.replace("skipped", "required but unavailable"), file=sys.stderr)
            return 3
        print(msg)
        return 0
    # One run per target dir that contains .bog files; skip empty.
    existing = [t for t in targets if t.is_dir() and any(t.glob("*.bog"))]
    if not existing:
        # Single .bog or a parent dir
        existing = [t for t in targets if t.exists()]
    if not existing:
        print("BogCheck: no .bog targets")
        return 1 if mode in ("on", "yes", "true", "1", "require") else 0
    worst = 0
    for target in existing:
        code = run_bogcheck(target, niagara_home=home)
        if code != 0:
            worst = code
    return worst


def add_bogcheck_args(ap) -> None:
    g = ap.add_mutually_exclusive_group()
    g.add_argument(
        "--bogcheck",
        dest="bogcheck",
        action="store_const",
        const="on",
        help="Require Niagara BogCheck (nre decode) after building (default)",
    )
    g.add_argument(
        "--no-bogcheck",
        dest="bogcheck",
        action="store_const",
        const="off",
        help="Skip BogCheck even if NIAGARA_HOME is set",
    )
    g.add_argument(
        "--bogcheck-auto",
        dest="bogcheck",
        action="store_const",
        const="auto",
        help="Run BogCheck when nre is findable; otherwise skip with a note",
    )
    ap.set_defaults(bogcheck="on")
    ap.add_argument(
        "--niagara-home",
        default=str(DEFAULT_NIAGARA_HOME),
        help=f"Niagara 4.15 home (default: {DEFAULT_NIAGARA_HOME})",
    )


def which_powershell() -> str | None:
    return shutil.which("powershell") or shutil.which("pwsh")
