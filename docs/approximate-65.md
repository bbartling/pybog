# Approximate-class qualification (65 at 9cdc022)

Baseline from the Codex 0.3.0 review at commit `9cdc022`. Denominator stays **65** even when a class later moves to exact. Do not drop rows to inflate progress.

| Status | Meaning |
| --- | --- |
| open | Documented difference; not yet station- or reference-qualified for in-scope parameters |
| partial | Default or some parameters verified (LBNL / station / analytic); significant gaps remain |
| qualified | In-scope CDL behavior on stock Niagara is evidenced (including needed timing checks) |

**Totals at last update:** qualified **32**/65 · partial **10**/65 · open **23**/65.

Station 2026-12-13: `wb-punchlist-w-truedelay-oneshot-overlap` AD quiet / pass (late rise during startup OneShot still waits On Delay). Cold-start bypass was already station-checked.

### Commissioning vs this tracker

`policy=commissioning` refuses **known** archive/offline mismatches (simulation-only, offline substitutes, dropped parameters, undemonstrated stand-ins like Ramp / NumericDelay placeholders). It does **not** mean a class is station-qualified here. Several rows still marked **open** (Edge, Latch, Hysteresis, TriggeredSampler defaults, Timer `passed`-only) can pass commissioning because the archive carries stock blocks the offline sim evaluates — Workbench / LBNL evidence is still required before moving them to qualified.

## Stopped for Workbench

Offline work on this set is done. These rows need a throwaway station (or a product decision, for Assert) before they can move:

| Class | Why station / decision |
| --- | --- |
| Discrete.FirstOrderHold / UnitDelay | NumericDelay is not sample-and-hold; confirm or replace the placeholder |
| Discrete.Sampler / ZeroOrderHold / Logical.Sources.SampleTrigger | MultiVibrator + OneShot pulse vs CDL `samplePeriod` / `shift` |
| Discrete.TriggeredSampler | `y_start` and no-sample-at-init vs NumericLatch |
| Logical.Change / Edge / FallingEdge / Latch | OneShot pulse width vs CDL `edge()` |
| Logical.Pre | BooleanDelay vs `pre_u_start` |
| Logical.Timer | elapsed `y` is `cdlSim` only |
| Logical.TrueFalseHold | start-up hold `pre(y)=u` (`wb-punchlist-w-truefalsehold-startup`) |
| Psychrometrics.* (3) | stock `Psychrometric` vs CDL algorithms (offline_substitute) |
| Reals.Derivative | stock Derivative vs CDL `k*Td` / `Td/Nd` |
| Reals.Hysteresis | set/hold feedback on a station; `pre_y_start=true` |
| Reals.LimitSlewRate | NumericDelay falling rate vs CDL |
| Reals.Modulo | sign of remainder for a negative operand (`wb-punchlist-w-modulo`) |
| Reals.PID | PI is station-checked; **Td / PD / PID** (`wb-punchlist-w-pid-td`) |
| Reals.PIDWithReset | `ResetIntegral` clears to 0, not `trigger` → `y_reset` |
| Reals.Ramp | restart from `u` when `active` rises (`wb-punchlist-w-ramp`) |
| Utilities.Assert | not exported; commissioning refuse is the guard (product decision, not a timer check) |

Workbench punchlist queue: `tools/wb_queue/README.md` and the `packets/` builders (override the working tree with env `BOGS_FINAL`).

