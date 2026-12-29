Part of #135. Implement the missing deterministic orchestration above the existing `import_cdl_json`/CXF lowering. Current modelica-json parsing is useful; it is not a required independent OMC check. Make canonical engineering source a reviewable .mo package using pinned CDL.

## Design
1. Select explicit top-level class and parameter set, resolve exact libraries from the toolchain lock.
2. OMC load/check/instantiate (and translate/build/simulate as test plan demands); capture diagnostics, actual models and outputs, not simply subprocess exit status. Enforce types, connection consistency, required parameters, equation balance as applicable, units and supported subset. Fail on errors or relevant unapproved warnings.
3. Independently validate the CDL subset and target profile (Modelica is a superset). Use pinned modelica-json validation appropriate to the chosen version; add checks for unsupported constructs, untrusted imports/external calls, explicit unit conversions, fan-out/drivers, unconnected required inputs, ambiguous parameters and feedback/state semantics where needed. Do not treat schema-valid JSON as sufficient proof.
4. Only after successful reference behavior tests, derive CXF with pinned modelica-json, normalize using existing importer, call commissioning policy, enforce instance-specific lowering fidelity. Do not permit missing provenance, placeholder params, dropped safety asserts, silent substitutions or implicit conversions. Keep traceable mapping from CDL instance to Niagara slots.
5. Build the target artifact from this verified graph. Evidence includes source + dependency hashes, normalized CXF/graph hashes, immutable requirements and test input hashes, compiler checks, traces, importer diagnostics, resulting archive hash and toolchain/profile. Any change invalidates affected downstream evidence.

## Interop
ASHRAE allows CDL or CXF. Retain imported CXF for exchange; qualify only with reproducible matching source or independently validated trusted evidence bound to that graph and profile. No fake provenance, no unverified artifact marked source-verified. Direct Python/JSON authoring can produce clearly exploratory results only.

## Acceptance
- [ ] Real upstream elementary/composite sequence and one minimal authored HVAC model compile through OMC and strict CDL import; archive is reproducibly emitted with complete evidence.
- [ ] Negative fixture set: syntax error, unresolved library/class, unconnected mandatory input, duplicate driver, wrong unit/parameter, non-CDL Modelica operation, invalid/dropped assert, unauthorized extension, reference assertion failure, offline stand-in, stale/missing evidence, and direct Python bypass. Every failing gate emits explicit diagnostics and does not emit a commissioning-candidate artifact.
- [ ] Preserve exact current fidelity rules and link to #78, #124–#127. Make strict validation default for the engineering path; no downgrade of failures when invoked via agent workflow. Test CLI and API, not only helper functions.
- [ ] Evidence state is machine-readable; computed from actual checks. Empty or skipped tests cannot yield pass. Archive sidecar validates hashes against actual files. Mark native-decode/station stages pending independently.
- [ ] Documentation names limitations of OMC checking; compile is structural verification, not proof of HVAC behavior or Niagara semantics.

Refs: [OMC checkModel](https://build.openmodelica.org/Documentation/OpenModelica.Scripting.checkModel.html), [modelica-json CLI validation](https://github.com/lbl-srg/modelica-json), [PyBog importer](https://github.com/bbartling/pybog/blob/develop/src/bog_builder/cdl/importer.py), [PyBog export policy](https://github.com/bbartling/pybog/blob/develop/docs/export-policy.md).
