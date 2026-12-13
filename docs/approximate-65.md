# Approximate-class qualification (65 at 9cdc022)

Baseline from the Codex 0.3.0 review at commit `9cdc022`. Denominator stays **65** even when a class later moves to exact. Do not drop rows to inflate progress.

| Status | Meaning |
| --- | --- |
| open | Documented difference; not yet station- or reference-qualified for in-scope parameters |
| partial | Default or some parameters verified (LBNL / station / analytic); significant gaps remain |
| qualified | In-scope CDL behavior on stock Niagara is evidenced (including needed timing checks) |

**Totals at last update:** qualified **4**/65 · partial **3**/65 · open **58**/65.

Workbench still needed for several timing rows (`TrueDelay` OneShot arm window on station, `TrueFalseHold` startup, `PIDWithReset` nonzero `y_reset`, sampler phase, `Ramp`, `Modulo`). Offline repairs may land first.

| Class | Status | Evidence / blocker |
| --- | --- | --- |
| Conversions.BooleanToInteger | qualified | NumericSwitch + consts; commissioning STOCK; LBNL `boolean_to_integer` 101/101; nondefault integerTrue/False in `test_approximate65_conversions.py` |
| Conversions.BooleanToReal | qualified | Same NumericSwitch lowering; commissioning STOCK; default 0/1 and realTrue/realFalse |
| Conversions.IntegerToReal | qualified | Multiply by NumericConst 1; commissioning STOCK; identity on signed values |
| Conversions.RealToInteger | qualified | Round-half-away composition (n=0); commissioning STOCK; LBNL `real_to_integer` 101/101 |
| Discrete.FirstOrderHold | open | NumericDelay placeholder |
| Discrete.Sampler | open | SampleTrigger offline_substitute |
| Discrete.TriggeredSampler | open | y_start / init offline |
| Discrete.UnitDelay | open | NumericDelay placeholder |
| Discrete.ZeroOrderHold | open | SampleTrigger offline_substitute |
| Integers.Abs | open | numeric overflow |
| Integers.Add | open | numeric overflow |
| Integers.AddParameter | open | numeric overflow |
| Integers.Equal | open | numeric wires |
| Integers.Greater | open | numeric wires |
| Integers.GreaterEqual | open | numeric wires |
| Integers.GreaterEqualThreshold | open | numeric wires |
| Integers.GreaterThreshold | open | numeric wires |
| Integers.Less | open | numeric wires |
| Integers.LessEqual | open | numeric wires |
| Integers.LessEqualThreshold | open | numeric wires |
| Integers.LessThreshold | open | numeric wires |
| Integers.Max | open | numeric wires |
| Integers.Min | open | numeric wires |
| Integers.MultiSum | open | numeric wires |
| Integers.Multiply | open | numeric wires |
| Integers.Subtract | open | numeric wires |
| Integers.Switch | open | NumericSwitch |
| Integers.Sources.Constant | open | NumericConst |
| Logical.Change | open | OneShot pulse width |
| Logical.Edge | open | OneShot pulse width |
| Logical.FallingEdge | open | pre_in seeding blocks commissioning; station pulse checked |
| Logical.Latch | open | OneShot pulse vs CDL edge |
| Logical.MultiAnd | open | chained And |
| Logical.MultiOr | open | chained Or |
| Logical.Nand | open | And+Not |
| Logical.Nor | open | Or+Not |
| Logical.Pre | open | pre_u_start |
| Logical.Timer | open | y needs cdlSim |
| Logical.TrueDelay | partial | cold-start bypass + 1 ms arm window offline; station overlap pending |
| Logical.TrueFalseHold | open | startup hold |
| Logical.Sources.SampleTrigger | open | offline_substitute |
| Psychrometrics.DewPoint_TDryBulPhi | open | stock psychrometrics |
| Psychrometrics.SpecificEnthalpy_TDryBulPhi | open | stock psychrometrics |
| Psychrometrics.WetBulb_TDryBulPhi | open | stock psychrometrics |
| Reals.AddParameter | open | documented approx |
| Reals.Derivative | open | Td scaling |
| Reals.GreaterThreshold | open | hysteresis params |
| Reals.Hysteresis | open | station feedback |
| Reals.LessThreshold | open | hysteresis params |
| Reals.LimitSlewRate | open | falling rate |
| Reals.Limiter | open | composition |
| Reals.Line | open | limitBelow/Above |
| Reals.Modulo | open | sign of u2 |
| Reals.MultiMax | open | chain |
| Reals.MultiMin | open | chain |
| Reals.MultiplyByParameter | open | const multiply |
| Reals.PID | partial | PI k≠1 station-checked; Td/PD/PID still blocked |
| Reals.PIDWithReset | open | y_reset ≠ ResetIntegral 0 |
| Reals.Ramp | open | active restart |
| Reals.Round | open | composition |
| Reals.Switch | open | NumericSwitch |
| Routing.BooleanExtractor | partial | select 1=inA station-checked |
| Routing.IntegerExtractor | open | select clamp |
| Routing.RealExtractor | open | select clamp |
| Utilities.Assert | open | not exported; blocks commissioning |
