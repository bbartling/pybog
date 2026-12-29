Follow-up to #78. Reran `python tools/cxf/corpus.py sweep <obc>/cxf/modelica-buildings` at e86a6e6 against the pinned normalframework/obc 28d8338. The trees represent different populations. A file count, an imported graph, a saved exploratory archive and a runtime pass are separate measures.

| Direct CXF input as supplied | Sequence files | Built | Saved |
|---|---:|---:|---:|
| With .Validation. in class name | 263 | 220 | 6 |
| Other sequences | 106 | 21 | 18 |
| Total | 369 | 241 | 24 |

The 638 files also include 269 non-sequence files. Validation harnesses often contain offline-only signal sources. The 24/369 result is not a production success rate. It also cannot be replaced by the 144/180 pre-flattened G36 result.

- [ ] Run the pinned full input sweep in CI, retain machine-readable per-file reasons and guard against regressions by identity. Publish both populations. Keep the direct ten-sequence fixture tests and eight graph comparisons.
- [ ] Triage 217 non-stock source refusals, 57 missing parameter values, 14 unresolved conditional parameters, 22 duplicate-driver errors, 8 undriven inner outputs, 5 unreadable conditions and 4 missing dependencies. Separate expected refusals from parser faults. Do not suppress real wiring errors.
- [ ] Fix or explicitly diagnose the remaining 18. Start with four Integer/Logical Sources.Validation.TimeTable and TimeTableNegativeStartTime iterable errors, and two SingleZone VAV economizer Modulation Reset source-slot failures. Inspect dimensions, expression resolution, aliases and other one-off errors. Preserve exact failing file and reason.
- [ ] Keep a separate list for the [seven G36 flatten failures](https://github.com/bbartling/pybog/blob/e86a6e6/tools/g36_official/flatten_failures.json). Five multidimensional instances, missing staMat binding and BooleanVectors.index(msk). Regenerate with pinned tools. One-dimensional expansion alone cannot close these.
- [ ] The local replay without peers gave 62 PyBog passes, two known failures (IntegratorWithReset and Derivative) and 11 unverified G36 imports. I then reran those 11 with OBC at the pin. All 11 passed pairwise, consistent with the committed full-run PyBog total of 73 passes and two known failures. Bound the known errors numerically and add independent reference traces for peer-only cases. A regenerated markdown diff and parser agreement cannot prove behavior.

Acceptance requires reproducible counts with reasons, reduced failing fixtures and regression tests for each fix. Keep legitimate refusals visible.


### Triage 2026-12-29
- See scope comment on this issue (refreshed against `develop` after #151/#152).
- Outstanding #78 roadmap items migrated via comments (2026-12-29).
