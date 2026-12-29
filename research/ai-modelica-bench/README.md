# Can AI write ASHRAE CDL for Niagara?

**What we did.** We asked three frontier coding agents (Grok 4.7, Claude Opus 5.6, Gemini 4 Neon) to implement six HVAC supervisory-control sequences as Modelica CDL blocks in package `AIBench`. Each agent received the same written brief and per-task specs, produced a one-shot (`attempt_0`) and a repaired `final`, then we scored every file on the **pinned pybog OpenModelica toolchain**: compile, CDL validation, bench simulation, behavioral match to a reference implementation, commissioning `.bog` export, and whether every CDL instance maps to stock Niagara `kitControl`.

```mermaid
flowchart LR
  spec["Task spec<br/>tasks/T*.md"]
  ai["AI writes<br/>Modelica CDL"]
  s1["S1 OpenModelica<br/>checkModel"]
  s2["S2 CDL validate<br/>modelica-json"]
  s3["S3 simulate<br/>bench harness"]
  s4["S4 behavior<br/>vs reference CSV"]
  s5["S5 pybog<br/>.bog export"]
  s6["S6 Niagara<br/>mappable?"]
  spec --> ai --> s1 --> s2 --> s3 --> s4 --> s5 --> s6
```

**Full report (methods, prompts, score table, findings):** [results/REPORT.md](results/REPORT.md)

## Results at a glance

| Model | Final: S4 behavior | Final: S5 export | Final: S6 exportability |
|-------|-------------------|------------------|------------------------|
| claude-opus-5-6 | 3/6 tasks | 3/6 | 3/6 |
| grok-4.7 | 3/6 | 2/6 | 2/6 |
| gemini-4-neon | 3/6 | 2/6 | 2/6 |

All models pass **S1–S2** on every task; the funnel tightens on **simulation-only** CDL blocks that validate in Modelica but fail commissioning export.

![Stage pass rates on final submissions](results/figures/funnel_final.png)

*Funnel:* fraction of 18 model×task **final** rows passing each stage. Syntax and CDL validation stay at 100%; export stages drop sharply.

![Pass fraction per model and task (final)](results/figures/heatmap.png)

*Heatmap:* green = all six stages pass for that task; red = early failure. T6 simulation (S3) fails for every model.

![CDL instance mapping tiers summed over final tasks](results/figures/exportability_stacked.png)

*Exportability:* stacked counts of **exact**, **approximate**, **simulation-only**, and **unsupported** CDL instances in finalists (stage S6).

![Duct static setpoint trajectories (T3)](results/figures/trajectory_T3.png)

*T3:* reference vs contestant `ySet` (Pa). Divergent timing/trim logic shows up as separation even when compile passes.

![Chiller stage trajectories (T5)](results/figures/trajectory_T5.png)

*T5:* reference vs contestant `ySta`. Staging hold semantics differ across models.

![Behavioral error proxy CDF](results/figures/error_cdf.png)

*Error CDF:* distribution of S4 error proxy (1 − discrete agreement or NRMSE). Failures pile at 1.0.

![Repair iterations vs S4 pass rate](results/figures/cost_vs_accuracy.png)

*Effort vs accuracy:* x = total `repair_iterations` from `log.json` (token cost was not logged); y = fraction of tasks passing S4 on **final** code.

## Tasks T1–T6 (what agents were asked to build)

Standard orchestration prompt: [tasks/CONTESTANT_BRIEF.md](tasks/CONTESTANT_BRIEF.md). Behavior and I/O below are quoted from the committed specs.

