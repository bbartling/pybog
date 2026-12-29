#!/usr/bin/env python3
"""Generate publication-style figures and REPORT.md from scores.json."""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

_BENCH_ROOT = Path(__file__).resolve().parents[1]
if str(_BENCH_ROOT) not in sys.path:
    sys.path.insert(0, str(_BENCH_ROOT))

from bench.metrics import read_csv_columns

plt.style.use("seaborn-v0_8-whitegrid")
plt.rcParams.update(
    {
        "font.size": 13,
        "axes.titlesize": 16,
        "axes.labelsize": 14,
        "xtick.labelsize": 12,
        "ytick.labelsize": 12,
        "legend.fontsize": 11,
    }
)

STAGES = (
    "S1_check",
    "S2_cdl",
    "S3_simulate",
    "S4_behavior",
    "S5_export",
    "S6_exportability",
)
BENCH = Path(__file__).resolve().parents[1]
MODEL_COLORS = {
    "grok-4.7": "#2c6b9e",
    "claude-opus-5-6": "#8f4c4c",
    "gemini-4-neon": "#3d8b6e",
}


def _passed(status: str) -> bool:
    return status == "pass"


def load_scores(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))


def _task_passes_compile(row: dict) -> bool:
    return _passed(row["stages"]["S1_check"]["status"]) and _passed(
        row["stages"]["S2_cdl"]["status"]
    )


# Plain-language checks shown in public charts (maps to S1+S2, S3, S4, S5+S6).
PLAIN_STAGE_CHECKS: tuple[tuple[str, object], ...] = (
    ("Compiles", _task_passes_compile),
    ("Simulates", lambda r: _passed(r["stages"]["S3_simulate"]["status"])),
    ("Matches reference", lambda r: _passed(r["stages"]["S4_behavior"]["status"])),
    (
        "Exports to Niagara",
        lambda r: _passed(r["stages"]["S5_export"]["status"])
        and _passed(r["stages"]["S6_exportability"]["status"]),
    ),
)


def model_pass_by_stage_chart(rows: list[dict], figdir: Path) -> None:
    """Grouped bar: of 6 tasks, how many each model passed at each plain stage (final only)."""
    models = sorted(
        {str(r["attempt"]).split("/")[0] for r in rows if "/" in str(r["attempt"])}
    )
    if not models:
        return
    n_groups = len(PLAIN_STAGE_CHECKS)
    x = np.arange(n_groups)
    width = 0.26
    fig, ax = plt.subplots(figsize=(10, 5.5))
    for idx, model in enumerate(models):
        finals = [r for r in rows if str(r["attempt"]) == f"{model}/final"]
        counts = [
            sum(1 for r in finals if pred(r))
            for _label, pred in PLAIN_STAGE_CHECKS
        ]
        offset = (idx - (len(models) - 1) / 2) * width
        ax.bar(
            x + offset,
            counts,
            width,
            label=model,
            color=MODEL_COLORS.get(model, "#555555"),
        )
    labels = [label for label, _ in PLAIN_STAGE_CHECKS]
    ax.set_xticks(x, labels)
    ax.set_ylabel("Tasks passed (out of 6)")
    ax.set_ylim(0, 6.8)
    ax.set_yticks(range(0, 7))
    ax.set_title("Each coding agent — final submission")
    ax.legend(title="Model", loc="upper right")
    fig.tight_layout()
    fig.savefig(figdir / "model_pass_by_stage.png", dpi=300)
    fig.savefig(figdir / "model_pass_by_stage.svg")
    plt.close(fig)


