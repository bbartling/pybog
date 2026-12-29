Detailed checklist for #78 at e86a6e6. The [Buildings v14.0.0 tree](https://github.com/lbl-srg/modelica-buildings/tree/v14.0.0/Buildings/Controls/OBC/CDL) at ad48324b matches all 132 names in the registry. This scope excludes interface, type, constants, validation and internal base packages. Keep the 12 extra accepted names separate. This is a release-specific library inventory, not certification of the entire language or every possible Modelica sequence.

The [coverage table](https://github.com/bbartling/pybog/blob/e86a6e6/docs/kitcontrol-coverage.md) classifies 39 exact, 65 approximate, 23 offline-only and 5 unmapped. The [65 tracker](https://github.com/bbartling/pybog/blob/e86a6e6/docs/approximate-65.md) contains 32 qualified, 10 partial and 23 open. “Qualified” can be limited to selected parameters and offline evidence. It is not a count of Workbench passes.

## Definition of done

- [ ] Per class and supported parameter range, record accepted ports, defaults, unsupported modes, emitted graph, offline substitute if any, saveability, policy, cited reference, test ID, and outstanding evidence. Show why each refusal is necessary and how to proceed. Distinguish unsupported by this implementation from impossible on Niagara.
- [ ] For each item below, either ship a tested implementation or document a deliberate refusal with an actionable diagnostic, negative test and revisit criterion. Never count a placeholder, dropped assertion or offline substitute as stock equivalence.
- [ ] Automate the v14 census and compare by class identity, not just totals. Generate qualification totals from unique rows. Separate archival decode receipts from station activation, time traces and reference agreement.
- [ ] Prioritize #121, #122, #123, #124 and #125 before a commissioning release. Track direct CXF and composed G36 separately under #126. Keep Python #80 and WASM #117 separate.

## Five unmapped classes

Develop one shape-aware connector representation with dimension checking, 1-based row and column indices, fan-out and deterministic provenance. Until supported keep precise rejection tests.

- [ ] `Reals.MatrixMax` — Matrix input u[nRow, nCol]; the importer has no two-dimensional ports.
- [ ] `Reals.MatrixMin` — Matrix input u[nRow, nCol]; the importer has no two-dimensional ports.
- [ ] `Routing.BooleanVectorReplicator` — Matrix output y[nout, nin]; the importer has no two-dimensional ports.
- [ ] `Routing.IntegerVectorReplicator` — Matrix output y[nout, nin]; the importer has no two-dimensional ports.
- [ ] `Routing.RealVectorReplicator` — Matrix output y[nout, nin]; the importer has no two-dimensional ports.

## 23 offline-only classes

These have no current saveable stock path. For simulation-only sources, consider keeping the test driver outside the controller archive with a documented I/O boundary. Require time, reset, history and range checks as applicable.

- [ ] `Discrete.TriggeredMax` — Offline max /u/ sampled on rising trigger. No stock hold-max block, so the archive cannot be saved.
- [ ] `Discrete.TriggeredMovingMean` — Offline mean of last n trigger samples. No stock sample-history block, so the archive cannot be saved.
- [ ] `Integers.Change` — Offline IntegerChange (y/up/down vs pre_u_start). No stock block holds the previous integer, so the archive cannot be saved.
- [ ] `Integers.OnCounter` — Offline rising-edge counter with y_start reset. kitControl Counter Clear always sets 0 (not y_start), so the archive cannot be saved.
- [ ] `Integers.Sources.Pulse` — Offline integer pulse source (same phase as Reals.Sources.Pulse). No stock source, so the archive cannot be saved.
- [ ] `Integers.Sources.TimeTable` — Offline periodic integer timetable (constant segments). No stock source, so the archive cannot be saved.
- [ ] `Integers.Stage` — Offline staged enable count with hysteresis and holdDuration. kitControl has no stage block, so the archive cannot be saved.
- [ ] `Logical.Proof` — Offline command/feedback proof (yLocFal / yLocTru) with debounce and feedbackDelay. kitControl has no equivalent, so the archive cannot be saved.
- [ ] `Logical.Sources.Pulse` — Boolean pulse source for offline replay (cdl.compose.install_pulse_source).
- [ ] `Logical.Sources.TimeTable` — Offline periodic boolean timetable (constant segments). No stock source, so the archive cannot be saved.
- [ ] `Logical.TimerAccumulating` — Offline accumulated on-time with reset (y / passed). kitControl has no elapsed-time output block, so the archive cannot be saved.
- [ ] `Logical.Toggle` — Offline toggle on rising u with level clear. kitControl has no toggle block, so the archive cannot be saved.
- [ ] `Logical.VariablePulse` — Offline boolean pulse whose width follows u (period / deltaU / minTruFalHol). kitControl has no equivalent, so the archive cannot be saved.
- [ ] `Reals.IntegratorWithReset` — No stock integrator block; offline replay only (cdl.compose.install_integrator_with_reset).
- [ ] `Reals.MovingAverage` — Offline moving average over delta (integral window). kitControl has no signal history block, so the archive cannot be saved.
- [ ] `Reals.Sort` — Offline sorted vector y and 1-based indices yIdx (nin ≤ 10). kitControl has no sort block, so the archive cannot be saved.
- [ ] `Reals.Sources.CalendarTime` — Offline calendar fields (year/month/day/hour/minute/weekDay) from simulation time. kitControl CurrentTime outputs AbsTime instead, so the archive cannot be saved.
- [ ] `Reals.Sources.CivilTime` — Civil time equals simulation time for offline replay (cdl.compose.install_civil_time).
- [ ] `Reals.Sources.Pulse` — Offline real pulse source (amplitude/width/period/shift/offset). No stock table/pulse source, so the archive cannot be saved.
- [ ] `Reals.Sources.Ramp` — Time-based ramp source for offline replay (cdl.compose.install_ramp_source).
- [ ] `Reals.Sources.Sin` — Sine wave source for offline replay (cdl.compose.install_sin_source).
- [ ] `Reals.Sources.TimeTable` — Offline replay source only (single output); no stock table source, so it cannot be saved to a .bog.
- [ ] `Utilities.SunRiseSet` — Offline next sunrise/sunset and sunUp from lat/lon/timZon. kitControl has no solar block, so the archive cannot be saved.

## 23 open approximations

WB means a separate Workbench behavior check with expected and actual values on an explicitly disposable station. Protect stand-ins via the export policy while they differ.

- [ ] `Discrete.FirstOrderHold` — WB: NumericDelay placeholder
- [ ] `Discrete.Sampler` — WB: SampleTrigger offline_substitute
- [ ] `Discrete.TriggeredSampler` — WB: y_start / init
- [ ] `Discrete.UnitDelay` — WB: NumericDelay placeholder
- [ ] `Discrete.ZeroOrderHold` — WB: SampleTrigger offline_substitute
- [ ] `Logical.Change` — WB: OneShot pulse width
- [ ] `Logical.Edge` — WB: OneShot pulse width
- [ ] `Logical.FallingEdge` — WB: pre_in + pulse width
- [ ] `Logical.Latch` — WB: OneShot vs CDL edge
- [ ] `Logical.Pre` — WB: pre_u_start vs BooleanDelay
- [ ] `Logical.Sources.SampleTrigger` — WB: shift/pulse
- [ ] `Logical.Timer` — WB / stock gap: y is cdlSim
- [ ] `Logical.TrueFalseHold` — WB: startup hold
- [ ] `Psychrometrics.DewPoint_TDryBulPhi` — WB: stock Psychrometric vs CDL
- [ ] `Psychrometrics.SpecificEnthalpy_TDryBulPhi` — WB: stock Psychrometric vs CDL
- [ ] `Psychrometrics.WetBulb_TDryBulPhi` — WB: stock Psychrometric vs CDL
- [ ] `Reals.Derivative` — WB: Td scaling
- [ ] `Reals.Hysteresis` — WB: set/hold feedback
- [ ] `Reals.LimitSlewRate` — WB: falling rate
- [ ] `Reals.Modulo` — WB: sign of u2
- [ ] `Reals.PIDWithReset` — WB / stock gap: y_reset
- [ ] `Reals.Ramp` — WB: active restart
- [ ] `Utilities.Assert` — Not exported; commissioning refuse (product decision)

## Ten partial approximations

- [ ] `Integers.Abs` — In-range Abs matches; StatusNumeric does not wrap at 32-bit
- [ ] `Integers.Add` — In-range Add; `INT32_MAX+1` stays 2147483648 (no CDL wrap)
- [ ] `Integers.AddParameter` — In-range u+p; same overflow gap
- [ ] `Integers.MultiSum` — Weighted chain in-range; overflow same as Add
- [ ] `Integers.Multiply` — In-range product; no 32-bit wrap
- [ ] `Integers.Subtract` — In-range difference; no 32-bit wrap
- [ ] `Reals.GreaterThreshold` — h=0 STOCK; h>0 stock loop seeds pre_out (station feedback)
- [ ] `Reals.LessThreshold` — Same as GreaterThreshold
- [ ] `Reals.Line` — Default clamp STOCK; limitBelow/Above=false still blocks
- [ ] `Reals.PID` — PI k≠1 station-checked; **WB Td**

## Recheck the 32 scoped qualifications

Reopen at least the affected domain of Logical.MultiAnd (#123). Check missing parameters in Logical.TrueDelay and Reals.Round (#122). Tag exactly which rows depend on analytic checks, LBNL replay, decoded stock, or an observed station. Preserve the existing evidence for scopes already tested.

`Conversions.BooleanToInteger`, `Conversions.BooleanToReal`, `Conversions.IntegerToReal`, `Conversions.RealToInteger`, `Integers.Equal`, `Integers.Greater`, `Integers.GreaterEqual`, `Integers.GreaterEqualThreshold`, `Integers.GreaterThreshold`, `Integers.Less`, `Integers.LessEqual`, `Integers.LessEqualThreshold`, `Integers.LessThreshold`, `Integers.Max`, `Integers.Min`, `Integers.Sources.Constant`, `Integers.Switch`, `Logical.MultiAnd`, `Logical.MultiOr`, `Logical.Nand`, `Logical.Nor`, `Logical.TrueDelay`, `Reals.AddParameter`, `Reals.Limiter`, `Reals.MultiMax`, `Reals.MultiMin`, `Reals.MultiplyByParameter`, `Reals.Round`, `Reals.Switch`, `Routing.BooleanExtractor`, `Routing.IntegerExtractor`, `Routing.RealExtractor`

## Challenge the 39 exact labels

Require an independent behavioral or algebraic oracle plus port and dimension tests. Include invalid inputs and parameter-dependent variants, especially MatrixGain default dimensions, empty MultiSum, comparison hysteresis and folded routing. A lack of a named LBNL case does not mean no tests exist.

`Logical.And`, `Logical.Not`, `Logical.Or`, `Logical.Sources.Constant`, `Logical.Switch`, `Logical.Xor`, `Reals.Abs`, `Reals.Acos`, `Reals.Add`, `Reals.Asin`, `Reals.Atan`, `Reals.Atan2`, `Reals.Average`, `Reals.Cos`, `Reals.Divide`, `Reals.Exp`, `Reals.Greater`, `Reals.Less`, `Reals.Log`, `Reals.Log10`, `Reals.MatrixGain`, `Reals.Max`, `Reals.Min`, `Reals.MultiSum`, `Reals.Multiply`, `Reals.Sin`, `Reals.Sources.Constant`, `Reals.Sqrt`, `Reals.Subtract`, `Reals.Tan`, `Routing.BooleanExtractSignal`, `Routing.BooleanScalarReplicator`, `Routing.BooleanVectorFilter`, `Routing.IntegerExtractSignal`, `Routing.IntegerScalarReplicator`, `Routing.IntegerVectorFilter`, `Routing.RealExtractSignal`, `Routing.RealScalarReplicator`, `Routing.RealVectorFilter`

## Documentation discrepancies

Eleven approximate integer rows have blank note cells in the generated table. Add the allowed value range, overflow behavior or evidence needed for reclassification in the registry. The coverage generator infers proving archives from documents. Require versioned decode receipts before claiming proved. Align export-policy.md with actual comparison hysteresis, sampler and PI behavior.


### Triage 2026-12-29
- See scope comment on this issue (refreshed against `develop` after #151/#152).
- Outstanding #78 roadmap items migrated via comments (2026-12-29).
