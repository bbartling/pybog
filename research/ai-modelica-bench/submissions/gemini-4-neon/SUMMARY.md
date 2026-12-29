# AI Modelica CDL Benchmark Summary — `gemini-4-neon`

## Verification Environment

- **Compiler**: OpenModelica `omc v1.28.0+cmake` (installed via official OpenModelica apt repository after committing all `attempt_0` files; Docker was not present in the VM).
- **Libraries tested**:
  - `buildings14`: Modelica Standard Library `4.1.0` + Modelica Buildings Library `14.0.0` (pinned in `toolchain/lock.json`)
  - `standard231`: Modelica Standard Library `4.0.0` + Modelica Buildings Library `12.1.0` (pinned in `toolchain/lock.json`)
- **CDL Validator**: `modelica-json` commit `9f6ec3d` (`--validate cdl --elementary -o cxf`).
- **Workflow discipline**: All six `attempt_0` models were written using only `Buildings.Controls.OBC.CDL` elementary block interfaces and committed prior to installing or invoking any compiler. `final/` files are exact copies of `attempt_0/`.

## Per-Task Results

| Task | Model | `attempt_0` Compiled | `translateModel` | `modelica-json --validate cdl` | Simulation Tests | Repair Iterations |
| --- | --- | :---: | :---: | :---: | :---: | ---: |
| T1 | `AIBench.CoolingEnable` | PASS | PASS | PASS | PASS (11 assertions) | 0 |
| T2 | `AIBench.PumpMinOnOff` | PASS | PASS | PASS | PASS (23 assertions) | 0 |
| T3 | `AIBench.DuctStaticTrimRespond` | PASS | PASS | PASS | PASS (32 assertions) | 0 |
| T4 | `AIBench.SupplyAirTempReset` | PASS | PASS | PASS | PASS (11 assertions) | 0 |
| T5 | `AIBench.ChillerStaging2` | PASS | PASS | PASS | PASS (40 assertions) | 0 |
| T6 | `AIBench.LeadLagPumps` | PASS | PASS | PASS | PASS (52 assertions) | 0 |

## Hardest Parts

1. **T3 (`DuctStaticTrimRespond`) — Avoiding a Real algebraic loop in discrete accumulation**:
   `Discrete.TriggeredSampler` has `when trigger then y = u; end when;` without `pre(u)`, so feeding `y + delta` back into `TriggeredSampler.u` creates a Real algebraic loop. Using `Reals.IntegratorWithReset` with a zero derivative input (`u = 0`, `k = 1`, `y_start = 125`) keeps the stored setpoint as a continuous state variable whose `reinit(y, y_reset_in)` evaluates `y_reset_in` cleanly on the prior state without algebraic loops. Pairing `Logical.TrueDelay(delayOnInit=true)` with a `Logical.Pre`-reset `Logical.Timer(t=120)` aligns the 120 s step cadence to the actual end of the 600 s startup delay regardless of when `uDevSta` turns true.
2. **T5 (`ChillerStaging2`) — Hold-time interaction with disable/re-enable and superdense event iteration**:
   Putting `Logical.TrueFalseHold` downstream of the stage-2 latch would mistakenly hold stage 2 across a quick disable/re-enable cycle, violating "stage 1 on enable." Instead, clearing the `Logical.Latch` on `not uEna` guarantees immediate return to stage 0 when disabled and stage 1 on re-enable, while gating `Logical.TrueDelay(900 s, delayOnInit=true)` timers on the current stage plus an explicit 900 s post-change hold timer (reset by `Logical.Change`/`Logical.Edge` through `Logical.Pre`) enforces the 900 s hold after every stage transition without algebraic loops.
3. **T6 (`LeadLagPumps`) — Self-resetting weekly runtime accumulation**:
   Pairing `Logical.TimerAccumulating(t=604800)` with `Logical.Pre` on `passed -> reset` and feeding `passed` into `Logical.Toggle` pauses runtime accumulation when `uEna` is false, toggles cleanly on each 604800 s rising edge, and immediately resets `yAcc` to 0 in the next superdense event iteration.

## Honest Self-Assessment

- **Strengths**: Inspecting the exact `Buildings.Controls.OBC.CDL` elementary block interfaces before authoring `attempt_0` prevented parameter/port mismatches and caught the `TriggeredSampler` algebraic-loop trap up front, yielding 6/6 first-try compiles, translations, strict CDL validations, and passing behavioral simulations across both `buildings14` and `standard231`.
- **Edge-case caveats / design choices worth noting**:
  - **T2 (`PumpMinOnOff`)**: Relies directly on canonical `Logical.TrueFalseHold`. By CDL specification, `TrueFalseHold` initializes `entryTimeTrue`/`entryTimeFalse` at `t = 0`, meaning an initial `uReq = false` at `t = 0` is held false until `t = 180 s` even if `uReq` rises before `180 s`. If a test harness expects no false-hold on cold start prior to the first turn-off, `TrueFalseHold` will differ during `[0, 180 s)`.
  - **T3 (`DuctStaticTrimRespond`)**: Executes the first trim/respond step immediately when the 600 s startup delay expires (`t_on + 600`, then `t_on + 720`, `t_on + 840`, ...). An alternative interpretation waits an additional 120 s step (`t_on + 720`) before the first adjustment. Also, `Reals.IntegratorWithReset` is an offline-only CDL block in PyBog's Niagara `kitControl` coverage table (valid ASHRAE CDL, not stock-exportable to Niagara).
  - **T5 (`ChillerStaging2`)**: Treats the 900 s hold after a stage change concurrently with the 900 s `uPlr` persistence timers (gated on current stage), so if `uPlr > 0.9` immediately upon entering stage 1, stage 2 engages at `t + 900 s` rather than `t + 1800 s`.
  - **T6 (`LeadLagPumps`)**: Accumulates enabled runtime directly on `uEna` and uses combinational fault failover (when a faulted lead pump recovers while still selected as lead, control returns to the lead pump rather than permanently flipping lead state). Also uses `Logical.TimerAccumulating` and `Logical.Toggle` (valid ASHRAE CDL elementary blocks, offline-only in PyBog's Niagara mapping).
  - **Package loading note**: Each `attempt_0/` and `final/` folder includes `package.mo` (`package AIBench`) alongside `<ModelName>.mo` (`within AIBench;`). In OpenModelica, loading `package.mo` directly from a directory not named `AIBench` raises a directory-name mismatch unless copied into an `AIBench/` directory or loaded after declaring `package AIBench`.