def trajectory_t3_chart(results_root: Path, figdir: Path) -> None:
    """Single public trajectory: duct static setpoint, reference vs AI (task T3)."""
    traj_root = results_root / "trajectories"
    ref_csv = traj_root / "reference" / "T3.csv"
    if not ref_csv.is_file():
        return
    col = "ySet"
    ref_data = read_csv_columns(ref_csv, [col])
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(
        ref_data["time"],
        ref_data[col],
        label="Reference implementation",
        color="#111111",
        linewidth=2.5,
    )
    for child in sorted(traj_root.iterdir()):
        if child.name == "reference" or not (child / "T3.csv").is_file():
            continue
        if "_final" not in child.name:
            continue
        model = child.name.replace("_final", "")
        test_data = read_csv_columns(child / "T3.csv", [col])
        ax.plot(
            test_data["time"],
            test_data[col],
            label=f"{model} (AI)",
            linestyle="--",
            linewidth=1.8,
            alpha=0.9,
            color=MODEL_COLORS.get(model, None),
        )
    ax.set_xlabel("Simulation time (seconds)")
    ax.set_ylabel("Duct static pressure setpoint (Pa)")
    ax.set_title("Task T3 — trim and respond (final AI code vs reference)")
    ax.legend(loc="best")
    fig.tight_layout()
    fig.savefig(figdir / "trajectory_T3.png", dpi=300)
    fig.savefig(figdir / "trajectory_T3.svg")
    plt.close(fig)


def funnel_chart(rows: list[dict], figdir: Path) -> None:
    for kind in ("attempt_0", "final"):
        subset = [r for r in rows if str(r["attempt"]).endswith(kind) and r["attempt"] != "reference"]
        if not subset:
            continue
        rates = []
        for stage in STAGES:
            ok = sum(1 for r in subset if _passed(r["stages"][stage]["status"]))
            rates.append(100.0 * ok / max(len(subset), 1))
        fig, ax = plt.subplots(figsize=(8, 4))
        ax.bar(range(len(STAGES)), rates, color="#2c6b9e")
        ax.set_xticks(range(len(STAGES)), [s.replace("_", "\n") for s in STAGES], rotation=0, fontsize=8)
        ax.set_ylim(0, 105)
        ax.set_ylabel("Pass rate (%)")
        ax.set_title(f"Stage funnel ({kind}) — {len(subset)} task rows")
        fig.tight_layout()
        fig.savefig(figdir / f"funnel_{kind}.png", dpi=300)
        fig.savefig(figdir / f"funnel_{kind}.svg")
        plt.close(fig)


def heatmap(rows: list[dict], figdir: Path) -> None:
    models = sorted(
        {str(r["attempt"]).split("/")[0] for r in rows if r["attempt"] not in ("reference",)}
    )
    tasks = sorted({r["task"] for r in rows})
    if not models:
        return
    data = np.zeros((len(models), len(tasks)))
    for i, model in enumerate(models):
        for j, task in enumerate(tasks):
            finals = [
                r
                for r in rows
                if r["task"] == task
                and str(r["attempt"]) == f"{model}/final"
            ]
            if not finals:
                continue
            row = finals[0]
            score = sum(_passed(row["stages"][s]["status"]) for s in STAGES)
            data[i, j] = score / len(STAGES)
    fig, ax = plt.subplots(figsize=(8, max(3, len(models) * 0.55)))
    im = ax.imshow(data, vmin=0, vmax=1, cmap="RdYlGn", aspect="auto")
    ax.set_xticks(range(len(tasks)), tasks)
    ax.set_yticks(range(len(models)), models)
    ax.set_title("Stage pass fraction (final attempt per task)")
    fig.colorbar(im, ax=ax, label="Pass fraction")
    fig.tight_layout()
    fig.savefig(figdir / "heatmap.png", dpi=300)
    fig.savefig(figdir / "heatmap.svg")
    plt.close(fig)


