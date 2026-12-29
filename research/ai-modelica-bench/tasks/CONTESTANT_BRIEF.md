# Standard instruction given to each coding agent

Each contestant (Grok 4.7, Claude Opus 5.6, Gemini 4 Neon — coding agents run in Cursor) received the same brief, plus the per-task spec files linked below.

> You are participating in the **PyBog AI Modelica/CDL benchmark**. For each task **T1–T6**:
>
> 1. Read the task spec in `research/ai-modelica-bench/tasks/T<n>_*.md` (interface, behavior, units).
> 2. Author a **composite CDL block** in Modelica: package **`AIBench`**, class name exactly as in the spec (e.g. `AIBench.CoolingEnable`). Use only **`Buildings.Controls.OBC.CDL`** elementary blocks where possible.
> 3. Save **`attempt_0/`** (first solution) before running the compiler, then iterate with OpenModelica feedback and save **`final/`**.
> 4. Include `package.mo` and the block `.mo` under `submissions/<model-id>/T<n>/attempt_0/` and `.../final/`.
> 5. Record `log.json` with `repair_iterations`, compiler notes, and self-check results.
>
> Do not change the public I/O names or types. SI units. No site-specific identifiers.

Per-task specs (the authoritative “prompt” for behavior):

| Task | Spec file | Modelica class |
|------|-----------|----------------|
| T1 | [T1_cooling_enable.md](T1_cooling_enable.md) | `AIBench.CoolingEnable` |
| T2 | [T2_pump_min_on_off.md](T2_pump_min_on_off.md) | `AIBench.PumpMinOnOff` |
| T3 | [T3_duct_static_trim_respond.md](T3_duct_static_trim_respond.md) | `AIBench.DuctStaticTrimRespond` |
| T4 | [T4_supply_air_temp_reset.md](T4_supply_air_temp_reset.md) | `AIBench.SupplyAirTempReset` |
| T5 | [T5_chiller_staging2.md](T5_chiller_staging2.md) | `AIBench.ChillerStaging2` |
| T6 | [T6_lead_lag_pumps.md](T6_lead_lag_pumps.md) | `AIBench.LeadLagPumps` |

Machine-readable I/O and bench timing: `tasks/T1.yaml` … `tasks/T6.yaml`.