| Class | Status | Evidence / blocker |
| --- | --- | --- |
| Conversions.BooleanToInteger | qualified | NumericSwitch + consts; commissioning STOCK; LBNL `boolean_to_integer` 101/101; `test_approximate65_conversions.py` |
| Conversions.BooleanToReal | qualified | Same NumericSwitch lowering; default 0/1 and realTrue/realFalse |
| Conversions.IntegerToReal | qualified | Multiply by NumericConst 1; identity on signed values |
| Conversions.RealToInteger | qualified | Round-half-away (n=0); LBNL `real_to_integer` 101/101 |
| Discrete.FirstOrderHold | open | WB: NumericDelay placeholder |
| Discrete.Sampler | open | WB: SampleTrigger offline_substitute |
| Discrete.TriggeredSampler | open | WB: y_start / init |
| Discrete.UnitDelay | open | WB: NumericDelay placeholder |
| Discrete.ZeroOrderHold | open | WB: SampleTrigger offline_substitute |
| Integers.Abs | partial | In-range Abs matches; StatusNumeric does not wrap at 32-bit |
| Integers.Add | partial | In-range Add; `INT32_MAX+1` stays 2147483648 (no CDL wrap) |
| Integers.AddParameter | partial | In-range u+p; same overflow gap |
| Integers.Equal | qualified | Stock Equal; commissioning STOCK |
| Integers.Greater | qualified | Stock GreaterThan |
| Integers.GreaterEqual | qualified | Stock GreaterThanEqual |
| Integers.GreaterEqualThreshold | qualified | GreaterThanEqual vs NumericConst t |
| Integers.GreaterThreshold | qualified | GreaterThan vs NumericConst t |
| Integers.Less | qualified | Stock LessThan |
| Integers.LessEqual | qualified | Stock LessThanEqual |
| Integers.LessEqualThreshold | qualified | LessThanEqual vs NumericConst t |
| Integers.LessThreshold | qualified | LessThan vs NumericConst t |
| Integers.Max | qualified | Stock Maximum |
| Integers.Min | qualified | Stock Minimum |
| Integers.MultiSum | partial | Weighted chain in-range; overflow same as Add |
| Integers.Multiply | partial | In-range product; no 32-bit wrap |
| Integers.Subtract | partial | In-range difference; no 32-bit wrap |
| Integers.Switch | qualified | NumericSwitch u2→inSwitch |
| Integers.Sources.Constant | qualified | NumericConst k |
| Logical.Change | open | WB: OneShot pulse width |
| Logical.Edge | open | WB: OneShot pulse width |
| Logical.FallingEdge | open | WB: pre_in + pulse width |
| Logical.Latch | open | WB: OneShot vs CDL edge |
| Logical.MultiAnd | qualified | Chained And; nin=3; LBNL `multi_and` |
| Logical.MultiOr | qualified | Chained Or; nin=3; LBNL `multi_or` |
| Logical.Nand | qualified | And+Not truth table; commissioning STOCK |
| Logical.Nor | qualified | Or+Not truth table; commissioning STOCK |
| Logical.Pre | open | WB: pre_u_start vs BooleanDelay |
| Logical.Timer | open | WB / stock gap: y is cdlSim |
| Logical.TrueDelay | qualified | Cold-start bypass + 1 ms OneShot overlap station AD quiet 2026-12-13 |
| Logical.TrueFalseHold | open | WB: startup hold |
| Logical.Sources.SampleTrigger | open | WB: shift/pulse |
| Psychrometrics.DewPoint_TDryBulPhi | open | WB: stock Psychrometric vs CDL |
| Psychrometrics.SpecificEnthalpy_TDryBulPhi | open | WB: stock Psychrometric vs CDL |
| Psychrometrics.WetBulb_TDryBulPhi | open | WB: stock Psychrometric vs CDL |
| Reals.AddParameter | qualified | Add + NumericConst p; LBNL add_parameter |
| Reals.Derivative | open | WB: Td scaling |
| Reals.GreaterThreshold | partial | h=0 STOCK; h>0 stock loop seeds pre_out (station feedback) |
| Reals.Hysteresis | open | WB: set/hold feedback |
| Reals.LessThreshold | partial | Same as GreaterThreshold |
| Reals.LimitSlewRate | open | WB: falling rate |
| Reals.Limiter | qualified | Maximum+Minimum+consts |
| Reals.Line | partial | Default clamp STOCK; limitBelow/Above=false still blocks |
| Reals.Modulo | open | WB: sign of u2 |
| Reals.MultiMax | qualified | Chained Maximum; LBNL multi_max |
| Reals.MultiMin | qualified | Chained Minimum; LBNL multi_min |
| Reals.MultiplyByParameter | qualified | Multiply + NumericConst k |
| Reals.PID | partial | PI k≠1 station-checked; **WB Td** |
| Reals.PIDWithReset | open | WB / stock gap: y_reset |
| Reals.Ramp | open | WB: active restart |
| Reals.Round | qualified | Half-away composition; LBNL round |
| Reals.Switch | qualified | NumericSwitch u2/u1/u3 |
| Routing.BooleanExtractor | qualified | BooleanSelect 1=inA station 2026-12-12; index clamp |
| Routing.IntegerExtractor | qualified | NumericSelect 1=inA (owner); clamp matches CDL |
| Routing.RealExtractor | qualified | Same NumericSelect clamp as IntegerExtractor |
| Utilities.Assert | open | Not exported; commissioning refuse (product decision) |
