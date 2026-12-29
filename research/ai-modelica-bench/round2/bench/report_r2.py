#!/usr/bin/env python3
"""Build simple figures for Round 2 REPORT.md from scores.json."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

_ROUND2 = Path(__file__).resolve().parents[1]
FIG = _ROUND2 / "results" / "figures"


def main() -> None:
    rows = json.loads((_ROUND2 / "results" / "scores.json").read_text(encoding="utf-8"))
    models = ["grok-4.5", "grok-4.6", "grok-4.7"]
    FIG.mkdir(parents=True, exist_ok=True)

    passed = []
    for m in models:
        finals = [r for r in rows if r["attempt"] == f"{m}/final"]
        passed.append(sum(1 for r in finals if r["stages"]["S4_behavior"]["status"] == "pass"))

    fig, ax = plt.subplots(figsize=(5, 3.2))
    ax.bar(models, [p / 7 * 100 for p in passed], color=["#1a73e8", "#34a853", "#ea4335"])
    ax.set_ylabel("Tasks matching reference (%)")
    ax.set_ylim(0, 100)
    ax.set_title("Round 2 — behavior match (7 tasks, final only)")
    fig.tight_layout()
    fig.savefig(FIG / "model_behavior_pass_pct.png", dpi=120)
    plt.close(fig)

    # T1 duct static: reference vs grok finals
    import csv

    ref = _ROUND2 / "results" / "trajectories" / "reference" / "T1.csv"
    fig, ax = plt.subplots(figsize=(6, 3))
    with ref.open(encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        t, y = [], []
        for row in reader:
            t.append(float(row["time"]))
            for k, v in row.items():
                if k.endswith("ySet"):
                    y.append(float(v))
                    break
    ax.plot(t, y, color="#111", lw=2, label="reference")
    colors = {"grok-4.5": "#1a73e8", "grok-4.6": "#34a853", "grok-4.7": "#ea4335"}
    for m in models:
        p = _ROUND2 / "results" / "trajectories" / f"{m}_final" / "T1.csv"
        if not p.is_file():
            continue
        with p.open(encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            t2, y2 = [], []
            for row in reader:
                t2.append(float(row["time"]))
                for k, v in row.items():
                    if k.endswith("ySet"):
                        y2.append(float(v))
                        break
        ax.plot(t2, y2, ls="--", lw=1, color=colors[m], label=m)
    ax.set_xlabel("time (s)")
    ax.set_ylabel("ySet (Pa)")
    ax.set_title("T1 duct static trim & respond")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG / "trajectory_T1.png", dpi=120)
    plt.close(fig)
    print(f"Wrote figures under {FIG}")


if __name__ == "__main__":
    main()