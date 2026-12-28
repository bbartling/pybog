# Modelica-first toolchain checklist

Status is recorded from commands that were run. `NOT RUN` is not a pass.

## Baseline on `develop` at `892df55`

- `pytest -q`: 1263 passed, 14 skipped. Skips are the optional obc/OCE parity jobs and BogCheck without `NIAGARA_HOME`.
- `ruff check src tests validation run_all_examples.py run_all_playgrounds.py`: passed.
- Package version: 0.3.1.

## Issues

- [x] #136 toolchain lock and image, local linux/amd64: `docker build` succeeded. Image size 588793767 bytes. `docker run --rm --network none` passed for `buildings14` and `standard231`: lock, OpenModelica check, hysteresis simulation (46 rows), CDL validation, CXF, commissioning `.bog`, malformed source rejected. Niagara BogCheck `NOT RUN`. GHCR publish, SBOM, and a fresh public pull are still open.
- [ ] #137 CLI bootstrap: host `pybog build` ran `pybog-toolchain:dev` for `ExhaustFanEnable` from a path with spaces. A wheel installed outside the checkout delegated `generate-test-pack` to that image. `bootstrap` does not pull `latest`. Windows Docker Desktop is `NOT RUN`.
- [ ] #138 verified Modelica front end: the rebuilt image records OpenModelica syntax, CDL validation, and CXF export separately. A valid non-CDL model passed `checkModel` and failed CDL validation on both profiles. Compilation stays `NOT RUN` until a simulation succeeds. Commissioning approval stays `PENDING`.
- [ ] #139 independent requirements and bench evidence: exhaust-fan cases check `yFan` and the observed `TZon` and `uOcc` samples. `TStart=80` failed those cases and wrote no archive. Broader HVAC cases and Niagara bench evidence are still open.
- [ ] #140 agent workflow and extensions: not started in the first slice.
- [ ] GHCR publish workflow.
- [ ] Niagara BogCheck and station checks: waiting on a licensed Workbench. `NOT RUN`.
- [x] Container last step, local image `sha256:c8a7b845a603448175ac3e02e0012213a84c3126555dd9730c0e1a283d436731`: host `pybog build` passed the exhaust-fan requirements, and `pybog generate-test-pack` wrote a pack whose manifest says Niagara BogCheck `NOT RUN`. This local image id is not a GHCR digest.

## Known limits found while qualifying the tools

- A top-level elementary CXF class, such as `Buildings.Controls.OBC.CDL.Reals.Hysteresis`, currently converts to an archive with the connectors and no hysteresis blocks. The smoke test uses the composite `ExhaustFanEnable` sequence instead.
- GitHub source archives are checksummed as downloaded on 2026-12-28. If GitHub changes the archive bytes, the image build fails until the checksum is reviewed.
- linux/amd64 is the platform this image is built for. ARM64 and Windows Docker Desktop are not yet tested.
