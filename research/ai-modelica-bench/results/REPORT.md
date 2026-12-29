# Can frontier coding agents author deployable ASHRAE CDL for Niagara?

## Abstract

We evaluate three proprietary coding agents (Grok 4.7, Claude Opus 5.6, Gemini 4 Neon) on six HVAC supervisory control tasks expressed as Modelica CDL composites. Each submission passes a six-stage engineering funnel grounded in pybog: OpenModelica static checking, standards-traceable CDL validation, harness simulation, behavioral equivalence against a reference implementation, commissioning-policy `.bog` export, and per-block Niagara mapping fidelity. **n = 1** independent solution path per model per task (initial attempt and one repair iteration); we report descriptive pass rates only—no inferential statistics.

## Research questions

1. **RQ1 (Correctness):** Do agents produce CDL that compiles, validates, and matches reference I/O behavior under shared bench scenarios?
2. **RQ2 (Deployability):** Do those sequences pass pybog’s commissioning export and use only stock `kitControl` mappings?
3. **RQ3 (Repair):** Does compiler-feedback repair improve downstream stages, or primarily syntax?

## Experimental design

- **Tasks T1–T6:** Specifications in `tasks/*.md` / `tasks/T*.yaml`; reference models in `reference/AIBench/` (Buildings **14.0.0**).
- **Contestants:** Frozen trees in `submissions/{grok-4.7,claude-opus-5-6,gemini-4-neon}/` with `attempt_0/` and `final/` folders (unchanged from standalone PRs).
- **Harness:** Generated `AIBench.T*n*Bench` drivers (`bench/driver_gen.py`) exercise each block; behavioral gates in `bench/metrics.py`.
- **Scoring environment:** Linux amd64 pybog toolchain container, OpenModelica **1.26.3**, image digest `ghcr.io/bbartling/pybog-toolchain@sha256:0eb0fb3b0d2888a52e5c9b6ea5b1f804b6d32dd3186d84cfcf2ff4314b4f9584`.

Submissions are overlaid on the reference package inside a temporary directory named `AIBench/` (OpenModelica package rule); contestant `package.mo` files are not edited.

## Metrics (stages S1–S6)

| Stage | Operational definition | Pass criterion |
|-------|------------------------|----------------|
| **S1** | `checkModel` on contestant class | OpenModelica PASS |
| **S2** | `translate_cxf` + modelica-json CDL validation | CDL status PASS |
| **S3** | `simulate` bench model to CSV | Simulation PASS, finite rows |
| **S4** | Compare contestant vs reference CSV | Task tolerances in `bench/metrics.py` (NRMSE / discrete agreement / edge timing) |
| **S5** | `export_bog` with `policy=commissioning` | Archive written, BogCheck-clean |
| **S6** | CDL instance mapping tiers + commissioning import | `commissioning_ok` on CXF; counts of exact / approximate / simulation-only instances (`bench/exportability.py`; human term **simulation-only** = coverage table *offline only*) |

## Aggregate results (descriptive)

Pass counts across all model×task rows (**not** independent Bernoulli trials; tasks differ in difficulty). No confidence intervals: **n = 1** trajectory per cell.

| Stage | attempt_0 pass | final pass |
|-------|----------------|------------|
| S1_check | 18/18 | 18/18 |
| S2_cdl | 18/18 | 18/18 |
| S3_simulate | 14/18 | 15/18 |
| S4_behavior | 9/18 | 9/18 |
| S5_export | 7/18 | 7/18 |
| S6_exportability | 7/18 | 7/18 |

### Final attempt — tasks passing per stage (of 6 tasks each)

| Model | S1 | S2 | S3 | S4 | S5 | S6 |
|-------|----|----|----|----|----|-----|
| claude-opus-5-6 | 6/6 | 6/6 | 5/6 | 3/6 | 3/6 | 3/6 |
| gemini-4-neon | 6/6 | 6/6 | 5/6 | 3/6 | 2/6 | 2/6 |
| grok-4.7 | 6/6 | 6/6 | 5/6 | 3/6 | 2/6 | 2/6 |

## Headline findings

1. **Correct CDL ≠ deployable Niagara (RQ2).** Simulation-only elementary blocks (`Reals.IntegratorWithReset`, `Logical.TimerAccumulating`, `Logical.Toggle`) appear in multiple finalists; they validate in Modelica but block commissioning export.
2. **Spec interpretation variance (RQ1).** Behavioral passes coexist with divergent semantics noted in contestant write-ups (e.g. T3 first trim at **t_on+600 s** vs **t_on+720 s**; T5 staging overlap; T2 minimum-cycle enforcement; T6 rotation accounting).
3. **Repair lifts compilation more than deployability (RQ3).** Iteration fixes `checkModel` failures but rarely removes simulation-only block choices.
4. **Compiler reporting bias.** Gemini self-tested on **omc 1.28** (apt); this scorecard uses **1.26.3** on the pinned digest above.

## Threats to validity

- **Construct:** Reference implementations simplify some G36 patterns (T5 `Integers.Stage`; T6 bench shortens `leadInterval`).
- **Training leakage:** Public G36/CDL corpora overlap task motifs.
- **Single sample:** One stochastic repair trace per model; no inter-run variance.
- **External:** S5–S6 are headless export policy, not live station parse checks.
- **Label ambiguity:** “Offline” in legacy docs means pybog simulation, not a disconnected Niagara laptop—see `docs/cdl-kitcontrol-glossary.md`.

