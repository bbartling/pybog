# Roadmap

This list describes **intended future direction** for pybog. Items are not promises or release commitments.

## Present

The typed `kitControl` wire-sheet builder, automatic converters, analyzer/comparator, and golden-tested examples are in use today. Generated `.bog` files have been validated so far by importing them into Niagara Workbench by hand.

An early CDL (ASHRAE 231) front end is on `develop`: a mapping table (16 exact, 9 approximate, 1 unsupported), a minimal importer for exact elementary blocks, an offline `kitControl` simulator, and bundled parity traces for Add, Greater, and And. See [CDL_COVERAGE.md](CDL_COVERAGE.md).

## Next up

- [ ] **Niagara headless validation** — decode a generated `.bog` under a Niagara runtime and exercise it through a `BTestNgStation` test station.
- [ ] **Composite CDL-JSON import** — ingest full control sequences from CDL-JSON and emit validated Niagara wire sheets (beyond today’s exact elementary blocks).
- [ ] **PID & timers** — match CDL reference semantics for loop controllers, delays, and one-shots (beyond today’s `kitControl` wrappers).
- [ ] **Guideline 36 sequences** — higher-level AHU/VAV patterns, including Trim and Respond, using Guideline 36 examples plus a small custom palette where stock blocks are insufficient.
- [ ] **Simulator parity** — offline stepping of imported logic against published LBNL reference traces, with cross-checks against other open CDL execution engines.
- [ ] **Platform versions** — automate checks on the latest supported Niagara 4.x release, then extend to Niagara 5.
