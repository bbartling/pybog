# Export policy: pybog simulation vs deployed Niagara behavior

Plain-language terms for technicians: [cdl-kitcontrol-glossary.md](cdl-kitcontrol-glossary.md).

PyBog does two separate things with a CDL sequence:

1. It writes a `.bog` made of stock Niagara blocks (`kitControl`, `control`, `sch`).
2. It replays the sequence in **pybog’s Python CDL simulator** (and OpenModelica upstream) to compare against reference traces.

These are not always the same behavior. For some blocks the archive holds a stock stand-in while the simulator runs the official CDL algorithm. A green simulator result for those blocks says nothing about a **Niagara station** (including a laptop or soft station). The export policy makes that difference visible per block before an archive is delivered.

## Policies

```python
from bog_builder.cdl import import_cdl_json

builder = import_cdl_json(doc)                          # exploratory (default, unchanged behavior)
builder = import_cdl_json(doc, policy="commissioning")  # raises CommissioningExportError
for d in builder.export_diagnostics:
    print(d)
```

| Policy | Emits | Use it for |
|---|---|---|
| `exploratory` (default) | Every mappable block. Findings are on `builder.export_diagnostics`. | Prototyping and review. Existing scripts keep working. |
| `commissioning` | Only sequences with no blocking finding. Otherwise raises `CommissioningExportError` listing every blocking finding at once (`all_diagnostics` holds the non-blocking notes too). | Archives an engineer will load on a station. It refuses known differences only; an accepted archive still needs station validation. |

`allow_approximate=False` is stricter about the mapping table: it accepts only `exact` mappings and now also rejects simulation-only classes at import (for example `Reals.Sources.CivilTime`) instead of letting `save()` fail later. It also checks what each block instance actually lowered to, because some lowerings depend on parameters: `Reals.Greater` or `Reals.Less` with `h > 0` lower to an offline substitute and are rejected in strict mode, while the same blocks with `h = 0` stay stock.

The normal example entry point exposes the same diagnostics:

```bash
python examples/cdl_bogs/build_cdl_bogs.py --policy commissioning --diagnostics-json diag.json
```

## Fidelity levels

Each diagnostic records the Niagara target actually written, a fidelity level, and whether it blocks a commissioning export. Fidelity is computed from the components the importer created for that block instance and from its parameters.

