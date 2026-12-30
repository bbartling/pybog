#!/usr/bin/env python3
"""Regenerate the benchmark pass-rate chart from saved scores."""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = Path(__file__).resolve().parent
SCORES = HERE.parent / "results" / "scores.json"
TASKS = [f"T{i}" for i in range(1, 8)]
MODELS = [
    ("grok-4.5", "Grok 4.5"),
    ("grok-4.6", "Grok 4.6"),
    ("grok-4.7", "Grok 4.7"),
    ("claude-5.6", "Claude 5.6"),
    ("openai-astra-6.3", "OpenAI Astra 6.3"),
    ("gemini-latest", "Gemini (latest)"),
]


def main() -> None:
    rows = json.loads(SCORES.read_text(encoding="utf-8"))
    scores = {(r["task"], r["attempt"]): r["stages"]["S4_behavior"]["status"] for r in rows}

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "text.color": "#25313B",
        "axes.labelcolor": "#3D4852",
        "xtick.color": "#3D4852",
        "ytick.color": "#25313B",
        "hatch.color": "#B7BDC2",
        "hatch.linewidth": 0.8,
    })
    known = {model for model, _ in MODELS}
    extra = sorted({
        r["attempt"].removesuffix("/final")
        for r in rows
        if r["attempt"].endswith("/final")
    } - known)
    models = MODELS + [(model, model) for model in extra]
    fig, ax = plt.subplots(figsize=(9.2, 4.5 + 0.6 * (len(models) - 5)), facecolor="white")
    ax.set_facecolor("white")

    for y, (model, _) in enumerate(models):
        status = [scores.get((t, f"{model}/final")) for t in TASKS]
        if all(s is None for s in status):
            ax.barh(y, 100, height=0.56, color="#F3F4F5", edgecolor="#D5D9DC",
                    linewidth=0.6, zorder=2)
            ax.barh(y, 100, height=0.56, color="none", edgecolor="#D5D9DC",
                    hatch="///", linewidth=0, zorder=3)
            ax.text(50, y, "Pending", ha="center", va="center", color="#52606B",
                    fontsize=10.5, zorder=4,
                    bbox={"facecolor": "#F3F4F5", "edgecolor": "none", "pad": 2.5})
            continue
        passed = sum(s == "pass" for s in status)
        rate = 100 * passed / len(TASKS)
        ax.barh(y, rate, height=0.56, color="#3F6C8C", zorder=2)
        ax.text(rate + 1.6, y, f"{rate:.0f}%   ({passed} of {len(TASKS)})",
                ha="left", va="center", fontsize=10.5, zorder=4)

    ax.set_yticks(range(len(models)), [label for _, label in models])
    ax.set_ylim(len(models) - 0.5, -0.5)
    ax.set_xlim(0, 100)
    ax.set_xticks(range(0, 101, 20), [f"{v}%" for v in range(0, 101, 20)])
    ax.set_xlabel("Tasks whose final output matches the reference", labelpad=10)
    ax.xaxis.grid(True, color="#E6E9EB", linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)
    ax.tick_params(axis="both", length=0, pad=8)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color("#C9CFD3")
    fig.suptitle("Simulated behavior match by model", x=0.025, y=0.97,
                 ha="left", fontsize=15, fontweight="bold")
    fig.text(0.025, 0.885, "Seven HVAC control tasks; one run per model",
             ha="left", fontsize=11, color="#5B6670")
    fig.subplots_adjust(left=0.205, right=0.965, top=0.82, bottom=0.16)
    out = HERE / "pass_rate.png"
    fig.savefig(out, dpi=200, facecolor="white")
    plt.close(fig)
    print(out)


if __name__ == "__main__":
    main()
