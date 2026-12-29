# Round 2 contestant brief

You are in the **PyBog AI Modelica/CDL benchmark, Round 2**. Official **ASHRAE Guideline 36** behavior comes from the LBNL **Buildings** library **v14.0.0** (`Buildings.Controls.OBC.ASHRAE.G36.*`), simulated with **OpenModelica 1.26.3** in the pinned `pybog-toolchain` image (see [`../../docs/toolchain.md`](../../docs/toolchain.md) and [`../../pybog-toolchain.json`](../../pybog-toolchain.json)).

## Rules

1. Read each task spec in [`tasks/`](tasks/).
2. Implement a composite CDL block in package **`AIBenchR2`**, with the **exact** class and connector names from the spec.
3. Use only **`Buildings.Controls.OBC.CDL`** elementary blocks. **Do not** `import` / instantiate **`Buildings.Controls.OBC.ASHRAE.G36`** (or copy its Modelica source). That would make the task trivial.
4. **No access** to [`reference/`](reference/) or to Buildings G36 source files during authoring.
5. Save **`attempt_0/`** before the first compiler run, then at most **one** repair iteration using **compiler/CDL feedback only**. Save the repaired code in **`final/`**.
6. Include `package.mo` and the block `.mo` under both attempt folders. Optional `log.json` documents repair count and tool messages.

## Submission layout

```
round2/submissions/<model-id>/T<n>/attempt_0/
round2/submissions/<model-id>/T<n>/final/
```

Use a stable `<model-id>` (for example `claude-sonnet-4.6`). Record the **exact Cursor/API model id** in `log.json` (`model_id` field) for the final report.

## Tasks

| Task | Spec | Modelica class |
|------|------|----------------|
| T1 | [T1_duct_static_trim_respond.md](tasks/T1_duct_static_trim_respond.md) | `AIBenchR2.DuctStaticTrimRespond` |
| T2 | [T2_zone_supply_temperature.md](tasks/T2_zone_supply_temperature.md) | `AIBenchR2.ZoneSupplyTemperature` |
| T3 | [T3_setpoint_time_suppression.md](tasks/T3_setpoint_time_suppression.md) | `AIBenchR2.SetpointTimeSuppression` |
| T4 | [T4_economizer_damper_enable.md](tasks/T4_economizer_damper_enable.md) | `AIBenchR2.EconomizerDamperEnable` |
| T5 | [T5_chiller_stage_up.md](tasks/T5_chiller_stage_up.md) | `AIBenchR2.ChillerStageUp` |
| T6 | [T6_economizer_outdoor_air_cutoff.md](tasks/T6_economizer_outdoor_air_cutoff.md) | `AIBenchR2.EconomizerOutdoorAirCutoff` |
| T7 | [T7_lead_lag_pumps.md](tasks/T7_lead_lag_pumps.md) | `AIBenchR2.LeadLagPumps` (novel; no G36 template) |

Registry (G36 class paths for scoring/reporting only): [`task_registry.yaml`](task_registry.yaml).