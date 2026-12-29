Reproduced on e86a6e6 with the actual Niagara 4.15.3.28 headless runtime. Follow-up to #120. No station involved.

**Green after input loss.** Pointed the massive batch at temporary input containing one valid sequence and one invalid JSON file, with the other source directories absent. The full runner with --massive-only logged “elementary 1 ok / 1 fail”, successfully decoded the survivor and returned “run_all_cdl_ashrae: OK”. [build_massive_wb_batch.py L55–82](https://github.com/bbartling/pybog/blob/e86a6e6/tools/wb_queue/build_massive_wb_batch.py#L55-L82) skips missing folders and duplicate stems and catches every exception. The parent audits survivors only.

**False handle guarantee.** The normal full run reports no shared handles across 277. A second audit including every emitted file found **45 shared component handles** between station_checks_all.bog and station_checks_all_committed.bog. No other cross-file collision found. [handle_audit.py L42–71](https://github.com/bbartling/pybog/blob/e86a6e6/tools/wb_queue/handle_audit.py#L42-L71) ignores any stem containing committed but still counts it. Two comparison files were excluded, leaving 275 actually checked. Do not combine the two station_checks_all archives in one station.

- [ ] Move comparison artifacts out of the pasteable set. Enumerate audited, comparison-only and decoded paths separately. Never suppress arbitrary filenames by substring. Check repeated handles within a file before set conversion.
- [ ] Require the expected directories and unique path identities. Distinguish the 36 documented G36 stock refusals by ID and expected cause. Missing sources, new exceptions, shadowed stems, empty runs or changed reasons must fail.
- [ ] Require a matching pass receipt per expected archive with SHA-256, runtime, count, source revision and explicit skip state. Check the exact runtime when a home is specified. Distinguish decode from station activation and behavioral qualification.
- [ ] Test one-good/one-malformed, two equal stems, comparison collision, missing folder and the expected-refusal baseline. Do all regression runs under fresh BOGS_FINAL paths.


### Triage 2026-12-29
- [ ] Workbench massive batch fail-closed — in flight [#153](https://github.com/bbartling/pybog/pull/153); check when merged
