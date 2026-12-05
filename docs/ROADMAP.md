# Roadmap

This list describes **intended future direction** for pybog. Items are not promises or release commitments.

- [ ] **CDL-JSON importer** — ingest composite control sequences from CDL-JSON and emit validated Niagara wire sheets.
- [ ] **PID & timers** — match CDL reference semantics for loop controllers, delays, and one-shots (beyond today’s `kitControl` wrappers).
- [ ] **Guideline 36 sequences** — higher-level AHU/VAV patterns, including trim-and-respond, using Guideline 36 examples plus a small custom palette where stock blocks are insufficient.
- [ ] **Simulator parity** — offline stepping of imported logic against published reference simulation traces, with cross-checks against other open CDL execution implementations.
- [ ] **Niagara headless validation** — load a generated `.bog` under a Niagara runtime and exercise it through the platform test framework (e.g. decode graph, run against a `BTestNgStation` test station).
- [ ] **Platform versions** — automate checks on the latest supported Niagara 4.x release, then extend to Niagara 5.

Related work already in progress on stacked branches: initial CDL mapping table, minimal CDL-JSON importer, and bundled trace parity harness ([CDL_COVERAGE.md](CDL_COVERAGE.md)).