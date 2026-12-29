## Goal
Make the next major PyBog architecture **Modelica/CDL-first for all authored control logic**, with the compiler pipeline enforcing the evidence chain rather than merely recommending that an AI use CDL. Keep Python as the deterministic lowering/serialization backend, not a competing authoring language for engineering-mode controllers.

Today v0.3.x supports direct BogFolderBuilder Python, handwritten CDL-JSON, and Modelica → modelica-json/CXF. The first two can bypass source-level OpenModelica verification; the CLI defaults to exploratory, and BogCheck only decodes the archive. See [agent workflow](https://github.com/bbartling/pybog/blob/develop/docs/ai-agent-workflow.md), [CLI](https://github.com/bbartling/pybog/blob/develop/src/bog_builder/cli.py), [export policy](https://github.com/bbartling/pybog/blob/develop/docs/export-policy.md), [headless validation](https://github.com/bbartling/pybog/blob/develop/docs/headless-validation.md).

## Proposed end-to-end pipeline
```text
Human specifies requirements + constraints
  → agent authors/reuses Modelica CDL (.mo)
  → pinned OpenModelica check/instantiate
  → CDL subset + target profile checks
  → OpenModelica reference simulation + independent requirements tests
  → pinned modelica-json → CXF
  → normalized CDL graph / commissioning import
  → deterministic Python backend → Baja XML → .bog
  → BogCheck (native decode)
  → Niagara isolated bench behavior replay
  → engineer reviews bindings, safety and commissioning authorization
```

Make the end-user experience conversational: the agent generates the .mo package, executes the reproducible checks via one command, iterates on diagnostic output, and delivers the artifacts. Users do not need to hand-write Modelica or install a stack manually. They must still be able to inspect source, requirements, diagnostics, and evidence. **No automatic deployment or production writes.**

## Decisions
- Engineering mode defaults fail-closed, with no route around source-level verification by directly authoring Python, XML, or loose JSON. Direct Python builder remains a backend and explicitly exploratory/legacy/tooling interface; do not imply verification it has not earned.
- Standard CDL elementary/composite classes first, reuse official G36 where suitable. Extensions are explicit, versioned, tested mappings, never arbitrary Modelica behavior passed off as a stock Niagara block.
- Interchange CXF remains supported (ASHRAE 231 permits it); imports without matching source/evidence are exploratory or explicitly unverified. Retain existing compatibility for library and research workflows; do not confuse import success with commissioning approval.
- One toolchain lock and reproducible Linux container via GHCR. Native OpenModelica path optional, especially Windows. Keep PyPI lightweight and useful, with a documented optional toolchain/bootstrap CLI.
- Preserve the existing stock kitControl target and current evidence gates; no claim of standard conformance or field validation solely because a file compiles or decodes.

## Acceptance / release gates
- [x] Every engineering-mode build produces versioned source, a machine-readable requirement/test manifest, Modelica diagnostics, CXF, lowering/fidelity report, .bog (only when gates pass), and evidence with hashes of source, graph, binary archive and toolchain.
- [x] A clean checkout or published image builds a real CDL example and runs reference tests without manual dependency assembly; CI proves positive and negative paths.
- [x] Unsupported mapping, failed requirement, missing source evidence, unapproved warning, stale evidence, or dropped assertion prevents a commissioning-candidate archive; no alternate Python route receives the same verified designation.
- [ ] Separately expose source-verified, target-export-eligible, native-decode-verified, station-behavior-verified, and human/site-accepted statuses. Unknown/skipped is not pass.
- [ ] Show a complete simple thermostat/hysteresis reference test and one realistic HVAC sequence from source through a throwaway Niagara station with recorded timing, bounds and edge-case results; manual licensed verification acceptable initially.
- [ ] Release/upgrade documentation and backwards compatibility strategy for PyPI and GHCR; independent review before changing defaults.

## Related existing work
#78, #127 (block coverage); #126 (CXF corpus); #124 (native decode audit); #125 (timer/feedback); #80 and #117 (potential Python/WASM output targets, not alternate verified authoring). Coordinate rather than reopen closed work. This is a roadmap, not authorization to publish or deploy a new release.

References: [ASHRAE 231](https://data.ashrae.org/standard231/), [LBNL CDL specification](https://obc.lbl.gov/specification/cdl.html), [modelica-json](https://github.com/lbl-srg/modelica-json).

## Work breakdown / dependency order
- [x] #136 — Toolchain lock and reproducible GHCR image (start here; settle exact upstream versions and validation commands).
- [x] #137 — PyPI/native/container bootstrap and CLI (coordinate with #136 and #138; installed artifact smoke test).
- [x] #138 — Mandatory verified Modelica/CDL front end and provenance (uses #136, owns strict build gating; integrate #139).
- [x] #139 — Independent reference requirements, Niagara target trace equivalence and licensed bench evidence (can develop alongside #138; must gate verified status).
- [x] #140 — Agent workflow, extension qualification and legacy boundary (after strict build contract; do not supersede existing coverage tracking).

Recommended first vertical slice: one small standard CDL heating/cooling or fan-enable model in the pinned toolchain image, reference scenario and deliberate failure, strict CXF-to-BOG lowering, artifact evidence and fresh PyPI/OCI consumer test. Only after it works, expand to G36, extensions and other targets. Keep all deployment/field approval separate.
