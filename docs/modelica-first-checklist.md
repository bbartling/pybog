# Modelica-first toolchain checklist

Status is recorded from commands that were run. `NOT RUN` is not a pass.

## Baseline on `develop` at `892df55`

- `pytest -q`: 1263 passed, 14 skipped. Skips are the optional obc/OCE parity jobs and BogCheck without `NIAGARA_HOME`.
- `ruff check src tests validation run_all_examples.py run_all_playgrounds.py`: passed.
- Package version: 0.3.1.

## Current branch result

- `pytest -q`: 1302 passed, 14 skipped.
- `ruff check src tests toolchain validation run_all_examples.py run_all_playgrounds.py`: passed.
- Package version remains 0.3.1.

## Issues

- [x] #136 toolchain lock and image, local linux/amd64: both profiles passed offline smoke, including `translateModel` compilation and rejection of a valid non-CDL model. The local image inventory lists OpenModelica 1.26.3 and no Niagara runtime. Niagara BogCheck `NOT RUN`. A published digest for this commit is recorded only after the publish job finishes.
- [ ] #137 CLI bootstrap: a wheel installed outside the checkout ran `pybog doctor` and delegated `generate-test-pack` to the local image. `bootstrap` does not pull `latest`. Windows Docker Desktop is `NOT RUN`. PowerShell 7 on Linux ran the path checks. That is not Windows PowerShell 5.1 and not Docker Desktop.
- [ ] #138 verified Modelica front end: `pybog build` records OpenModelica syntax, `translateModel` compilation, CDL validation, and CXF export separately. Compilation applies the same parameters later used for simulation and export, and the compiled parameter values are checked. A valid non-CDL model fails CDL validation. Commissioning approval stays `PENDING`.
- [ ] #139 independent requirements and bench evidence: requirement builds passed for exhaust fan, cooling thermostat, heating and cooling interlock, supply-air reset, fan start delay, occupied cooling setpoint, economizer enable, cooling VAV damper, and the official single-zone return-fan subsequence. `FanProofAlarm` passed its requirement cases and commissioning export refused `Logical.Proof`. `TStart=80` compiled with that value, failed the exhaust-fan cases, and wrote no archive. Niagara bench evidence is `NOT RUN`.
- [ ] #140 agent workflow: `AGENTS.md` and `docs/ai-agent-workflow.md` start engineering work from Modelica CDL and `pybog build`. Direct Python remains a legacy path. Unsupported mappings are not marked qualified.
- [ ] GHCR publish of this commit: waiting on the push workflow. Feature branches must publish `sha-<commit>` only.
- [ ] Niagara BogCheck and station checks: waiting on a licensed Workbench. `NOT RUN`.
- [x] Local image `sha256:a67f09db7f976aab35943901515672be9162b76146b63309673df080016914a9` passed both profile smokes, including compilation and rejection of a valid non-CDL model. The inventory lists 246 Debian packages, OpenModelica 1.26.3, and no Niagara runtime. This local image id is not a GHCR digest.

## Known limits found while qualifying the tools

- A top-level elementary CXF class, such as `Buildings.Controls.OBC.CDL.Reals.Hysteresis`, currently converts to an archive with the connectors and no hysteresis blocks. The smoke test uses the composite `ExhaustFanEnable` sequence instead.
- GitHub source archives are checksummed as downloaded on 2026-12-28. If GitHub changes the archive bytes, the image build fails until the checksum is reviewed.
- linux/amd64 is the platform this image is built for. ARM64 and Windows Docker Desktop are not yet tested.
- The official Guideline 36 economizer enable subsequences are rejected for commissioning because of `Logical.TrueFalseHold`. The full Guideline 36 VAV controllers are not qualified.
