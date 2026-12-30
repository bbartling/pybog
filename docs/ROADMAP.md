# Roadmap

Intended direction, not a release schedule. Status values are Done, In progress, or Planned.

| Item | Status |
| --- | --- |
| **ASHRAE 231 (CDL) to Niagara wire-sheet translator**: CXF and CDL-JSON import, the block mapping in [kitcontrol/index.md](kitcontrol/index.md), and the Guideline 36 sequences in [g36-official-sweep.md](g36-official-sweep.md) | In progress |
| CXF import of sequences that contain other sequences or conditional components, without the separate flattening step ([cxf-input.md](cxf-input.md)) | Planned |
| Offline simulator and its comparison with LBNL reference traces and other CDL engines (`validation/RESULTS.md`) | In progress |
| **Headless archive decode** with BogCheck under a local Niagara install ([https://bbartling.github.io/pybog/build-verification.html](https://bbartling.github.io/pybog/build-verification.html)); run by hand, not in CI | Done |
| **Headless station test**: load a generated `.bog` into a test station and observe it run (approaches 2 and 3 in [https://bbartling.github.io/pybog/build-verification.html](https://bbartling.github.io/pybog/build-verification.html)) | Planned |
| Station verification of the lowerings that block a `commissioning` export, starting with `LoopPoint` ([https://bbartling.github.io/pybog/build-verification.html](https://bbartling.github.io/pybog/build-verification.html#pid)) | In progress |
| Test on the latest Niagara 4, then Niagara 5 | Planned |
