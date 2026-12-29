Part of #135. Keep `pip install pybog` fast; OpenModelica is a system/compiler dependency, not a Python wheel dependency. Do not make Python users install a full Modelica toolchain merely to import the library, decode CXF, or work on layout.

## Proposed UX (names illustrative)
```bash
pip install pybog
pybog doctor
pybog bootstrap --backend container --profile buildings14
pybog build MyPackage.MySequence --source MyPackage/package.mo --requirements tests/requirements.yaml --backend container --out build/
```
Alternative direct Docker invocation for zero local Python/Node/Modelica setup, plus `--backend native` for engineers with a matching installed OMC. The bootstrap command detects Docker or OMC, shows resolved profile/image digest, prerequisites, download size if known, and actionable errors. Container pull/setup is an explicit action, not an import-time side effect; no silent installs, upgrades, privileged execution, or untrusted source execution on host. Use an argv subprocess interface, timeouts and clear errors, no shell interpolation.

## Package boundary
- Keep existing Python package and library APIs with a low-level/noncommissioning designation. Maintain `pybog convert` for existing JSON/CXF integrations, explicitly reporting verification level. Add source-oriented `build` command with stricter defaults and trusted compilation/evidence path; migration/deprecation plan if changing existing default.
- Ship schemas, CLI, version compatibility metadata and package data in the PyPI wheel; OMC/Node/modelica-json and pinned libraries in GHCR or an explicitly configured native install. Optional Python extras only for Python-side integration (do not pretend pip installs the compiler).
- Resolve toolchain manifest from released package metadata/compatibility table, no implicit newest image. Missing/mismatched prerequisites fail with a specific remediation; do not silently fall back to unverified direct Python.

## Acceptance
- [x] Fresh Python venv installed from built wheel (outside checkout) can import APIs and run help/doctor without OMC, Node, Docker, internet or hidden repo paths.
- [x] On fresh Windows PowerShell or Linux machine with supported container runtime, documented command generates real Modelica source build and evidence with no manual package assembly. Explicit native path validates the identical lock; qualified output semantics compared between backends.
- [ ] Clean upgrade of PyBog wheel does not silently change Modelica profile/image digest; supported version mismatch fails early; document offline/pre-pull use and toolchain update procedure.
- [ ] No success label/commissioning output for missing compiler, bad pin, failed simulation or missing source verification; JSON diagnostics and meaningful exit statuses. Tests prove manual CXF remains usable but unverified unless evidence is present.
- [ ] Release CI smoke-tests installed PyPI artifact and GHCR artifact as actual users invoke them; docs explain two distribution paths, version matrix, and what is/not included (Niagara license, station test still separate).