| Fidelity | Meaning | Blocks commissioning |
|---|---|---|
| `stock` | Stock blocks only; the offline replay evaluates those same blocks. | no |
| `initial_condition` | Stock blocks, but the replay seeds an initial value the archive does not carry (for example `TriggeredSampler.y_start`, `Edge.pre_u_start`). | only when the seeded value differs from the stock default |
| `offline_substitute` | The archive holds a stand-in; the offline result comes from a different algorithm (`TimeSuppression`, `Derivative`, psychrometrics, `LimitSlewRate`, `Greater`/`Less` with `h > 0`). | yes |
| `simulation_only` | No stock block exists in PyBog for the class (`cdlSim:*`). `save()` refuses it. | yes |
| `dropped_parameter` | A parameter on this instance changes behavior but is not exported (for example PID `Td` or `controllerType=PID`, `Logical.Pre` with `pre_u_start=true`). | yes |
| `undemonstrated` | Stock blocks that have not been shown equal to the CDL block. Known to differ: `NumericDelay` for `Discrete.Sampler`, `ZeroOrderHold`, `UnitDelay` and `FirstOrderHold` (it is a rate limiter, and `samplePeriod` is not exported). Partly checked on a station: `LoopPoint` for CDL PID (see [PID](#pid)). Unverified: `Modulus` for `Reals.Modulo`, because the kitControl guide does not give the sign of the result for a negative operand; `NumericDelay` behind a `NumericSwitch` for `Reals.Ramp`, because the delay does not restart from `u` when `active` rises and `fallingSlewRate` and `Td` are not exported. `BooleanSelect` for `Routing.BooleanExtractor` was station-checked 2026-12-12 (1 → inA) and may commission. | yes |

Run the command above for the current list of rejected example sequences; it prints the written, rejected and skipped counts on its last line.

These levels describe the export only. They are not evidence of station behavior; see [headless-validation.md](headless-validation.md#what-still-needs-a-station).

## TimeSuppression (first stateful acceptance case)

`Buildings.Controls.OBC.ASHRAE.G36.Generic.TimeSuppression` is exported as one stock `kitControl:GreaterThan`:

| CDL port | Niagara slot | Notes |
|---|---|---|
| `TSet` | `GreaterThan.inA` | |
| `TZon` | `GreaterThan.inB` | |
| `yAftSup` | `GreaterThan.out` | `true` while `TSet > TZon` |
| parameters `chaRat`, `dTHys`, `maxTim`, `samplePeriod` | not exported | used by the offline replay only |

The official block samples the zone-to-setpoint difference when the setpoint changes, holds a suppression timer proportional to that difference (`chaRat`, capped by `maxTim`), and releases with hysteresis `dTHys`. The stand-in has none of that state. The offline replay runs the official algorithm, so its traces match the reference while the archive does not.

**Model time vs station time.** The offline replay advances a model clock by a fixed `dt` per step and samples on that clock. A station runs blocks on its own execution cycle against wall-clock time, so timers such as the suppression duration depend on the station's scan, not on `dt`. A native composition would have to be checked on a station by replaying timestamped inputs, not by the offline replay.

**Status.** No native composition has been demonstrated, so the export guard is the fix: `exploratory` marks `timSup` as a blocking `offline_substitute`, and `commissioning` refuses the sequence. The exploratory archive's wire-sheet note opens its export section with `APPROXIMATION: this wire sheet is NOT equivalent to the CDL sequence` and names the stand-in. A native composition (sample-and-hold of the error on setpoint change, a timer for the suppression duration, and hysteresis on release) needs a station test before it replaces the guard; see the checklist in [headless-validation.md](headless-validation.md#what-still-needs-a-station).

## PID

`Reals.PID`, `PIDWithReset` and `LimPID` export to `kitControl:LoopPoint`. A document that leaves a parameter out gets the CDL default.

| CDL parameter | LoopPoint property | Why |
|---|---|---|
| `k`, `r` (defaults 1, 1) | `proportionalConstant = k / r` | Proportional Constant is output units per unit of error, with no percent-of-span scaling. |
| `Ti` in seconds (default 0.5) | `integralConstant = 60 / Ti` | Integral Constant is in repeats per minute, and the proportional gain already multiplies the integral term, so `k` is not part of it. |
| `reverseActing` (default `true`) | `loopAction`: `true` is Reverse, `false` is Direct | LoopPoint Direct raises the output when the controlled variable is above the setpoint (cooling). CDL `reverseActing = true` raises it when the measurement is below the set point (heating). A LoopPoint with no `loopAction` is Direct, so Direct is left unwritten. |
| `yMin`, `yMax` (defaults 0, 1) | `minimumOutput`, `maximumOutput`, unscaled | See below. |
| `Td`, `controllerType=PD\|PID` | not exported | The guide gives the derivative constant in seconds in one place and in repeats per minute in another, and no station check covers it. |

**Output range.** A LoopPoint with no limits written runs 0 to 100; a CDL PID runs `yMin` to `yMax`, 0 to 1 by default. PyBog writes the CDL limits as they are and does not rescale the gain. `out` then has the units the CDL blocks downstream were written for (a `Line` over 0 to 1, a comparison with 0.05), and because the proportional constant is plain output per error, `KP x (ES + KI x ErrorSum)` with these values is the CDL `k/r x (e + 1/Ti x integral(e))`. The alternative, a 0 to 100 loop, would need the gain multiplied by 100 and every consumer of `out` divided by 100. A point that displays the output as a percentage has to scale it.

**Evidence.** The formulas are from the kitControl guide. Owner station checks on Niagara 4.15:

- Earlier `pid_scaling` (Direct, `k = 1`): proportional and integral units (see [examples/station_checks/README.md](../examples/station_checks/README.md#recorded-result-earlier-archive)).
- 2026-12-12 regenerated `pid_scaling` / `pid_reset` (Workbench packet `bogs-final/wb-punchlist-w-pid`): AD quiet; with SP=15 / CV=20 the PyBog Direct loop tracked the hand-set Ki=1 reference while ramping (~7.79); the limited loop held at 1.0; Reverse and swapped-input Direct both sat at 0.0; linked `resetIntegral` cleared the integral (output ≈ proportional-only while reset held).
- 2026-12-13 `wb-punchlist-w-pid-td` / `pid_k_not_1.bog`: unsaturated gain 2 (SP=15, CV=20) tracked the hand loop with `KP=2`, `KI=1` (`60/Ti`) and differed from the loop that folded `k` into `KI`. Application Director quiet.

**Commissioning.** Stock PI (default `controllerType`), including `k ≠ 1` and an inactive nonzero `Td`, may pass `commissioning` after the 2026-12-12 and 2026-12-13 station checks. Active derivative modes (`PD` / `PID`) still block as `dropped_parameter`. Unsupported enum values (for example `PDI`) block. `Ti ≤ 0` is refused at import for PI/PID. `PIDWithReset` still blocks: the archive can link `ResetIntegral` (station-checked) but that clears integral to zero, not CDL `trigger` → `y_reset`. Anti-windup and execute time vs continuous CDL remain documented caveats.

**Discarded Asserts.** `Utilities.Assert` is never written to the archive. Sequences that still list Assert instances (or record them in flatten `provenance.dropped_asserts`) fail `commissioning` with an `undemonstrated` finding so the report matches what was checked.

## Hysteresis

`Reals.Hysteresis` exports as a stock set/hold loop: `y = Or(u > uHigh, And(y, not (u < uLow)))`. Because `uHigh > uLow` this equals the CDL equation `y = not pre(y) and u > uHigh or pre(y) and u >= uLow`. `GreaterThan` is the set path, `Not(LessThan)` is the reset path into the `And`, and the loop keeps `y` inside the deadband. The offline replay evaluates those same blocks, carrying settled slot values from one step to the next the way station slots keep their values. It matches the LBNL Dymola reference `CDL.Reals.Validation.Hysteresis` on all three instances (both initial states, both starting inside the deadband), see [validation/RESULTS.md](../validation/RESULTS.md).

The loop's memory is the `out` of the `Or`/`And`, which a station starts at false. `pre_y_start=false` is therefore carried (an `initial_condition` note, not blocking). `pre_y_start=true` is not: `y` would start false while `uLow <= u <= uHigh`. That is a blocking `dropped_parameter`, so `commissioning` refuses it. The station behavior of the feedback loop itself is still untested; see [headless-validation.md](headless-validation.md#what-still-needs-a-station).

## Chiller staging example

`examples/cdl_bogs/importer_fixtures/chiller_staging.bog` divides load by unit capacity and clamps the result to 1–4. At 250 tons and 200 tons per unit it outputs 1.25. The output is named `Chiller_Capacity_Demand`: a fractional capacity demand in chiller-equivalents, not a stage count. Turning it into a stage request would need a ceiling and a stage-up/stage-down enable policy (minimum run and off times, proving periods), which the example does not define.