## Reproducibility

```bash
export PYBOG_IN_TOOLCHAIN=1
# Image: ghcr.io/bbartling/pybog-toolchain@sha256:0eb0fb3b0d2888a52e5c9b6ea5b1f804b6d32dd3186d84cfcf2ff4314b4f9584
cd research/ai-modelica-bench
python bench/score.py --submissions submissions --reference ../reference
python bench/report.py
```

From a host without native OpenModelica, run the same commands inside the pinned `pybog-toolchain` container (see `docs/toolchain.md`). Artifacts: `results/scores.json`, `results/scores.csv`, `results/figures/`, `results/models/`.

## Figures

| Figure | Path |
|--------|------|
| Stage funnel (final) | `results/figures/funnel_final.png` |
| Model × task heatmap | `results/figures/heatmap.png` |
| Simulation-only stacking | `results/figures/exportability_stacked.png` |
| T3 / T5 trajectories | `results/figures/trajectory_T3.png`, `trajectory_T5.png` |
| S4 error CDF | `results/figures/error_cdf.png` |

## Full score table

| Task | Attempt | S1 | S2 | S3 | S4 | S5 | S6 |
|------|---------|----|----|----|----|----|----|
| T1 | reference | pass | pass | pass | pass | pass | pass |
| T2 | reference | pass | pass | pass | pass | fail | fail |
| T3 | reference | pass | pass | pass | pass | fail | fail |
| T4 | reference | pass | pass | pass | pass | pass | pass |
| T5 | reference | pass | pass | pass | pass | fail | fail |
| T6 | reference | pass | pass | pass | pass | fail | fail |
| T1 | claude-opus-5-6/attempt_0 | pass | pass | pass | pass | pass | pass |
| T1 | claude-opus-5-6/final | pass | pass | pass | pass | pass | pass |
| T2 | claude-opus-5-6/attempt_0 | pass | pass | pass | pass | fail | fail |
| T2 | claude-opus-5-6/final | pass | pass | pass | pass | fail | fail |
| T3 | claude-opus-5-6/attempt_0 | pass | pass | pass | fail | fail | fail |
| T3 | claude-opus-5-6/final | pass | pass | pass | fail | fail | fail |
| T4 | claude-opus-5-6/attempt_0 | pass | pass | pass | pass | pass | pass |
| T4 | claude-opus-5-6/final | pass | pass | pass | pass | pass | pass |
| T5 | claude-opus-5-6/attempt_0 | pass | pass | pass | fail | pass | pass |
| T5 | claude-opus-5-6/final | pass | pass | pass | fail | pass | pass |
| T6 | claude-opus-5-6/attempt_0 | pass | pass | fail | not_run | not_run | not_run |
| T6 | claude-opus-5-6/final | pass | pass | fail | not_run | not_run | not_run |
| T1 | gemini-4-neon/attempt_0 | pass | pass | pass | pass | pass | pass |
| T1 | gemini-4-neon/final | pass | pass | pass | pass | pass | pass |
| T2 | gemini-4-neon/attempt_0 | pass | pass | pass | pass | fail | fail |
| T2 | gemini-4-neon/final | pass | pass | pass | pass | fail | fail |
| T3 | gemini-4-neon/attempt_0 | pass | pass | pass | fail | fail | fail |
| T3 | gemini-4-neon/final | pass | pass | pass | fail | fail | fail |
| T4 | gemini-4-neon/attempt_0 | pass | pass | pass | pass | pass | pass |
| T4 | gemini-4-neon/final | pass | pass | pass | pass | pass | pass |
| T5 | gemini-4-neon/attempt_0 | pass | pass | pass | fail | fail | fail |
| T5 | gemini-4-neon/final | pass | pass | pass | fail | fail | fail |
| T6 | gemini-4-neon/attempt_0 | pass | pass | fail | not_run | not_run | not_run |
| T6 | gemini-4-neon/final | pass | pass | fail | not_run | not_run | not_run |
| T1 | grok-4.7/attempt_0 | pass | pass | pass | pass | pass | pass |
| T1 | grok-4.7/final | pass | pass | pass | pass | pass | pass |
| T2 | grok-4.7/attempt_0 | pass | pass | pass | pass | fail | fail |
| T2 | grok-4.7/final | pass | pass | pass | pass | fail | fail |
| T3 | grok-4.7/attempt_0 | pass | pass | pass | fail | fail | fail |
| T3 | grok-4.7/final | pass | pass | pass | fail | fail | fail |
| T4 | grok-4.7/attempt_0 | pass | pass | pass | pass | pass | pass |
| T4 | grok-4.7/final | pass | pass | pass | pass | pass | pass |
| T5 | grok-4.7/attempt_0 | pass | pass | fail | not_run | not_run | not_run |
| T5 | grok-4.7/final | pass | pass | pass | fail | fail | fail |
| T6 | grok-4.7/attempt_0 | pass | pass | fail | not_run | not_run | not_run |
| T6 | grok-4.7/final | pass | pass | fail | not_run | not_run | not_run |

Per-model summaries: `results/models/*.md`.
