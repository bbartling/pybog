# Round 2 report specification (owner requirements)

Phase 2 produces [`../results/REPORT.md`](../results/REPORT.md). Every sentence in the public report must trace to a file under `round2/` or committed result artifacts. Use this checklist when writing.

## (1) Contestants: models, dates, attempt policy

The report opens with **exact** AI product names and **API / Cursor model ids** (not marketing nicknames alone), the **scoring run date** (UTC), and the **attempt policy**:

| Claim | Source file |
|-------|-------------|
| Model ids and run date | [`../results/scores.json`](../results/scores.json) field `contestants[]` (filled in Phase 2) and git tag / commit on the merge commit |
| Attempt policy (one `attempt_0`, one repair from compiler feedback only, no reference access) | [`../CONTESTANT_BRIEF.md`](../CONTESTANT_BRIEF.md) |
| Folder layout per model/task | [`../CONTESTANT_BRIEF.md`](../CONTESTANT_BRIEF.md) § Submission layout |

**Wording template (edit ids/dates in Phase 2):**

> Three coding agents competed on Round 2: **&lt;name&gt;** (`&lt;exact-model-id&gt;`), … Scoring used submissions collected on **YYYY-MM-DD (UTC)**. Each model produced `attempt_0` before invoking the compiler, then at most **one** repair iteration using **OpenModelica / CDL validator output only** (no access to `reference/` or Buildings G36 sources).

## (2) Per-task table: submissions + source of truth

One table row per task. Columns (minimum):

| Column | Content |
|--------|---------|
| Task | `T<n>` + one-line engineering description |
| Official G36 block | Fully qualified **Buildings v14.0.0** class (from [`../task_registry.yaml`](../task_registry.yaml)) |
| LBNL documentation | `lbl_help_url` from registry (simulationresearch.lbl.gov v14.0.0 help) |
| Upstream source | `github_tag_url` from registry ( `lbl-srg/modelica-buildings` tag `v14.0.0`) |
| PyBog wrapper | Relative link to [`../reference/AIBenchR2/<Block>.mo`](../reference/AIBenchR2/) |
| Per-model `.mo` | Relative links to `../submissions/<model>/T<n>/final/<Block>.mo` (and `attempt_0` if scored) |
| Pass/fail | From [`../results/scores.json`](../results/scores.json) stage `S4_behavior` |

**Registry is authoritative for class paths and URLs:** [`../task_registry.yaml`](../task_registry.yaml).

Novel task **T7** (`LeadLagPumps`): wrapper is hand-authored CDL; registry marks `g36_class: null` and points to [`../reference/AIBenchR2/LeadLagPumps.md`](../reference/AIBenchR2/LeadLagPumps.md) for the human-checked specification.

## (3) How source of truth is loaded and run

Include a short section titled **“How the source of truth is loaded and run”** with these subsections and file anchors:

### Toolchain pins

| Pin | Source |
|-----|--------|
| OpenModelica **1.26.3**, Buildings **14.0.0**, MSL **4.1.0** | Repo [`../../../../docs/toolchain.md`](../../../../docs/toolchain.md), [`../../../../toolchain/lock.json`](../../../../toolchain/lock.json) |
| Released image digest used for reference traces | [`../results/reference_manifest.json`](../results/reference_manifest.json) → `toolchain.image_digest` (copied from [`../../../../pybog-toolchain.json`](../../../../pybog-toolchain.json) at generation time) |
| Wrapper + bench source hashes | `reference_manifest.json` → `sources_sha256` |

### Wrapper instantiates the official block

Reference blocks live in [`../reference/AIBenchR2/`](../reference/AIBenchR2/). Each file (except `LeadLagPumps.mo`) contains a single inner instance of the registry `g36_class` with `final` parameters listed in the task spec. See inline comments in each wrapper mo.

### Identical stimulus, grid, initialization

| Mechanism | Source |
|-----------|--------|
| Seeded input time tables | [`../bench/trajectories_r2.py`](../bench/trajectories_r2.py) |
| Bench model generation (shared `TimeTable` pattern) | [`../bench/driver_gen_r2.py`](../bench/driver_gen_r2.py) imports helpers from [`../../bench/driver_gen.py`](../../bench/driver_gen.py) |
| `stopTime` / `numberOfIntervals` per task | [`../bench/config.py`](../bench/config.py) → `BENCH_META` |
| Committed reference CSVs | [`../results/trajectories/reference/T<n>.csv`](../results/trajectories/reference/) |

Reference and contestant simulations both compile `AIBenchR2.<Task>Bench` with the contestant block substituted for the wrapper (Phase 2 scorer: [`../bench/score_r2.py`](../bench/score_r2.py), shared stages from [`../../bench/score.py`](../../bench/score.py)).

### Trace comparison

| Output type | Rule | Source |
|-------------|------|--------|
| Real outputs | NRMSE vs span + max absolute error | [`../bench/metrics_r2.py`](../bench/metrics_r2.py) → `TASK_TOLERANCES` |
| Boolean / discrete | Step agreement % + max edge timing error (s) | same |

### Reproduce (copy-paste block)

The report must end with a fenced shell block mirroring [`../README.md`](../README.md) § Reproduce, including:

```bash
export PYBOG_TOOLCHAIN_IMAGE='ghcr.io/bbartling/pybog-toolchain@sha256:<digest-from-reference_manifest.json>'
cd research/ai-modelica-bench/round2
python3 bench/simulate_references.py   # regenerate reference CSVs
python3 bench/score_r2.py --submissions submissions --reference reference
python3 bench/report_r2.py             # Phase 2: writes results/REPORT.md
```

## Figures and numbers

- At most **two** charts; data must come from committed CSVs under [`../results/trajectories/`](../results/trajectories/).
- Pass rates per model: recompute from `scores.json`; do not hand-type percentages.
- Before merge: verify every relative Markdown link with `python3 bench/verify_report_links.py` (Phase 2).

## Round 1 cross-link

After Phase 2 merge, add one line to [`../../README.md`](../../README.md) pointing to [`../results/REPORT.md`](../results/REPORT.md).