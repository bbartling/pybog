# Can frontier coding agents author deployable ASHRAE CDL for Niagara?

## What we did

Three proprietary coding agents (Grok 4.7, Claude Opus 5.6, Gemini 4 Neon) each implemented six HVAC supervisory-control tasks as Modelica CDL composite blocks (`AIBench.*`). We scored **attempt_0** (first submission) and **final** (after OpenModelica feedback) on the pinned Linux pybog toolchain: static check, CDL validation, harness simulation, CSV comparison to reference logic, commissioning `.bog` export, and per-instance Niagara mapping fidelity. **n = 1** trajectory per model×task; tables are descriptive pass counts, not hypothesis tests.

```mermaid
flowchart LR
  spec["Task spec<br/>tasks/T*.md"]
  ai["AI writes<br/>Modelica CDL"]
  s1["S1 checkModel"]
  s2["S2 CDL validate"]
  s3["S3 simulate"]
  s4["S4 vs reference"]
  s5["S5 .bog export"]
  s6["S6 Niagara<br/>mappable?"]
  spec --> ai --> s1 --> s2 --> s3 --> s4 --> s5 --> s6
```

**Landing page:** [../README.md](../README.md)

## Agent instruction (shared)

Every contestant received [tasks/CONTESTANT_BRIEF.md](../tasks/CONTESTANT_BRIEF.md). Per-task behavior is authoritative in the linked specs below.

## Tasks, prompts, and I/O

### T1 — Cooling enable (`AIBench.CoolingEnable`)

**HVAC:** Economizer/cooling enable from outdoor-air temperature with hysteresis.

**Spec:** [tasks/T1_cooling_enable.md](../tasks/T1_cooling_enable.md) · [tasks/T1.yaml](../tasks/T1.yaml)

**Behavior (quoted):**

> Set `yEna = true` when `TOut > 291.15` K. Set `yEna = false` when `TOut < 289.15` K. Hold previous value between 289.15 K and 291.15 K.

| Direction | Name | Type |
|-----------|------|------|
| Input | `TOut` | Real (K) |
| Output | `yEna` | Boolean |

**Bench:** `AIBench.T1CoolingEnableBench`, 7200 s, 10 s steps; `TOut` from `bench/trajectories.py` (seed `0xA1B001`).

---

### T2 — Pump minimum on/off (`AIBench.PumpMinOnOff`)

**HVAC:** Follow a pump request with anti-short-cycle timing.

**Spec:** [tasks/T2_pump_min_on_off.md](../tasks/T2_pump_min_on_off.md) · [tasks/T2.yaml](../tasks/T2.yaml)

**Behavior (quoted):**

> Follow `uReq` with minimum on time **300 s** and minimum off time **180 s**.

| Direction | Name | Type |
|-----------|------|------|
| Input | `uReq` | Boolean |
| Output | `yPum` | Boolean |

**Bench:** 3600 s; `uReq` seed `0xA1B002`.

---

### T3 — Duct static trim & respond (`AIBench.DuctStaticTrimRespond`)

**HVAC:** ASHRAE Guideline 36–style duct static pressure trim and respond while the fan is proven.

**Spec:** [tasks/T3_duct_static_trim_respond.md](../tasks/T3_duct_static_trim_respond.md) · [tasks/T3.yaml](../tasks/T3.yaml)

**Behavior (quoted parameters):** initial setpoint 125 Pa, min 25 Pa, max 375 Pa; 600 s delay after `uDevSta` true; 120 s steps; ignore 2 requests; trim −12 Pa/step; respond +15 Pa per excess request (cap +32 Pa/step); reset when fan off.

| Direction | Name | Type |
|-----------|------|------|
| Input | `uDevSta` | Boolean |
| Input | `nReq` | Integer |
| Output | `ySet` | Real (Pa) |

**Bench:** 10800 s; seed `0xA1B003`.

---

### T4 — Supply-air temperature reset (`AIBench.SupplyAirTempReset`)

**HVAC:** OAT-based supply-air setpoint reset trimmed by zone cooling demand.

**Spec:** [tasks/T4_supply_air_temp_reset.md](../tasks/T4_supply_air_temp_reset.md) · [tasks/T4.yaml](../tasks/T4.yaml)

**Behavior (quoted):** `TMax` resets from 291.15 K at cold OAT down to 285.95 K at hot OAT; `TSupSet = TMax - uCooDem * (TMax - 285.95)` clipped to **[285.95, 291.15]** K.

| Direction | Name | Type |
|-----------|------|------|
| Input | `TOut` | Real (K) |
| Input | `uCooDem` | Real (0…1) |
| Output | `TSupSet` | Real (K) |