def repair_chart(figdir: Path, submissions_root: Path) -> None:
    models = []
    iters = []
    for model_dir in sorted(submissions_root.iterdir()):
        if not model_dir.is_dir() or model_dir.name.startswith("_"):
            continue
        total = 0
        for log in sorted(model_dir.glob("T*/log.json")):
            data = json.loads(log.read_text(encoding="utf-8"))
            total += int(data.get("repair_iterations", 0))
        if any(model_dir.glob("T*/log.json")):
            models.append(model_dir.name)
            iters.append(total)
    if not models:
        return
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(models, iters, color="#6b5b95")
    ax.set_ylabel("Σ repair_iterations (per model)")
    ax.set_title("Compiler-feedback repair iterations (from log.json)")
    fig.tight_layout()
    fig.savefig(figdir / "repair_iterations.png", dpi=300)
    fig.savefig(figdir / "repair_iterations.svg")
    plt.close(fig)


def cost_vs_accuracy_chart(rows: list[dict], figdir: Path, submissions_root: Path) -> None:
    """Repair iterations (effort proxy) vs mean final S4 pass fraction per model."""
    models = sorted(
        {str(r["attempt"]).split("/")[0] for r in rows if "/" in str(r["attempt"])}
    )
    repairs: dict[str, int] = {}
    for model_dir in submissions_root.iterdir():
        if not model_dir.is_dir() or model_dir.name.startswith("_"):
            continue
        total = 0
        for log in model_dir.glob("T*/log.json"):
            data = json.loads(log.read_text(encoding="utf-8"))
            total += int(data.get("repair_iterations", 0))
        if any(model_dir.glob("T*/log.json")):
            repairs[model_dir.name] = total
    names: list[str] = []
    accuracy: list[float] = []
    effort: list[int] = []
    for model in models:
        finals = [r for r in rows if str(r["attempt"]) == f"{model}/final"]
        if not finals:
            continue
        acc = sum(_passed(r["stages"]["S4_behavior"]["status"]) for r in finals) / len(
            finals
        )
        names.append(model)
        accuracy.append(acc)
        effort.append(repairs.get(model, 0))
    if not names:
        return
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.scatter(effort, accuracy, s=120, c="#2c6b9e")
    for x, y, label in zip(effort, accuracy, names, strict=True):
        ax.annotate(label, (x, y), textcoords="offset points", xytext=(6, 4), fontsize=8)
    ax.set_xlabel("Σ repair_iterations (from log.json)")
    ax.set_ylabel("Final S4 pass fraction (tasks)")
    ax.set_ylim(-0.05, 1.05)
    ax.set_title("Agent effort proxy vs behavioral accuracy")
    fig.tight_layout()
    fig.savefig(figdir / "cost_vs_accuracy.png", dpi=300)
    fig.savefig(figdir / "cost_vs_accuracy.svg")
    plt.close(fig)


def exportability_bars(rows: list[dict], figdir: Path) -> None:
    models = sorted(
        {str(r["attempt"]).split("/")[0] for r in rows if r.get("exportability")}
    )
    if not models:
        return
    tiers = ("exact", "approximate", "offline_only", "unsupported")
    colors = ("#2c6b9e", "#e8a838", "#c44e52", "#999999")
    totals = {m: {t: 0 for t in tiers} for m in models}
    for row in rows:
        if not str(row["attempt"]).endswith("/final"):
            continue
        model = str(row["attempt"]).split("/")[0]
        exp = row.get("exportability") or {}
        tier_counts = exp.get("mapping_tiers") or {}
        for t in tiers:
            totals[model][t] += int(tier_counts.get(t, 0))
    x = np.arange(len(models))
    bottom = np.zeros(len(models))
    fig, ax = plt.subplots(figsize=(7, 4))
    for t, color in zip(tiers, colors, strict=True):
        vals = [totals[m][t] for m in models]
        ax.bar(x, vals, bottom=bottom, label=t.replace("_", " "), color=color)
        bottom += np.array(vals)
    ax.set_xticks(x, models)
    ax.set_ylabel("CDL block instances (Σ final tasks)")
    ax.set_title("Niagara mapping tiers (S6) — stacked by model")
    ax.legend(loc="upper right", fontsize=8)
    fig.tight_layout()
    fig.savefig(figdir / "exportability_stacked.png", dpi=300)
    fig.savefig(figdir / "exportability_stacked.svg")
    plt.close(fig)


