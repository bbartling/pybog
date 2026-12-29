**Migrated from #78 (0.3.0 roadmap) — station qualification and PID gaps**

### Station-verify undemonstrated lowerings (#78 §2)
- [ ] `BooleanSelect` — disposable station: each `select` value vs `inA`/`inB`/…
- [ ] `LoopPoint` disable + `resetIntegral` action slot
- [ ] `NumericDelay` initial output and default update time
- [ ] `Reals.Ramp` active restart and `fallingSlewRate`
- [ ] `NumericSelect` / `Counter` — documented station checks

### PID (#78 §3) — station acceptance
- [ ] **Derivative (`Td`)** — Niagara 4.15+ disposable bench vs hand reference; until pass, no `commissioning` export with active derivative
- [ ] **`PIDWithReset` → `y_reset`** — on reset, output equals `y_reset` for ≥ one scan
- [x] **PI `k ≠ 1` integral scaling** — `examples/station_checks` `pid_k_not_1` (2026-12-13)

**Narrowing merges:** trace columns [#151](https://github.com/bbartling/pybog/pull/151); `--delivery` [#152](https://github.com/bbartling/pybog/pull/152); timer graph [#154](https://github.com/bbartling/pybog/pull/154) / #125.