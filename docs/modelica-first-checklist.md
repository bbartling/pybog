# Modelica-first toolchain checklist

Status is recorded from commands that were run. `NOT RUN` is not a pass.

## Baseline on `develop` at `892df55`

- `pytest -q`: 1263 passed, 14 skipped. Skips are the optional obc/OCE parity jobs and BogCheck without `NIAGARA_HOME`.
- `ruff check src tests validation run_all_examples.py run_all_playgrounds.py`: passed.
- Package version: 0.3.1.

## 0.4.0

The [release manifest](../pybog-toolchain.json) identifies the compiler used for the 0.4.0 Windows package and the example bench pack. The entries below describe previous development builds. They do not establish Niagara compatibility.

## Earlier development results

- `pytest -q`: 1311 passed, 14 skipped.
- `ruff check src tests toolchain validation run_all_examples.py run_all_playgrounds.py`: passed.
- The development baseline reported 0.3.1. The Modelica-first release is 0.4.0.

## Issues

- [x] #136 toolchain lock and image, local linux/amd64: both profiles passed offline smoke, including `translateModel` compilation and rejection of a valid non-CDL model. The local image inventory lists OpenModelica 1.26.3 and no Niagara runtime. Niagara BogCheck `NOT RUN`. The published digest for `d7d7919` is recorded below.
- [ ] #137 CLI bootstrap: a wheel installed outside the checkout ran `pybog doctor` and delegated `generate-test-pack`. `bootstrap` does not pull `latest`. GitHub-hosted Windows Server 2025 ran the launcher checks on Windows PowerShell 5.1 and PowerShell 7. Those runners reported Docker Linux containers unavailable. Windows Docker Desktop is `NOT RUN`.
- [ ] #138 verified Modelica front end: `pybog build` records OpenModelica syntax, `translateModel` compilation, CDL validation, and CXF export separately. Compilation applies the same parameters later used for simulation and export, and the compiled parameter values are checked. A valid non-CDL model fails CDL validation. Commissioning approval stays `PENDING`.
- [ ] #139 independent requirements and bench evidence: requirement builds passed for exhaust fan, cooling thermostat, heating and cooling interlock, supply-air reset, fan start delay, occupied cooling setpoint, economizer enable, cooling VAV damper, and the official single-zone return-fan subsequence. `FanProofAlarm` passed its requirement cases and commissioning export refused `Logical.Proof`. `TStart=80` compiled with that value, failed the exhaust-fan cases, and wrote no archive. The published digest `sha256:da98feb1c5af8fc491a714feeb059d16bcaab0d13c23d9579a513c28391d6fc7` rebuilt the exhaust-fan sequence and wrote `ExhaustFanEnable.bog`. Niagara bench evidence is `NOT RUN`.
- [ ] #140 agent workflow: `AGENTS.md` and `docs/ai-agent-workflow.md` start engineering work from Modelica CDL and `pybog build`. Direct Python remains a legacy path. Unsupported mappings are not marked qualified.
- [x] GHCR publish of `d7d79195813d297ff194d2df4455cbfb27e39c7e`: `ghcr.io/bbartling/pybog-toolchain@sha256:da98feb1c5af8fc491a714feeb059d16bcaab0d13c23d9579a513c28391d6fc7`. The image revision label matches that commit. Public `latest` is still `sha256:e31bfb8c77a72cd8cd33e5eb9a4ff3a2a87f20acf82282c1825d568bcbeb46a8`. The `dev` tag returned 404.
- [ ] Niagara BogCheck and station checks: waiting on a licensed Workbench. `NOT RUN`.
- [x] The published digest passed both profile smokes, including compilation and rejection of a valid non-CDL model. The local inventory lists 246 Debian packages, OpenModelica 1.26.3, and no Niagara runtime. A local image id is not a GHCR digest.

## Known limits found while qualifying the tools

- A top-level elementary CXF class, such as `Buildings.Controls.OBC.CDL.Reals.Hysteresis`, currently converts to an archive with the connectors and no hysteresis blocks. The smoke test uses the composite `ZoneCoolingThermostat` sequence instead.
- GitHub source archives are checksummed as downloaded on 2026-12-28. If GitHub changes the archive bytes, the image build fails until the checksum is reviewed.
- linux/amd64 is the platform this image is built for. ARM64 and Windows Docker Desktop are not yet tested.
- The official Guideline 36 economizer enable subsequences are rejected for commissioning because of `Logical.TrueFalseHold`. The full Guideline 36 VAV controllers are not qualified.
