"""One-shot: dump every stock-saveable elementary + official CDL example as WB bogs.

    python C:\\Users\\ben\\Documents\\bogs-final\\build_massive_wb_batch.py

Writes under:
  wb-batch-elementary/   one .bog per elementary JSON that saves
  wb-batch-g36/          one .bog per official G36 JSON that saves
  MANIFEST.md            counts + failures

Uses exploratory policy so approximate stand-ins still produce archives for AD checks.
"""

from __future__ import annotations

import json
import sys
import traceback
from pathlib import Path

_WB_QUEUE = Path(__file__).resolve().parent
if str(_WB_QUEUE) not in sys.path:
    sys.path.insert(0, str(_WB_QUEUE))

from paths import BOGS_FINAL, PYBOG

if str(PYBOG) not in sys.path:
    sys.path.insert(0, str(PYBOG))

from bog_builder.bog_inspect import assert_valid_bog  # noqa: E402
from bog_builder.cdl import import_cdl_json  # noqa: E402

ROOT = BOGS_FINAL
ELEM = PYBOG / "examples" / "cdl_bogs" / "sources" / "elementary"
OFFICIAL = PYBOG / "examples" / "cdl_bogs" / "sources" / "official"
COMPOSED = PYBOG / "examples" / "cdl_bogs" / "sources" / "g36"
MAKING = PYBOG / "examples" / "cdl_bogs" / "sources" / "making_cdl"
OUT_ELEM = ROOT / "wb-batch-elementary"
OUT_G36 = ROOT / "wb-batch-g36"
OUT_COMPOSED = ROOT / "wb-batch-composed"


def _save(doc: dict, out: Path, handle_base: int) -> None:
    builder = import_cdl_json(doc, policy="exploratory", dev_note=True, handle_base=handle_base)
    builder.save(str(out))
    assert_valid_bog(out)


def _batch(
    src_dirs: list[Path],
    out_dir: Path,
    handle_start: int,
    *,
    prefix: str = "",
) -> tuple[list[str], list[str]]:
    out_dir.mkdir(exist_ok=True)
    # Clear prior .bog files so renamed/removed sources do not linger.
    for old in out_dir.glob("*.bog"):
        old.unlink()
    ok: list[str] = []
    bad: list[str] = []
    base = handle_start
    seen: set[str] = set()
    paths: list[Path] = []
    for src_dir in src_dirs:
        if src_dir.is_dir():
            paths.extend(sorted(src_dir.glob("*.json")))
    for path in paths:
        stem = f"{prefix}{path.stem}" if prefix else path.stem
        if stem in seen:
            continue
        seen.add(stem)
        out = out_dir / f"{stem}.bog"
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
            _save(doc, out, handle_base=base)
            ok.append(stem)
            print("ok", out.relative_to(ROOT))
        except Exception as exc:  # noqa: BLE001 — collect every failure for the manifest
            bad.append(f"{stem}: {exc}")
            print("fail", stem, "->", exc)
        base += 0x1000
    return ok, bad


def main(argv: list[str] | None = None) -> None:
    import argparse

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from bogcheck_nre import add_bogcheck_args, maybe_bogcheck  # noqa: WPS433

    ap = argparse.ArgumentParser(description=__doc__)
    add_bogcheck_args(ap)
    args = ap.parse_args(argv)

    # Keep these ranges above punchlist bases (punchlists use ~0x4000..0x24000).
    e_ok, e_bad = _batch([ELEM], OUT_ELEM, handle_start=0x300000)
    g_ok, g_bad = _batch([OFFICIAL], OUT_G36, handle_start=0x400000)
    c_ok, c_bad = _batch([COMPOSED, MAKING], OUT_COMPOSED, handle_start=0x500000)
    total_ok = len(e_ok) + len(g_ok) + len(c_ok)
    lines = [
        "# Massive Workbench batch",
        "",
        f"PyBog tip: run `git -C {PYBOG} rev-parse HEAD` when recording results.",
        "",
        f"## Elementary stock-saveable: **{len(e_ok)}** bogs in `wb-batch-elementary/`",
        f"## Official G36 stock-saveable: **{len(g_ok)}** bogs in `wb-batch-g36/`",
        f"## Composed / making_cdl stock-saveable: **{len(c_ok)}** bogs in `wb-batch-composed/`",
        f"## Total: **{total_ok}** archives",
        "",
        "Paste in chunks (do not dump every file into one station folder — handles collide).",
        "Suggested: 10–15 bogs per throwaway folder, AD quiet?, note first bad archive.",
        "",
        "### Elementary OK",
        *[f"- `{n}.bog`" for n in e_ok],
        "",
        "### G36 OK",
        *[f"- `{n}.bog`" for n in g_ok],
        "",
        "### Composed / making OK",
        *[f"- `{n}.bog`" for n in c_ok],
        "",
        "### Failed to save (simulation-only / refused)",
    ]
    fail_lines = [f"- {n}" for n in e_bad + g_bad + c_bad] or ["- (none)"]
    lines.extend(fail_lines)
    lines.append("")
    (ROOT / "MANIFEST.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("====")
    print(f"elementary {len(e_ok)} ok / {len(e_bad)} fail")
    print(f"g36 {len(g_ok)} ok / {len(g_bad)} fail")
    print(f"composed {len(c_ok)} ok / {len(c_bad)} fail")
    print(f"TOTAL BOGS {total_ok}")
    print("wrote MANIFEST.md")

    code = maybe_bogcheck(
        [OUT_ELEM, OUT_G36, OUT_COMPOSED],
        mode=args.bogcheck,
        niagara_home=args.niagara_home,
    )
    if code != 0:
        raise SystemExit(code)


if __name__ == "__main__":
    main()