def trajectory_overlays(results_root: Path, figdir: Path) -> None:
    traj_root = results_root / "trajectories"
    if not traj_root.is_dir():
        return
    specs = {
        "T3": ["ySet"],
        "T5": ["ySta"],
    }
    ref_dir = traj_root / "reference"
    for task, columns in specs.items():
        ref_csv = ref_dir / f"{task}.csv"
        if not ref_csv.is_file():
            continue
        ref_data = read_csv_columns(ref_csv, columns)
        fig, ax = plt.subplots(figsize=(8, 3.5))
        ax.plot(ref_data["time"], ref_data[columns[0]], label="reference", color="#111", lw=2)
        for child in sorted(traj_root.iterdir()):
            if child.name == "reference":
                continue
            csv_path = child / f"{task}.csv"
            if not csv_path.is_file():
                continue
            model = child.name.replace("_final", "").replace("_attempt_0", "")
            if "_final" not in child.name and "_attempt_0" not in child.name:
                model = child.name
            try:
                test_data = read_csv_columns(csv_path, columns)
            except (KeyError, ValueError):
                continue
            color = MODEL_COLORS.get(model.split("_")[0], None)
            label = child.name.replace("_", "/")
            ax.plot(
                test_data["time"],
                test_data[columns[0]],
                label=label,
                linestyle="--",
                alpha=0.85,
                color=color,
            )
        ax.set_xlabel("Time (s)")
        ax.set_ylabel(columns[0])
        ax.set_title(f"Trajectory overlay — {task}")
        ax.legend(fontsize=7, ncol=2)
        fig.tight_layout()
        fig.savefig(figdir / f"trajectory_{task}.png", dpi=300)
        fig.savefig(figdir / f"trajectory_{task}.svg")
        plt.close(fig)


def error_cdf(rows: list[dict], figdir: Path) -> None:
    errors: list[float] = []
    for row in rows:
        if row["attempt"] == "reference":
            continue
        det = row["stages"]["S4_behavior"].get("detail", "")
        if row["stages"]["S4_behavior"]["status"] != "pass":
            errors.append(1.0)
            continue
        try:
            metrics = json.loads(det) if det.startswith("{") else {}
        except json.JSONDecodeError:
            metrics = {}
        worst = 0.0
        for spec in metrics.values():
            if isinstance(spec, dict) and "nrmse" in spec:
                worst = max(worst, float(spec["nrmse"]))
            elif isinstance(spec, dict) and "agreement" in spec:
                worst = max(worst, 1.0 - float(spec["agreement"]))
        errors.append(worst if worst > 0 else 0.01)
    if not errors:
        return
    errors = sorted(errors)
    y = np.linspace(0, 1, len(errors))
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.step(errors, y, where="post", color="#2c6b9e")
    ax.set_xlabel("S4 error proxy (1 − agreement or NRMSE)")
    ax.set_ylabel("CDF")
    ax.set_title("Behavioral error CDF (all scored rows)")
    fig.tight_layout()
    fig.savefig(figdir / "error_cdf.png", dpi=300)
    fig.savefig(figdir / "error_cdf.svg")
    plt.close(fig)


