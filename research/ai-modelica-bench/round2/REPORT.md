# AI CDL benchmark, round 2

Three Grok models each wrote seven HVAC control sequences in Modelica CDL without seeing the answers. Each sequence was simulated next to the official LBNL Buildings 14.0.0 Guideline 36 block on the same inputs, and passes if its outputs match.

| Task | Reference | Grok 4.5 | Grok 4.6 | Grok 4.7 |
|---|---|---|---|---|
| T1 Duct static trim and respond | [G36 block](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_ASHRAE_G36_Generic_TrimAndRespond.html) | [Pass](submissions/grok-4.5/T1/final/DuctStaticTrimRespond.mo) | [Pass](submissions/grok-4.6/T1/final/DuctStaticTrimRespond.mo) | [Fail](submissions/grok-4.7/T1/final/DuctStaticTrimRespond.mo) |
| T2 Zone supply air temperature | [G36 block](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_ASHRAE_G36_AHUs_SingleZone_VAV_SetPoints_SupplyTemperature.html) | [Pass](submissions/grok-4.5/T2/final/ZoneSupplyTemperature.mo) | [Fail](submissions/grok-4.6/T2/final/ZoneSupplyTemperature.mo) | [Fail](submissions/grok-4.7/T2/final/ZoneSupplyTemperature.mo) |
| T3 Setpoint change time suppression | [G36 block](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_ASHRAE_G36_Generic_TimeSuppression.html) | [Pass](submissions/grok-4.5/T3/final/SetpointTimeSuppression.mo) | [Pass](submissions/grok-4.6/T3/final/SetpointTimeSuppression.mo) | [Fail](submissions/grok-4.7/T3/final/SetpointTimeSuppression.mo) |
| T4 Economizer damper enable | [G36 block](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_ASHRAE_G36_AHUs_MultiZone_VAV_Economizers_Subsequences_Enable.html) | [Fail](submissions/grok-4.5/T4/final/EconomizerDamperEnable.mo) | [Fail](submissions/grok-4.6/T4/final/EconomizerDamperEnable.mo) | [Fail](submissions/grok-4.7/T4/final/EconomizerDamperEnable.mo) |
| T5 Chiller stage up | [G36 block](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_ASHRAE_G36_Plants_Chillers_Staging_SetPoints_Subsequences_Up.html) | [Pass](submissions/grok-4.5/T5/final/ChillerStageUp.mo) | [Pass](submissions/grok-4.6/T5/final/ChillerStageUp.mo) | [Pass](submissions/grok-4.7/T5/final/ChillerStageUp.mo) |
| T6 Economizer high limit cutoff | [G36 block](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_ASHRAE_G36_Generic_AirEconomizerHighLimits.html) | [Pass](submissions/grok-4.5/T6/final/EconomizerOutdoorAirCutoff.mo) | [Pass](submissions/grok-4.6/T6/final/EconomizerOutdoorAirCutoff.mo) | [Pass](submissions/grok-4.7/T6/final/EconomizerOutdoorAirCutoff.mo) |
| T7 Lead/lag pumps (new, no G36 block) | [hand-written](reference/AIBenchR2/LeadLagPumps.mo) | [Fail](submissions/grok-4.5/T7/final/LeadLagPumps.mo) | [Fail](submissions/grok-4.6/T7/final/LeadLagPumps.mo) | [Fail](submissions/grok-4.7/T7/final/LeadLagPumps.mo) |
| **Pass rate** | | **71%** (5/7) | **57%** (4/7) | **29%** (2/7) |

Each Pass or Fail links to the model's final `.mo` file. Claude and Gemini were not run this round.

![Pass rate by model](results/figures/model_behavior_pass_pct.png)

## How it was run

- The answer key is the official G36 block, wrapped with fixed parameters in [`reference/`](reference/AIBenchR2/). The models never saw that folder or the G36 package.
- The scorer runs the reference and each model's block in the same test model with identical inputs, then compares outputs over time (analog within tolerance, booleans by agreement and switching time). Code: [`bench/`](bench/).
- Everything ran in the pinned pybog toolchain image (OpenModelica 1.26.3, Buildings 14.0.0) on 2026-12-29. Raw results: [`scores.json`](results/scores.json).
