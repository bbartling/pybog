# AI CDL benchmark — report

**Round 2** (official Buildings G36 references): [../round2/REPORT.md](../round2/REPORT.md)

Each of three coding agents (**Grok 4.7**, **Claude Opus 5.6**, **Gemini 4 Neon**) was given **six HVAC control sequences** to implement as Modelica [CDL](https://obc.lbl.gov/specification/cdl.html) blocks in package `AIBench`. Each **final** submission was scored against a confirmed-working **reference** implementation: compile and validate CDL, run a timed simulation harness, compare outputs to the reference, then attempt a commissioning Niagara `.bog` export with stock `kitControl` mapping.

Scores below use each model’s **`final`** folder only (after compiler-feedback edits). **Pass** / **Fail** per model means pass or fail on that check for that task.

## Tasks and results

| Task | Sequence (plain) | Reference | Grok · Claude · Gemini submissions | Grok | Claude | Gemini |
|------|------------------|-----------|-----------------------------------|------|--------|--------|
| **T1** | Turn cooling on when outdoor air is above 291.15 K and off below 289.15 K, with hysteresis between. | [CoolingEnable.mo](../reference/AIBench/CoolingEnable.mo) | [Grok](../submissions/grok-4.7/T1/final/CoolingEnable.mo) · [Claude](../submissions/claude-opus-5-6/T1/final/CoolingEnable.mo) · [Gemini](../submissions/gemini-4-neon/T1/final/CoolingEnable.mo) | Pass | Pass | Pass |
| **T2** | Run the pump when requested, enforcing at least 300 s on and 180 s off between changes. | [PumpMinOnOff.mo](../reference/AIBench/PumpMinOnOff.mo) | [Grok](../submissions/grok-4.7/T2/final/PumpMinOnOff.mo) · [Claude](../submissions/claude-opus-5-6/T2/final/PumpMinOnOff.mo) · [Gemini](../submissions/gemini-4-neon/T2/final/PumpMinOnOff.mo) | Pass | Pass | Pass |
| **T3** | While the fan is proven, trim duct static pressure down over time and bump it up when enough zones request more (G36-style reset). | [DuctStaticTrimRespond.mo](../reference/AIBench/DuctStaticTrimRespond.mo) | [Grok](../submissions/grok-4.7/T3/final/DuctStaticTrimRespond.mo) · [Claude](../submissions/claude-opus-5-6/T3/final/DuctStaticTrimRespond.mo) · [Gemini](../submissions/gemini-4-neon/T3/final/DuctStaticTrimRespond.mo) | Fail | Fail | Fail |
| **T4** | Reset supply-air temperature setpoint with outdoor air and zone cooling demand, within fixed limits. | [SupplyAirTempReset.mo](../reference/AIBench/SupplyAirTempReset.mo) | [Grok](../submissions/grok-4.7/T4/final/SupplyAirTempReset.mo) · [Claude](../submissions/claude-opus-5-6/T4/final/SupplyAirTempReset.mo) · [Gemini](../submissions/gemini-4-neon/T4/final/SupplyAirTempReset.mo) | Pass | Pass | Pass |
| **T5** | Stage a two-chiller plant up and down from plant load ratio, with minimum hold times after each change. | [ChillerStaging2.mo](../reference/AIBench/ChillerStaging2.mo) | [Grok](../submissions/grok-4.7/T5/final/ChillerStaging2.mo) · [Claude](../submissions/claude-opus-5-6/T5/final/ChillerStaging2.mo) · [Gemini](../submissions/gemini-4-neon/T5/final/ChillerStaging2.mo) | Fail | Fail | Fail |
| **T6** | With the plant enabled, run one lead pump at a time, rotate weekly, and switch on fault (no library template). | [LeadLagPumps.mo](../reference/AIBench/LeadLagPumps.mo) | [Grok](../submissions/grok-4.7/T6/final/LeadLagPumps.mo) · [Claude](../submissions/claude-opus-5-6/T6/final/LeadLagPumps.mo) · [Gemini](../submissions/gemini-4-neon/T6/final/LeadLagPumps.mo) | Fail | Fail | Fail |

**Pass** in the last three columns = simulation output **matches the reference** within bench tolerances ([`bench/metrics.py`](../bench/metrics.py)). Compile failures before simulation count as **Fail**.

Written specs: [CONTESTANT_BRIEF.md](../tasks/CONTESTANT_BRIEF.md); per task [T1](../tasks/T1_cooling_enable.md) · [T2](../tasks/T2_pump_min_on_off.md) · [T3](../tasks/T3_duct_static_trim_respond.md) · [T4](../tasks/T4_supply_air_temp_reset.md) · [T5](../tasks/T5_chiller_staging2.md) · [T6](../tasks/T6_lead_lag_pumps.md).

## Summary by model

| Model | % of tasks that **match the reference** (6 tasks) | % that **export to Niagara** (6 tasks) | Compiles (of 6) | Simulates | Matches reference | Exports to Niagara |
|-------|---------------------------------------------------|----------------------------------------|-----------------|-----------|-------------------|--------------------|
| Grok 4.7 | 50% (3/6) | 33% (2/6) | 6 | 5 | 3 | 2 |
| Claude Opus 5.6 | 50% (3/6) | 50% (3/6) | 6 | 5 | 3 | 3 |
| Gemini 4 Neon | 50% (3/6) | 33% (2/6) | 6 | 5 | 3 | 2 |

**Compiles** = OpenModelica `checkModel` and CDL validation pass. **Simulates** = harness simulation completes. **Matches reference** = same as **Pass** in the task table. **Exports to Niagara** = commissioning `.bog` is written and every CDL block maps to stock `kitControl` (not simulation-only).

![Tasks passed per model at each check](figures/model_pass_by_stage.png)

How many of the six tasks each model’s **final** code passed at each stage (grouped bars).

![Task T3 — duct static setpoint vs reference](figures/trajectory_T3.png)

Example of a **Fail** on behavior: task T3 setpoint (Pa) vs simulation time (s). Black line = reference; dashed = each agent.

---

## Details (short)

**Agents.** Grok 4.7, Claude Opus 5.6, and Gemini 4 Neon in Cursor Cloud Agents; each produced `attempt_0` then `final` under [`submissions/`](../submissions/).

**Toolchain.** OpenModelica 1.26.3, Buildings 14.0.0, Linux image `ghcr.io/bbartling/pybog-toolchain@sha256:0eb0fb3b0d2888a52e5c9b6ea5b1f804b6d32dd3186d84cfcf2ff4314b4f9584`.

**Main finding.** Models often **compile and simulate** but fail **match** (T3, T5, T6) or **export** (T2 and others) when CDL uses blocks that have no Niagara `kitControl` equivalent under commissioning policy.

**T1 sample (all three used hysteresis).** [Grok](../submissions/grok-4.7/T1/final/CoolingEnable.mo), [Claude](../submissions/claude-opus-5-6/T1/final/CoolingEnable.mo), [Gemini](../submissions/gemini-4-neon/T1/final/CoolingEnable.mo) — see agent [SUMMARY](../submissions/grok-4.7/SUMMARY.md) files for repair notes.

**Reproduce.**

```bash
export PYBOG_IN_TOOLCHAIN=1
cd research/ai-modelica-bench
python3 bench/score.py --submissions submissions --reference reference
python3 bench/report.py
```

Machine-readable scores: [scores.json](scores.json). Landing page: [README.md](../README.md). Toolchain Docker notes: [toolchain.md](../../docs/toolchain.md).