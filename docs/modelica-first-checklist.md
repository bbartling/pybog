# Modelica-first toolchain checklist

Status is recorded from commands that were run. `NOT RUN` is not a pass.

## Baseline on `develop` at `892df55`

- `pytest -q`: 1263 passed, 14 skipped. Skips are the optional obc/OCE parity jobs and BogCheck without `NIAGARA_HOME`.
- `ruff check src tests validation run_all_examples.py run_all_playgrounds.py`: passed.
- Package version: 0.3.1.

## Issues

- [x] #136 toolchain lock and image, local linux/amd64: `docker build` succeeded. Image size 588793767 bytes. `docker run --rm --network none` passed for `buildings14` and `standard231`: lock, OpenModelica check, hysteresis simulation (46 rows), CDL validation, CXF, commissioning `.bog`, malformed source rejected. Niagara BogCheck `NOT RUN`. GHCR publish, SBOM, and a fresh public pull are still open.
- [ ] #137 CLI bootstrap: `doctor`, `bootstrap`, `check`, `simulate`, `build`, `validate`, and `report` exist. Host `pybog build` ran the local image for `ExhaustFanEnable`, including a path with spaces. Fresh wheel install outside the checkout is not yet recorded.
- [ ] #138 verified Modelica front end: `pybog build` checks the source, validates CDL, writes CXF, and writes a commissioning archive only when those gates pass. A malformed source failed and wrote no archive. Functional testing is still `NOT RUN`.
- [ ] #139 independent requirements and bench evidence: the exhaust-fan requirement file passed against an OpenModelica trace, and one deliberately wrong expected value failed the build and wrote no archive. Broader HVAC cases and Niagara bench evidence are still open.
- [ ] #140 agent workflow and extensions: not started in the first slice.
- [ ] GHCR publish workflow.
- [ ] Niagara BogCheck and station checks: waiting on a licensed Workbench. `NOT RUN`.
- [x] Container last step, local image: `docker run` built `ExhaustFanEnable` with requirements, then `pybog generate-test-pack` wrote a pack whose manifest says Niagara BogCheck `NOT RUN`.

## Known limits found while qualifying the tools

- A top-level elementary CXF class, such as `Buildings.Controls.OBC.CDL.Reals.Hysteresis`, currently converts to an archive with the connectors and no hysteresis blocks. The smoke test uses the composite `ExhaustFanEnable` sequence instead.
- GitHub source archives are checksummed as downloaded on 2026-12-28. If GitHub changes the archive bytes, the image build fails until the checksum is reviewed.
- linux/amd64 is the platform this image is built for. ARM64 and Windows Docker Desktop are not yet tested.
