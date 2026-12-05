# Headless Niagara validation

**Status:** designed, not built. First target is the latest Niagara 4 release, then Niagara 5.

## Goal

Check that a generated `.bog` loads in Niagara without opening Workbench.

Today the only check is to import the file by hand and read station or platform output for errors.

## Approaches

Ranked, first to last:

### 1. Standalone checker under `nre`

A small Java program run with the Niagara Runtime Environment (`nre`). It decodes the `.bog` with `javax.baja.io.ValueDocDecoder` and verifies component types and links against the modules installed in that runtime:

```text
nre <CheckerClass> file.bog
```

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