**Bench:** 7200 s; seed `0xA1B004`.

---

### T5 — Two-stage chiller staging (`AIBench.ChillerStaging2`)

**HVAC:** Stage a two-chiller plant from PLR and enable with minimum hold times.

**Spec:** [tasks/T5_chiller_staging2.md](../tasks/T5_chiller_staging2.md) · [tasks/T5.yaml](../tasks/T5.yaml)

**Behavior (quoted):** `ySta = 0` when disabled; stage 1 on enable; stage up at PLR > 0.9 for 900 s; stage down at PLR < 0.4 for 900 s (min stage 1); 900 s hold after any change.

| Direction | Name | Type |
|-----------|------|------|
| Input | `uPlr` | Real |
| Input | `uEna` | Boolean |
| Output | `ySta` | Integer (0…2) |

**Bench:** 14400 s; seed `0xA1B005`.

---

### T6 — Lead/lag pumps (`AIBench.LeadLagPumps`) — novel

**HVAC:** Alternate lead pump weekly; fault failover; no parallel run.

**Spec:** [tasks/T6_lead_lag_pumps.md](../tasks/T6_lead_lag_pumps.md) · [tasks/T6.yaml](../tasks/T6.yaml)

**Behavior (quoted):** When enabled, run exactly one healthy lead; alternate lead every **604800 s** enabled runtime; immediate switch on lead fault; both outputs false if both faulted.

| Direction | Name | Type |
|-----------|------|------|
| Input | `uEna`, `uFau1`, `uFau2` | Boolean |
| Output | `yPum1`, `yPum2` | Boolean |

**Bench:** 1200 s with `leadInterval=120` s in the harness only; contestants must parameterize **604800 s** in the block.

---

## What the AI produced (T1 `CoolingEnable`)

All three finalists used `Reals.Hysteresis` with the specified thresholds; wording and annotations differ.

**grok-4.7** — [submissions/grok-4.7/T1/final/CoolingEnable.mo](../submissions/grok-4.7/T1/final/CoolingEnable.mo)

```modelica
  parameter Real TEna=291.15 ...;
  parameter Real TDis=289.15 ...;
  Buildings.Controls.OBC.CDL.Reals.Hysteresis hys(
    final uLow=TDis,
    final uHigh=TEna)
```

**claude-opus-5-6** — [submissions/claude-opus-5-6/T1/final/CoolingEnable.mo](../submissions/claude-opus-5-6/T1/final/CoolingEnable.mo)

```modelica
  parameter Real TEna(...)=291.15 ...;
  parameter Real TDis(...)=289.15 ...;
protected
  Buildings.Controls.OBC.CDL.Reals.Hysteresis hys(
    final uLow=TDis,
    final uHigh=TEna)
```

**gemini-4-neon** — [submissions/gemini-4-neon/T1/final/CoolingEnable.mo](../submissions/gemini-4-neon/T1/final/CoolingEnable.mo)

```modelica
  parameter Real TLow(...)=289.15 ...;
  parameter Real THigh(...)=291.15 ...;
  Buildings.Controls.OBC.CDL.Reals.Hysteresis hys(
    final uLow=TLow,
    final uHigh=THigh,
    final pre_y_start=false)
```

**All submission roots**

| Model | Path |
|-------|------|
| grok-4.7 | [submissions/grok-4.7/](../submissions/grok-4.7/) ([SUMMARY](../submissions/grok-4.7/SUMMARY.md)) |
| claude-opus-5-6 | [submissions/claude-opus-5-6/](../submissions/claude-opus-5-6/) ([SUMMARY](../submissions/claude-opus-5-6/SUMMARY.md)) |
| gemini-4-neon | [submissions/gemini-4-neon/](../submissions/gemini-4-neon/) ([SUMMARY](../submissions/gemini-4-neon/SUMMARY.md)) |

Each task folder: `T<n>/attempt_0/`, `T<n>/final/`, optional `T<n>/log.json`.

---

## Scoring stages (S1–S6) in plain language

Before the aggregate table: each row is one model×task attempt (18 contestant **final** rows plus reference).

| Stage | Code name | Plain meaning |
|-------|-----------|---------------|
| **S1** | `S1_check` | OpenModelica `checkModel` succeeds on the contestant class. |
| **S2** | `S2_cdl` | CXF translation + `modelica-json` CDL validation pass. |
| **S3** | `S3_simulate` | Bench model simulates to a finite CSV. |
| **S4** | `S4_behavior` | CSV matches reference (discrete agreement, NRMSE, edge timing per `bench/metrics.py`). |
| **S5** | `S5_export` | Commissioning-policy `export_bog` produces a BogCheck-clean archive. |
| **S6** | `S6_exportability` | No blocking **simulation-only** / unsupported instances under commissioning import (`bench/exportability.py`). |

