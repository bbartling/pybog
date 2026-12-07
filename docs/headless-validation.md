# Headless Niagara validation

**Status:** approach 1 is built. BogCheck (`tools/bogcheck`) decodes archives under a local Niagara 4.15 `nre`. It is not run in CI, because CI has no licensed Niagara install. Approaches 2 and 3 (a running station) are still designed, not built, so station behavior is **UNTESTED**.

**Full validation ladder and optional live station parse check (human conversation):** [station-parse-check.md](station-parse-check.md).

## Goal

Check that a generated `.bog` loads in Niagara without opening Workbench.

BogCheck answers whether the archive decodes. Whether it runs correctly still needs a station; see [What still needs a station](#what-still-needs-a-station).

## Approaches

Ranked, first to last:

### 1. Standalone checker under `nre`

A small Java program run with the Niagara Runtime Environment (`nre`). It decodes the `.bog` with `javax.baja.io.ValueDocDecoder` and verifies component types and links against the modules installed in that runtime:

```text
powershell -File tools/bogcheck/build.ps1 -NiagaraHome C:\path\to\Niagara-4.15
powershell -File tools/bogcheck/run.ps1   -NiagaraHome C:\path\to\Niagara-4.15 -Target path\to\dir-or-file.bog
python -m bog_builder.evidence ingest-bogcheck path\to\dir path\to\bogcheck-log.txt
```

`build.ps1` compiles `tools/bogcheck/src` against the install's `modules/baja.jar` with the install's JDK. `run.ps1` writes a policy file that allows read access to the target only, runs `bogcheck.Launch` under `nre`, and writes `bogcheck-log.txt`. Every `PASS`/`FAIL` line is followed by `sha256=<archive digest>`, and the log opens with `RUNTIME baja=<version> java=<version>`. `ingest-bogcheck` copies a result into an archive's evidence sidecar only when that digest matches both the sidecar and the file on disk.

**Catches:** malformed archives, unknown types, missing modules, and invalid slots or links as the real runtime resolves them.

**Misses:** errors that appear only after components and services start (execution, timing, station bootstrap).

### 2. Niagara module test with `BTestNgStation`

Use the Gradle Niagara plugin and `javax.baja.test.BTestNgStation` to load the `.bog` into a temporary test station:

```text
gradlew niagaraTest
test <module>
```

`BTestNgStation` can load a `.bog` (for example via `createTestStation`) before the test station starts. Results come back as TestNG pass/fail rather than a log scrape.

**Catches:** startup failures that only appear once the station and components start.

**Misses:** not a full customer station; requires a test module and the Niagara test stack. Cleaner and more repeatable than approach 3.

### 3. Throwaway console station

Start a temporary station from the console (`station <name>`) and parse its log. Tridium’s [niagara-station](https://github.com/tridium/niagara-station) wrapper can start and stop that process.

**Catches:** the closest match to the manual Workbench / platform-output workflow, including some boot errors that only show in a real station process.

**Misses:** noisy logs, brittle parsing, slower to automate. Keep this as a fallback.

## Requirements

- A valid Niagara/Workbench license that includes the runtime, Workbench, and station features. An ordinary engineering license is expected to suffice for local checks; confirm with your Niagara vendor.
- Distributing custom palette modules to other stations requires module signing.
- `nverify` only checks signatures of an install, dist, or jar. It does not validate `.bog` content.

## References

- [tridium/niagara-station](https://github.com/tridium/niagara-station)
- [Automated Testing (Niagara Forum 2023)](https://www.tridium.com/content/dam/tridium/en/documents/niagara-forum-2023/NF23-Developer-Automated-Testing.pdf)
- Niagara Developer Guide, Framework → Test (shipped with the Niagara developer documentation), including `ValueDocDecoder` and `BTestNgStation`

## Lessons from the first station import

During the first **`examples/station_checks/`** import, several `.bog` files were copied into one parent folder on a disposable station. Each file looked fine in isolation, but link activation at station start failed with errors such as:

- `Unlike declaring types StatusNumeric != StatusBoolean` on a slot that was correct inside a single archive
- `ClassCastException: BStatusBoolean cannot be cast to BStatusNumeric`
- `Source slot does not exist` (for example `outA` on a `LeadLagRuntime` that did exist in the wire sheet)

**Root cause: cross-bog handle collision.** PyBog assigned handles `h:1`, `h:2`, … independently per `.bog`. Niagara resolves `sourceOrd` values **station-wide**, not per file. After multiple imports into one folder, `h:2` might denote `cv` in one check and a completely different component in another. Links then pointed at the wrong component types and slot names, which surfaced only when the station tried to activate links—not when opening a single file in Workbench.

**Why BogCheck did not catch this.** Approach 1 decodes **one archive at a time** with its own handle map. It checks that types and slots are plausible for *that* XML. It does not simulate multi-file import into one station, does not share handles across archives, and does not run link activation. A BogCheck **PASS** means the archive **decodes**, not that it **runs** on a station beside other archives.

**Three layers of defense (now and planned):**

| Layer | What it checks | Status |
|-------|----------------|--------|
| **(a) Builder-time link validation** | `BogFolderBuilder.add_link` resolves source/target slot types from `type_maps`, rejects unknown slots on known types, and (with `strict_link_validation=True`) forbids silent StatusBoolean ↔ StatusNumeric bridges without an explicit `converter_type`. Catches wiring mistakes before save. | **In place** |
| **(b) Pack-level archive checks** | `examples/station_checks/build_station_checks.py` assigns disjoint handle bases per file (`handle_base = index × 0x1000`) and emits `station_checks_all.bog` with one combined handle space. Pytest walks every committed pack `.bog`: disjoint handle ranges across individual files, unique handles in the combined file, `bog_inspect` on each archive, and expected link endpoints. | **In place** |
| **(c) Station-start log scrape** | Optional **live station parse check** — always via conversation with the human; see [station-parse-check.md](station-parse-check.md). May use Workbench paste or, with permission, `<NiagaraHome>\bin\station.exe <stationName>`. | **Documented; automation UNTESTED** |

Station checks regen: `python examples/station_checks/build_station_checks.py`. Prefer **`bogs/station_checks_all.bog`** or the per-check files with disjoint handles (see `examples/station_checks/README.md`).

## What still needs a station

Nothing in this repository runs a Niagara station. Python, JS and Rust tests (and any archive decode) cannot show station behavior. These items stay **UNTESTED** until run on a disposable, licensed Niagara 4 test station:

1. **Adder smoke test.** Load `examples/cdl_bogs/elementary/reals_add.bog`, write `u1`/`u2` from the wire sheet, and confirm `y` follows within one execution cycle.
2. **TimeSuppression.** Only if a native composition replaces the guard in [export-policy.md](export-policy.md#timesuppression-first-stateful-acceptance-case): replay the positive- and negative-start reference inputs with timestamps, log `yAftSup` with timestamps, and report the first divergence from the reference (time, expected, observed).
3. **Initial conditions.** For `TriggeredSampler`, `Edge`, `FallingEdge` and `Change`, record outputs on station start and after the first input change, and compare with the `y_start` / `pre_u_start` values the offline replay assumes.
4. **LoopPoint vs CDL PID.** Step `ySet` with known `k`/`Ti` and compare the station output against the CDL PID trace, including saturation and windup. A first check of the gain units is recorded in [examples/station_checks/README.md](../examples/station_checks/README.md) (section A); the trace comparison is still open.
5. **Hysteresis loop.** Load `examples/cdl_bogs/elementary/reals_hysteresis.bog`, drive `u` low → high → low (including a jump straight from above `uHigh` to below `uLow`) and start the station with `u` inside the deadband. Confirm `y` follows the CDL equation and that the `Or`/`And` feedback loop settles without oscillating.
6. **Visual review.** Open each changed wire sheet in Workbench and confirm a technician can trace inputs, decisions, stored values and outputs. Check that the `DevNote` text block renders with its line breaks, fits its text without clipping, and covers no block or wire (BogCheck only checks block anchors against the note rectangle).