def model_summary_pages(rows: list[dict], results_root: Path) -> None:
    models = sorted(
        {str(r["attempt"]).split("/")[0] for r in rows if "/" in str(r["attempt"])}
    )
    models_dir = results_root / "models"
    models_dir.mkdir(parents=True, exist_ok=True)
    for model in models:
        lines = [f"# {model}", ""]
        for attempt in ("attempt_0", "final"):
            subset = [r for r in rows if str(r["attempt"]) == f"{model}/{attempt}"]
            if not subset:
                continue
            passes = sum(
                1
                for r in subset
                if all(_passed(r["stages"][s]["status"]) for s in STAGES)
            )
            lines.append(f"## {attempt}")
            lines.append(f"Full funnel pass: {passes}/{len(subset)} tasks.")
            lines.append("")
            lines.append("| Task | S1–S6 |")
            lines.append("|------|-------|")
            for r in sorted(subset, key=lambda x: x["task"]):
                flags = "".join("✓" if _passed(r["stages"][s]["status"]) else "·" for s in STAGES)
                lines.append(f"| {r['task']} | {flags} |")
            lines.append("")
        (models_dir / f"{model}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _contestant_rows(rows: list[dict]) -> list[dict]:
    return [r for r in rows if r["attempt"] not in ("reference",) and "/" in str(r["attempt"])]


def _aggregate_funnel(rows: list[dict]) -> dict[str, dict[str, int]]:
    """Pass counts per stage for attempt_0 and final (n tasks × 3 models each)."""
    out: dict[str, dict[str, int]] = {}
    for kind in ("attempt_0", "final"):
        subset = [r for r in _contestant_rows(rows) if str(r["attempt"]).endswith(kind)]
        if not subset:
            continue
        n = len(subset)
        out[kind] = {
            "n": n,
            **{s: sum(1 for r in subset if _passed(r["stages"][s]["status"])) for s in STAGES},
        }
    return out


def _model_stage_matrix(rows: list[dict]) -> dict[str, dict[str, dict[str, int]]]:
    """Per model, count tasks passing each stage on final attempt."""
    models = sorted({str(r["attempt"]).split("/")[0] for r in _contestant_rows(rows)})
    matrix: dict[str, dict[str, dict[str, int]]] = {}
    for model in models:
        finals = [r for r in rows if str(r["attempt"]) == f"{model}/final"]
        matrix[model] = {
            s: sum(1 for r in finals if _passed(r["stages"][s]["status"])) for s in STAGES
        }
        matrix[model]["n_tasks"] = len(finals)
    return matrix


def write_report(rows: list[dict], out: Path, lock_path: Path) -> None:
    omc = "1.26.3"
    image_digest = "ghcr.io/bbartling/pybog-toolchain (see toolchain_lock.json)"
    buildings = "14.0.0"
    toolchain_json = lock_path.parents[2] / "pybog-toolchain.json"
    if toolchain_json.is_file():
        meta = json.loads(toolchain_json.read_text(encoding="utf-8"))
        digest = meta.get("image_digest", "")
        if digest:
            image_digest = f"ghcr.io/bbartling/pybog-toolchain@{digest}"
    if lock_path.is_file():
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        omc = (lock.get("base_image") or {}).get("openmodelica", omc)
        prof = lock.get("profiles", {}).get(lock.get("default_profile", "buildings14"), {})
        buildings = (prof.get("libraries") or {}).get("Buildings", {}).get("version", buildings)

    funnel = _aggregate_funnel(rows)
    model_mx = _model_stage_matrix(rows)

    lines = [
        "# Can frontier coding agents author deployable ASHRAE CDL for Niagara?",
        "",
        "## Abstract",
        "",
        "We evaluate three proprietary coding agents (Grok 4.7, Claude Opus 5.6, "
        "Gemini 4 Neon) on six HVAC supervisory control tasks expressed as Modelica "
        "CDL composites. Each submission passes a six-stage engineering funnel grounded "
        "in pybog: OpenModelica static checking, standards-traceable CDL validation, "
        "harness simulation, behavioral equivalence against a reference implementation, "
        "commissioning-policy `.bog` export, and per-block Niagara mapping fidelity. "
        "**n = 1** independent solution path per model per task (initial attempt and one "
        "repair iteration); we report descriptive pass rates only—no inferential statistics.",
        "",
        "## Research questions",
        "",
        "1. **RQ1 (Correctness):** Do agents produce CDL that compiles, validates, and "
        "matches reference I/O behavior under shared bench scenarios?",
        "2. **RQ2 (Deployability):** Do those sequences pass pybog’s commissioning export "
        "and use only stock `kitControl` mappings?",
        "3. **RQ3 (Repair):** Does compiler-feedback repair improve downstream stages, "
        "or primarily syntax?",
        "",
        "## Experimental design",
        "",
        "- **Tasks T1–T6:** Specifications in `tasks/*.md` / `tasks/T*.yaml`; reference "
        f"models in `reference/AIBench/` (Buildings **{buildings}**).",
        "- **Contestants:** Frozen trees in `submissions/{grok-4.7,claude-opus-5-6,gemini-4-neon}/` "
        "with `attempt_0/` and `final/` folders (unchanged from standalone PRs).",
        "- **Harness:** Generated `AIBench.T*n*Bench` drivers (`bench/driver_gen.py`) "
        "exercise each block; behavioral gates in `bench/metrics.py`.",
        "- **Scoring environment:** Linux amd64 pybog toolchain container, "
        f"OpenModelica **{omc}**, image digest `{image_digest}`.",
        "",
        "Submissions are overlaid on the reference package inside a temporary directory "
        "named `AIBench/` (OpenModelica package rule); contestant `package.mo` files are "
        "not edited.",
        "",
        "## Metrics (stages S1–S6)",
        "",
        "| Stage | Operational definition | Pass criterion |",
        "|-------|------------------------|----------------|",
        "| **S1** | `checkModel` on contestant class | OpenModelica PASS |",
        "| **S2** | `translate_cxf` + modelica-json CDL validation | CDL status PASS |",
        "| **S3** | `simulate` bench model to CSV | Simulation PASS, finite rows |",
        "| **S4** | Compare contestant vs reference CSV | Task tolerances in `bench/metrics.py` "
        "(NRMSE / discrete agreement / edge timing) |",
        "| **S5** | `export_bog` with `policy=commissioning` | Archive written, BogCheck-clean |",
        "| **S6** | CDL instance mapping tiers + commissioning import | `commissioning_ok` on CXF; "
        "counts of exact / approximate / simulation-only instances (`bench/exportability.py`; "
        "human term **simulation-only** = coverage table *offline only*) |",
        "",
        "## Aggregate results (descriptive)",
        "",
        "Pass counts across all model×task rows (**not** independent Bernoulli trials; "
        "tasks differ in difficulty). No confidence intervals: **n = 1** trajectory per cell.",
        "",
    ]
    if funnel:
        lines += ["| Stage | attempt_0 pass | final pass |", "|-------|----------------|------------|"]
        for s in STAGES:
            a0 = funnel.get("attempt_0", {})
            fin = funnel.get("final", {})
            lines.append(
                f"| {s} | {a0.get(s, 0)}/{a0.get('n', 0)} | {fin.get(s, 0)}/{fin.get('n', 0)} |"
            )
        lines.append("")
    if model_mx:
        lines += [
            "### Final attempt — tasks passing per stage (of 6 tasks each)",
            "",
            "| Model | S1 | S2 | S3 | S4 | S5 | S6 |",
            "|-------|----|----|----|----|----|-----|",
        ]
        for model, counts in sorted(model_mx.items()):
            n = counts.get("n_tasks", 6)
            lines.append(
                f"| {model} | "
                + " | ".join(f"{counts.get(s, 0)}/{n}" for s in STAGES)
                + " |"
            )
        lines.append("")

    lines += [
        "## Headline findings",
        "",
        "1. **Correct CDL ≠ deployable Niagara (RQ2).** Simulation-only elementary "
        "blocks (`Reals.IntegratorWithReset`, `Logical.TimerAccumulating`, `Logical.Toggle`) "
        "appear in multiple finalists; they validate in Modelica but block commissioning export.",
        "2. **Spec interpretation variance (RQ1).** Behavioral passes coexist with divergent "
        "semantics noted in contestant write-ups (e.g. T3 first trim at **t_on+600 s** vs "
        "**t_on+720 s**; T5 staging overlap; T2 minimum-cycle enforcement; T6 rotation accounting).",
        "3. **Repair lifts compilation more than deployability (RQ3).** Iteration fixes "
        "`checkModel` failures but rarely removes simulation-only block choices.",
        "4. **Compiler reporting bias.** Gemini self-tested on **omc 1.28** (apt); this "
        f"scorecard uses **{omc}** on the pinned digest above.",
        "",
        "## Threats to validity",
        "",
        "- **Construct:** Reference implementations simplify some G36 patterns (T5 `Integers.Stage`; "
        "T6 bench shortens `leadInterval`).",
        "- **Training leakage:** Public G36/CDL corpora overlap task motifs.",
        "- **Single sample:** One stochastic repair trace per model; no inter-run variance.",
        "- **External:** S5–S6 are headless export policy, not live station parse checks.",
        "- **Label ambiguity:** “Offline” in legacy docs means pybog simulation, not a disconnected "
        "Niagara laptop—see `docs/cdl-kitcontrol-glossary.md`.",
        "",
        "## Reproducibility",
        "",
        "```bash",
        "export PYBOG_IN_TOOLCHAIN=1",
        f"# Image: {image_digest}",
        "cd research/ai-modelica-bench",
        "python bench/score.py --submissions submissions --reference ../reference",
        "python bench/report.py",
        "```",
        "",
        "From a host without native OpenModelica, run the same commands inside the pinned "
        "`pybog-toolchain` container (see `docs/toolchain.md`). Artifacts: `results/scores.json`, "
        "`results/scores.csv`, `results/figures/`, `results/models/`.",
        "",
        "## Figures",
        "",
        "| Figure | Path |",
        "|--------|------|",
        "| Stage funnel (final) | `results/figures/funnel_final.png` |",
        "| Model × task heatmap | `results/figures/heatmap.png` |",
        "| Simulation-only stacking | `results/figures/exportability_stacked.png` |",
        "| T3 / T5 trajectories | `results/figures/trajectory_T3.png`, `trajectory_T5.png` |",
        "| S4 error CDF | `results/figures/error_cdf.png` |",
        "",
        "## Full score table",
        "",
        "| Task | Attempt | S1 | S2 | S3 | S4 | S5 | S6 |",
        "|------|---------|----|----|----|----|----|----|",
    ]
    for row in rows:
        st = row["stages"]
        lines.append(
            f"| {row['task']} | {row['attempt']} | "
            + " | ".join(st[s]["status"] for s in STAGES)
            + " |"
        )
    lines.append("")
    lines.append("Per-model summaries: `results/models/*.md`.")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scores", type=Path, default=BENCH / "results" / "scores.json")
    parser.add_argument("--submissions", type=Path, default=BENCH / "submissions")
    parser.add_argument("--results", type=Path, default=BENCH / "results")
    parser.add_argument(
        "--write-report",
        action="store_true",
        help="Regenerate results/REPORT.md from template (default: figures only)",
    )
    args = parser.parse_args()

    rows = load_scores(args.scores)
    figdir = args.results / "figures"
    figdir.mkdir(parents=True, exist_ok=True)

    model_pass_by_stage_chart(rows, figdir)
    trajectory_t3_chart(args.results, figdir)
    model_summary_pages(rows, args.results)
    lock = BENCH.parents[1] / "src" / "bog_builder" / "toolchain_lock.json"
    if args.write_report:
        write_report(rows, args.results / "REPORT.md", lock)
        print(f"Wrote figures under {figdir} and {args.results / 'REPORT.md'}")
    else:
        print(f"Wrote figures under {figdir} (curated REPORT.md unchanged; pass --write-report to overwrite)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())