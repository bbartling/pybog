Part of #135. A .mo file that checks/compiles may still express the wrong sequence. A good reference trace can also hide differences in stock Niagara lowering. Example: G36 TimeSuppression's offline reference algorithm matches while the emitted stand-in lacks its timer; current commissioning correctly blocks it. Keep these stages separate.

## Test architecture
- Version human-reviewed sequence requirements independently from generated implementation (inputs/outputs with units, expected states, safety constraints, tolerances, event/timing semantics, parameter ranges). AI may draft tests, but must not silently rewrite pass criteria to make implementation green.
- Run actual OpenModelica reference simulation/test harness from the canonical source with deterministic input traces. Use official LBNL validation cases where applicable; include independent expected tables/assertions and fault cases. Test boundary/equality behavior, initial state, time events, hold/delay, reset, power restart, irregular inputs, sensor quality/staleness, hand/auto/relinquish and equipment-specific interlocks/minimum run/off times. Distinguish simulation time from station wall-clock/scan time.
- Replay the same timestamped input schedules against the lowered implementation: existing offline harness for what it actually models, real Niagara isolated bench for runtime behavior. Compare boolean and discrete transitions exactly with declared timing tolerance; continuous values with justified unit-aware tolerance; report diverged intervals, missing observations and unsupported tests. Do not treat a reference-only offline replay as target validation.
- BogCheck native decode and Application Director link activation are necessary but separate; neither establishes behavior. For licensed station test runner, isolated disposable station only, specific engineer authorization, no production BAS/network writes. For real systems require site bindings, limits, independent safety controls, rollback/priority/relinquishment review and qualified human approval.

## Acceptance
- [x] Baseline: simple thermostat/hysteresis (both initial states and threshold crossings), fan proof/enable or staging sequence and one actual reused G36 sequence that strict target supports.
- [ ] Deliberately wrong but valid Modelica (e.g. reversed action or omitted requirement) fails reference requirements. A known valid-source/bad-lowering case (TimeSuppression) is rejected, not reported green because offline reference matches.
- [ ] Startup, timers, sample times, reset, loss of inputs, recovery and fail-safe/command limit tests appropriate to equipment are traceable to requirement IDs. No arbitrary universal numerical tolerances or claims of safety on fixtures alone.
- [ ] Report per case source simulation, lowering eligibility, BogCheck digest/native runtime version, station trace with actual timestamps/scan, and review status. Missing licensed runtime yields `not_run/unavailable`, not pass; archive hash and source/requirements versions bind evidence.
- [ ] Provide an automated open-source CI path with deterministic tests and a reproducible, documented manual licensed-Niagara bench gate until an isolated runner is available. Real bench results required to earn station-verified label; human/site acceptance never automated.
- [ ] Reusable I/O trace contract for future NF OBC/PLC/WASM/FMU targets; plant response tests with EnergyPlus/BOPTEST optional and labeled separately from controller equivalence. No need to reimplement plant physics in PyBog.

References: [export-policy TimeSuppression example](https://github.com/bbartling/pybog/blob/develop/docs/export-policy.md), [headless validation](https://github.com/bbartling/pybog/blob/develop/docs/headless-validation.md), [ASHRAE 231 resources](https://data.ashrae.org/standard231/). Related #124, #125, #127.


### Triage 2026-12-29
- [x] Engineering requirements resolve driver/controller CSV columns ([#151](https://github.com/bbartling/pybog/pull/151))
- [x] `--delivery` requires reference simulation + functional testing PASS ([#152](https://github.com/bbartling/pybog/pull/152))
- [ ] Licensed Niagara disposable-station equivalence replay (still open)
