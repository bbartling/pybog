# AI CDL benchmark

**What we did.** Three commercial coding agents (**Grok 4.7**, **Claude Opus 5.6**, **Gemini 4 Neon** — the models we ran in Cursor Cloud Agents) each had to write six HVAC control sequences as Modelica [CDL](https://obc.lbl.gov/specification/cdl.html) blocks (`AIBench` package). Every agent got the same written brief plus six task specs, submitted a first draft (`attempt_0`) and a revised `final` after OpenModelica errors, then we scored the `final` files on pybog’s pinned Linux toolchain: compile, simulate against a test harness, compare outputs to our reference logic, and try exporting a Niagara `.bog`.

```mermaid
flowchart LR
  spec["Task spec<br/>tasks/T*.md"]
  ai["Coding agent<br/>writes .mo CDL"]
  s1["Compiles"]
  s2["Simulates"]
  s3["Matches<br/>reference"]
  s4["Exports to<br/>Niagara"]
  spec --> ai --> s1 --> s2 --> s3 --> s4
```

**Full report:** [results/REPORT.md](results/REPORT.md) (every score, task quotes, code samples, reproduction).

## Results (two charts)

![Tasks passed per model at each check](results/figures/model_pass_by_stage.png)

Each bar is how many of the **six tasks** that model’s **final** code passed. “Compiles” means OpenModelica and CDL validation both succeeded; “Exports to Niagara” means commissioning `.bog` export and stock `kitControl` mapping both succeeded.

![Task T3 — AI vs reference duct static setpoint](results/figures/trajectory_T3.png)

Example behavioral check: task **T3** (duct static trim and respond). The black line is our reference; dashed lines are the three agents’ final simulations. Spread means the agents interpreted the written spec differently even when the code compiled.

| Model | Matches reference (6 tasks) | Exports to Niagara (6 tasks) |
|-------|----------------------------|------------------------------|
| claude-opus-5-6 | 3 | 3 |
| grok-4.7 | 3 | 2 |
| gemini-4-neon | 3 | 2 |

## The six tests (tasks T1–T6)

Shared agent instruction: [tasks/CONTESTANT_BRIEF.md](tasks/CONTESTANT_BRIEF.md). The table links the exact spec files the models read.

| Task | Plain English | Spec | Inputs → outputs |
|------|---------------|------|------------------|
| **T1** | Enable cooling from outdoor air with hysteresis | [T1_cooling_enable.md](tasks/T1_cooling_enable.md) | `TOut` (K) → `yEna` |
| **T2** | Pump on/off with minimum run times | [T2_pump_min_on_off.md](tasks/T2_pump_min_on_off.md) | `uReq` → `yPum` |
| **T3** | Duct static pressure trim & respond (G36-style) | [T3_duct_static_trim_respond.md](tasks/T3_duct_static_trim_respond.md) | `uDevSta`, `nReq` → `ySet` (Pa) |
| **T4** | Supply-air temperature reset vs OAT and demand | [T4_supply_air_temp_reset.md](tasks/T4_supply_air_temp_reset.md) | `TOut`, `uCooDem` → `TSupSet` (K) |
| **T5** | Two-chiller staging vs plant load | [T5_chiller_staging2.md](tasks/T5_chiller_staging2.md) | `uPlr`, `uEna` → `ySta` (0–2) |
| **T6** | Lead/lag pump rotation (no library template) | [T6_lead_lag_pumps.md](tasks/T6_lead_lag_pumps.md) | `uEna`, faults → `yPum1`, `yPum2` |

**T1 spec excerpt (what models were told):**

> Set `yEna = true` when `TOut > 291.15` K. Set `yEna = false` when `TOut < 289.15` K. Hold previous value between 289.15 K and 291.15 K.

[YAML machine-readable I/O](tasks/T1.yaml) for each task: `tasks/T1.yaml` … `tasks/T6.yaml`.

## What the agents submitted

| Model | Notes | Files |
|-------|-------|-------|
| grok-4.7 | [SUMMARY.md](submissions/grok-4.7/SUMMARY.md) | [submissions/grok-4.7/](submissions/grok-4.7/) |
| claude-opus-5-6 | [SUMMARY.md](submissions/claude-opus-5-6/SUMMARY.md) | [submissions/claude-opus-5-6/](submissions/claude-opus-5-6/) |
| gemini-4-neon | [SUMMARY.md](submissions/gemini-4-neon/SUMMARY.md) | [submissions/gemini-4-neon/](submissions/gemini-4-neon/) |

Example finals: [grok T1](submissions/grok-4.7/T1/final/CoolingEnable.mo) · [Claude T3](submissions/claude-opus-5-6/T3/final/DuctStaticTrimRespond.mo) · [Gemini T6](submissions/gemini-4-neon/T6/final/LeadLagPumps.mo).

T1 code excerpts side by side: [results/REPORT.md — T1 samples](results/REPORT.md#t1-code-samples).

## Scoring stages (technical names S1–S6)

| Plain language | Stage | Meaning |
|----------------|-------|---------|
| Compiles | S1 + S2 | OpenModelica `checkModel` and CDL validation |
| Simulates | S3 | Harness model runs and produces a CSV |
| Matches reference | S4 | CSV within tolerances vs reference (`bench/metrics.py`) |
| Exports to Niagara | S5 + S6 | Commissioning `.bog` written **and** CDL blocks map to stock `kitControl` (not simulation-only) |

## How to reproduce

Toolchain image: `ghcr.io/bbartling/pybog-toolchain@sha256:0eb0fb3b0d2888a52e5c9b6ea5b1f804b6d32dd3186d84cfcf2ff4314b4f9584`.

```bash
export PYBOG_IN_TOOLCHAIN=1
cd research/ai-modelica-bench
python3 bench/score.py --submissions submissions --reference reference
python3 bench/report.py
```

See [docs/toolchain.md](../../docs/toolchain.md) to run `score.py` inside Docker. Outputs: `results/scores.json`, `results/figures/`.

## Layout

| Path | Purpose |
|------|---------|
| `tasks/` | Specs and [CONTESTANT_BRIEF.md](tasks/CONTESTANT_BRIEF.md) |
| `reference/AIBench/` | Reference Modelica |
| `submissions/` | Agent `attempt_0/` / `final/` trees |
| `bench/score.py` / `bench/report.py` | Score and refresh the two public charts |
| `results/REPORT.md` | Full write-up |