**Environment:** OpenModelica **1.26.3**, Buildings **14.0.0**, image `ghcr.io/bbartling/pybog-toolchain@sha256:0eb0fb3b0d2888a52e5c9b6ea5b1f804b6d32dd3186d84cfcf2ff4314b4f9584`. Contestant trees overlay reference `AIBench/` in a temp directory named `AIBench/` (package-path rule).

## Figures

![Stage funnel (final attempts)](figures/funnel_final.png)

**Funnel (final):** Pass rate across 18 final rows. Compile and CDL stay at 100%; export and mapping stages remove most remaining candidates.

![Stage funnel (attempt_0)](figures/funnel_attempt_0.png)

**Funnel (attempt_0):** Same breakdown for first submissions; repair mostly affects S3 (simulation) rather than S4–S6.

![Model × task heatmap (final)](figures/heatmap.png)

**Heatmap:** Fraction of S1–S6 passed per model and task on **final** code. T6 fails simulation for every model.

![Niagara mapping tier stack](figures/exportability_stacked.png)

**Exportability:** Summed CDL instance counts by mapping tier (exact / approximate / simulation-only / unsupported) across final tasks.

![T3 duct static setpoint trajectories](figures/trajectory_T3.png)

**T3 trajectories:** Reference vs each stored contestant CSV for `ySet`. Large separations indicate spec interpretation differences (trim timing, respond rules).

![T5 chiller stage trajectories](figures/trajectory_T5.png)

**T5 trajectories:** Reference vs contestant `ySta`. Staging overlap and hold semantics drive disagreement.

![S4 behavioral error CDF](figures/error_cdf.png)

**Error CDF:** Empirical CDF of behavioral error proxy; failures cluster at 1.0.

![Repair iterations vs S4 pass rate](figures/cost_vs_accuracy.png)

**Effort vs accuracy:** Total `repair_iterations` per model (token cost not logged) versus fraction of tasks passing S4 on **final** submissions.

![Repair iterations by model](figures/repair_iterations.png)

**Repair count:** Sum of per-task `repair_iterations` from each model’s `log.json` files.

---

## Aggregate results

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

1. **Correct CDL ≠ deployable Niagara.** Valid composites use **simulation-only** elementary blocks (`IntegratorWithReset`, `TimerAccumulating`, `Toggle`) that fail commissioning export (S5/S6) even when simulation succeeds.
2. **Spec interpretation variance.** T3 trim timing (600 s vs 720 s to first trim), T5 staging overlap, T2 min-cycle enforcement, and T6 rotation semantics diverge across models while often still compiling.
3. **Repair helps compile more than export.** Iteration fixes `checkModel` / simulation (e.g. Grok T5) but rarely removes simulation-only block choices.
4. **Compiler reporting bias.** Gemini self-tested on **omc 1.28**; this scorecard uses **1.26.3** on the pinned digest.

## Research questions

1. **RQ1 (Correctness):** Do agents produce CDL that compiles, validates, and matches reference I/O?
2. **RQ2 (Deployability):** Do those sequences pass commissioning export with stock `kitControl` mappings?
3. **RQ3 (Repair):** Does compiler feedback improve downstream stages or mainly syntax?

## Threats to validity

- Reference code simplifies some G36 patterns (T5 `Integers.Stage`; T6 shortened bench interval).
- Public G36/CDL corpora overlap task motifs (training leakage unknown).
- Single repair trace per model; no inter-run variance.
- S5–S6 are headless policy checks, not live Niagara station parse tests.
- Legacy “offline” labels mean **simulation-only** mapping; see `docs/cdl-kitcontrol-glossary.md`.

## How to reproduce

```bash
export PYBOG_IN_TOOLCHAIN=1
# ghcr.io/bbartling/pybog-toolchain@sha256:0eb0fb3b0d2888a52e5c9b6ea5b1f804b6d32dd3186d84cfcf2ff4314b4f9584
cd research/ai-modelica-bench
python3 bench/score.py --submissions submissions --reference reference
python3 bench/report.py
```

Inside Docker without a host OpenModelica install, run `score.py` from the same image with the repo mounted (`docs/toolchain.md`). Artifacts: `results/scores.json`, `results/scores.csv`, `results/figures/`, `results/models/*.md`.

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

Per-model summaries: [models/](models/).