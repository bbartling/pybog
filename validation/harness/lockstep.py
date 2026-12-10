"""Lockstep cassette: oracle, PyBog offline replay, and OBC generated JS.

Usage::

    python -m validation.harness.lockstep \\
        --cassette validation/cxf_parity/deadband.lockstep.json \\
        --obc-root /path/to/obc
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from shutil import which
from typing import Any

from bog_builder.cdl import import_cdl_json
from bog_builder.cdl.timed_simulator import timed_graph_from_builder

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CASSETTE = ROOT / "validation" / "cxf_parity" / "deadband.lockstep.json"
R = "Buildings.Controls.OBC.CDL.Reals"


@dataclass
class Row:
    t: float
    port: str
    oracle: Any
    pybog: Any
    obc: Any


def oracle_hysteresis_step(pre_y: bool, u: float, u_low: float, u_high: float) -> tuple[bool, bool]:
    """Independent CDL hysteresis equation. Returns (y, pre_y_entering_step)."""
    y = (not pre_y and u > u_high) or (pre_y and u >= u_low)
    return y, pre_y


def oracle_add(u1: float, u2: float, k1: float = 1.0, k2: float = 1.0) -> float:
    return k1 * u1 + k2 * u2


def _hyst_doc(pre_y_start: bool, u_low: float, u_high: float) -> dict:
    return {
        "name": "lockstep_hys",
        "inputs": [{"name": "u", "type": "real", "default": 0.0}],
        "outputs": [{"name": "y", "type": "boolean"}],
        "blocks": [
            {
                "id": "h",
                "class": f"{R}.Hysteresis",
                "parameters": {
                    "uLow": u_low,
                    "uHigh": u_high,
                    "pre_y_start": pre_y_start,
                },
            }
        ],
        "connections": [{"from": "u", "to": "h.u"}, {"from": "h", "to": "y"}],
    }


def _add_doc(k1: float, k2: float) -> dict:
    return {
        "name": "lockstep_add",
        "inputs": [
            {"name": "u1", "type": "real", "default": 0.0},
            {"name": "u2", "type": "real", "default": 0.0},
        ],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [
            {
                "id": "add",
                "class": f"{R}.Add",
                "parameters": {"k1": k1, "k2": k2},
            }
        ],
        "connections": [
            {"from": "u1", "to": "add.u1"},
            {"from": "u2", "to": "add.u2"},
            {"from": "add", "to": "y"},
        ],
    }


def _all_steps(cassette: dict) -> list[dict]:
    return list(cassette["steps"]) + list(
        cassette.get("second_cycle", {}).get("steps") or []
    )


def _oracle_trace(cassette: dict) -> dict[float, dict[str, Any]]:
    u_low = float(cassette["uLow"])
    u_high = float(cassette["uHigh"])
    k1 = float(cassette.get("add_k1", 1.0))
    k2 = float(cassette.get("add_k2", 1.0))
    pre = {name: bool(inst["pre_y_start"]) for name, inst in cassette["instances"].items()}
    out: dict[float, dict[str, Any]] = {}
    for step in _all_steps(cassette):
        t = float(step["t"])
        u = float(step["inputs"]["u"])
        row: dict[str, Any] = {}
        for name in cassette["instances"]:
            y, pre_enter = oracle_hysteresis_step(pre[name], u, u_low, u_high)
            row[f"{name}.pre_y"] = pre_enter
            row[f"{name}.y"] = y
            pre[name] = y
        row["add.y"] = oracle_add(
            float(step["inputs"]["u1"]),
            float(step["inputs"]["u2"]),
            k1,
            k2,
        )
        out[t] = row
    return out


def _pybog_trace(cassette: dict) -> dict[float, dict[str, Any]]:
    u_low = float(cassette["uLow"])
    u_high = float(cassette["uHigh"])
    k1 = float(cassette.get("add_k1", 1.0))
    k2 = float(cassette.get("add_k2", 1.0))
    dt = float(cassette.get("dt", 1.0))

    graphs = {
        name: timed_graph_from_builder(
            import_cdl_json(_hyst_doc(bool(inst["pre_y_start"]), u_low, u_high))
        )
        for name, inst in cassette["instances"].items()
    }
    add_graph = timed_graph_from_builder(import_cdl_json(_add_doc(k1, k2)))
    for g in (*graphs.values(), add_graph):
        g.reset(float(cassette.get("t0", 0.0)))

    # Track entering pre_y independently: previous y (starts at pre_y_start).
    pre = {name: bool(inst["pre_y_start"]) for name, inst in cassette["instances"].items()}
    out: dict[float, dict[str, Any]] = {}
    for step in _all_steps(cassette):
        t = float(step["t"])
        u = float(step["inputs"]["u"])
        row: dict[str, Any] = {}
        for name, g in graphs.items():
            row[f"{name}.pre_y"] = pre[name]
            y = bool(g.evaluate({"u": u})["h"]["out"])
            row[f"{name}.y"] = y
            pre[name] = y
            g.advance(dt)
        row["add.y"] = float(
            add_graph.evaluate(
                {
                    "u1": float(step["inputs"]["u1"]),
                    "u2": float(step["inputs"]["u2"]),
                }
            )["add"]["out"]
        )
        add_graph.advance(dt)
        out[t] = row
    return out


def _obc_trace(cassette: dict, obc_root: Path) -> dict[float, dict[str, Any]]:
    script = obc_root / "test" / "lockstep.mjs"
    if not script.is_file():
        raise FileNotFoundError(f"missing {script}; OBC lockstep runner required")
    node = which("node") or "node"
    proc = subprocess.run(
        [node, str(script)],
        input=json.dumps(cassette),
        capture_output=True,
        text=True,
        cwd=str(obc_root),
        check=False,
        env={**os.environ, "OBC_ROOT": str(obc_root)},
    )
    if proc.returncode != 0:
        raise RuntimeError(f"OBC lockstep failed: {proc.stderr or proc.stdout}")
    data = json.loads(proc.stdout)
    return {float(k): v for k, v in data["trace"].items()}


def _values_close(a: Any, b: Any) -> bool:
    if isinstance(a, bool) and isinstance(b, bool):
        return a is b
    if isinstance(a, bool) or isinstance(b, bool):
        return False
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(float(a) - float(b)) < 1e-9
    return a == b


def run_lockstep(
    cassette: dict,
    *,
    obc_root: Path | None = None,
    skip_obc: bool = False,
) -> tuple[bool, list[str], list[Row]]:
    messages: list[str] = []
    rows: list[Row] = []

    oracle = _oracle_trace(cassette)
    for step in _all_steps(cassette):
        t = float(step["t"])
        for port, want in (step.get("expected") or {}).items():
            got = oracle[t][port]
            if not _values_close(got, want):
                messages.append(
                    f"oracle disagrees with cassette expected at t={t} {port}: "
                    f"oracle={got!r} expected={want!r}"
                )

    pybog = _pybog_trace(cassette)
    obc: dict[float, dict[str, Any]] | None = None
    if skip_obc:
        messages.append("OBC peer skipped; cross-repo column unverified")
    else:
        if obc_root is None:
            raise ValueError("obc_root required unless skip_obc")
        obc = _obc_trace(cassette, obc_root)
        if not obc:
            messages.append("OBC peer trace is empty; cross-repo result fails")

    seen_fail = False
    for step in _all_steps(cassette):
        t = float(step["t"])
        for port in sorted(oracle[t]):
            o = oracle[t][port]
            p = pybog[t][port]
            if obc is None:
                c: Any = "unverified"
            elif t not in obc or port not in obc[t]:
                c = "missing"
                if not seen_fail:
                    messages.append(
                        f"OBC peer missing t={t} port={port}; "
                        f"oracle={o!r} pybog={p!r}"
                    )
                    seen_fail = True
            else:
                c = obc[t][port]
            rows.append(Row(t=t, port=port, oracle=o, pybog=p, obc=c))
            if not seen_fail:
                if not _values_close(p, o):
                    messages.append(
                        f"first divergence t={t} port={port}: "
                        f"oracle={o!r} pybog={p!r} obc={c!r}"
                    )
                    seen_fail = True
                elif obc is not None and c != "missing" and not _values_close(c, o):
                    messages.append(
                        f"first divergence t={t} port={port}: "
                        f"oracle={o!r} pybog={p!r} obc={c!r}"
                    )
                    seen_fail = True

    u_low = float(cassette["uLow"])
    u_high = float(cassette["uHigh"])
    prev_y = {
        name: bool(inst["pre_y_start"]) for name, inst in cassette["instances"].items()
    }
    for step in cassette["steps"]:
        t = float(step["t"])
        u = float(step["inputs"]["u"])
        if u_low <= u <= u_high:
            for name in cassette["instances"]:
                y = oracle[t][f"{name}.y"]
                if y != prev_y[name]:
                    messages.append(
                        f"hold broken at t={t} {name}: y={y!r} prev={prev_y[name]!r} u={u}"
                    )
        for name in cassette["instances"]:
            prev_y[name] = oracle[t][f"{name}.y"]

    if oracle[3.0]["hys_false.y"] is not True or oracle[3.0]["hys_true.y"] is not True:
        messages.append("convergence: expected both y true at sentinel t=3")

    dedup: list[str] = []
    for m in messages:
        if not dedup or dedup[-1] != m:
            dedup.append(m)
    # Explicit --skip-obc is unverified, not a hard failure, when that is the
    # only notice. An empty peer trace or missing ports still fail.
    hard = [m for m in dedup if m != "OBC peer skipped; cross-repo column unverified"]
    return not hard, dedup, rows


def format_report(rows: list[Row], messages: list[str]) -> str:
    lines = ["t\tport\toracle\tpybog\tobc", "-" * 60]
    for r in rows:
        lines.append(f"{r.t}\t{r.port}\t{r.oracle!r}\t{r.pybog!r}\t{r.obc!r}")
    if messages:
        lines.extend(["", "FAILURES:"])
        lines.extend(f"- {m}" for m in messages)
    else:
        lines.extend(["", "ok: oracle, pybog, and obc agree"])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cassette", type=Path, default=DEFAULT_CASSETTE)
    p.add_argument("--obc-root", type=Path, default=None)
    p.add_argument("--skip-obc", action="store_true")
    p.add_argument(
        "--shift-expected",
        action="store_true",
        help="meta-test: flip expected y at the sentinel crossing",
    )
    args = p.parse_args(argv)

    cassette = json.loads(args.cassette.read_text(encoding="utf-8"))
    if args.shift_expected:
        for step in cassette["steps"]:
            if float(step["t"]) == 3.0:
                step["expected"]["hys_false.y"] = not step["expected"]["hys_false.y"]

    obc_root = args.obc_root
    if obc_root is None and not args.skip_obc:
        env = os.environ.get("OBC_ROOT")
        obc_root = Path(env) if env else None
        if obc_root is None:
            print("OBC_ROOT or --obc-root required (or pass --skip-obc)", file=sys.stderr)
            return 2

    ok, messages, rows = run_lockstep(
        cassette,
        obc_root=obc_root,
        skip_obc=args.skip_obc or obc_root is None,
    )
    print(format_report(rows, messages))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