| Task | HVAC sequence | Spec | Class | Inputs → outputs |
|------|---------------|------|-------|------------------|
| **T1** | Outdoor-air cooling enable with hysteresis | [T1_cooling_enable.md](tasks/T1_cooling_enable.md) | `CoolingEnable` | `TOut` (K) → `yEna` |
| **T2** | Pump command with min on/off | [T2_pump_min_on_off.md](tasks/T2_pump_min_on_off.md) | `PumpMinOnOff` | `uReq` → `yPum` |
| **T3** | G36 duct static trim & respond | [T3_duct_static_trim_respond.md](tasks/T3_duct_static_trim_respond.md) | `DuctStaticTrimRespond` | `uDevSta`, `nReq` → `ySet` (Pa) |
| **T4** | Supply-air temperature reset | [T4_supply_air_temp_reset.md](tasks/T4_supply_air_temp_reset.md) | `SupplyAirTempReset` | `TOut`, `uCooDem` → `TSupSet` (K) |
| **T5** | Two-stage chiller staging | [T5_chiller_staging2.md](tasks/T5_chiller_staging2.md) | `ChillerStaging2` | `uPlr`, `uEna` → `ySta` (0–2) |
| **T6** | Lead/lag pump rotation (novel) | [T6_lead_lag_pumps.md](tasks/T6_lead_lag_pumps.md) | `LeadLagPumps` | `uEna`, `uFau1`, `uFau2` → `yPum1`, `yPum2` |

**T1 behavior (excerpt from spec):**

> Set `yEna = true` when `TOut > 291.15` K. Set `yEna = false` when `TOut < 289.15` K. Hold previous value between 289.15 K and 291.15 K.

## Contestant submissions

Frozen trees (unchanged from standalone agent PRs):

| Model | Summary | Final `.mo` files |
|-------|---------|-------------------|
| grok-4.7 | [SUMMARY.md](submissions/grok-4.7/SUMMARY.md) | `submissions/grok-4.7/T*/final/*.mo` |
| claude-opus-5-6 | [SUMMARY.md](submissions/claude-opus-5-6/SUMMARY.md) | `submissions/claude-opus-5-6/T*/final/*.mo` |
| gemini-4-neon | [SUMMARY.md](submissions/gemini-4-neon/SUMMARY.md) | `submissions/gemini-4-neon/T*/final/*.mo` |

Example final paths:

- [grok-4.7/T1/final/CoolingEnable.mo](submissions/grok-4.7/T1/final/CoolingEnable.mo)
- [claude-opus-5-6/T3/final/DuctStaticTrimRespond.mo](submissions/claude-opus-5-6/T3/final/DuctStaticTrimRespond.mo)
- [gemini-4-neon/T6/final/LeadLagPumps.mo](submissions/gemini-4-neon/T6/final/LeadLagPumps.mo)

Side-by-side excerpts for **T1** are in [results/REPORT.md#what-the-ai-produced-t1-coolingenable](results/REPORT.md#what-the-ai-produced-t1-coolingenable).

## Scoring stages (plain language)

| Stage | Meaning |
|-------|---------|
| **S1** | OpenModelica accepts the Modelica class (`checkModel`). |
| **S2** | CDL rules pass after CXF translation (`modelica-json` validation). |
| **S3** | The generated bench model simulates and writes a CSV time series. |
| **S4** | Contestant CSV matches the reference within per-task tolerances. |
| **S5** | `pybog` writes a commissioning-policy `.bog` that headless BogCheck accepts. |
| **S6** | Every CDL block instance is **exact** or **approximate** Niagara mapping—not **simulation-only** / unsupported under commissioning import. |

## How to reproduce

Pinned image: `ghcr.io/bbartling/pybog-toolchain@sha256:0eb0fb3b0d2888a52e5c9b6ea5b1f804b6d32dd3186d84cfcf2ff4314b4f9584` (OpenModelica 1.26.3, Buildings 14.0.0).

```bash
export PYBOG_IN_TOOLCHAIN=1
cd research/ai-modelica-bench
python3 bench/score.py --submissions submissions --reference reference
python3 bench/report.py    # figures only; curated REPORT.md
```

Scores: `results/scores.json`, `results/scores.csv`. Without native OpenModelica, run `score.py` inside the toolchain container ([docs/toolchain.md](../../docs/toolchain.md)).

## Repository layout

| Path | Purpose |
|------|---------|
| `tasks/` | Specs, YAML I/O, [CONTESTANT_BRIEF.md](tasks/CONTESTANT_BRIEF.md) |
| `reference/AIBench/` | Reference Modelica blocks |
| `submissions/` | Agent outputs (`attempt_0/`, `final/`, `log.json`) |
| `bench/score.py` | Six-stage scorer |
| `bench/report.py` | Regenerate `results/figures/` |
| `results/REPORT.md` | Full write-up |

Do not commit site-identifying metadata. Reference models are not contestant submissions.