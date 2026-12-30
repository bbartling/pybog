# Live station behavior check (`pybog station-check`)

Related: [station-parse-check.md](station-parse-check.md) (parse/link ladder), GitHub issue [#139](https://github.com/bbartling/pybog/issues/139) (bench equivalence), and [Build & verification](https://bbartling.github.io/pybog/build-verification.html) on the docs site.

PyBog’s engineering build already runs **independent requirements** against an **OpenModelica reference CSV** (`check_trace`). That proves the CDL and requirement file agree; it does not prove stock Niagara kitControl on a running station matches that reference. **`pybog station-check`** is an optional, human-operated gate: replay the same input timetable on a **throwaway** Workbench station, sample outputs over the station web interface, and compare results with the same requirement and reference metrics.

## Safety

- **Never** run against production stations, customer sites, or JACE controllers.
- Live execution requires **`--execute`** and **`--throwaway-station <exact name>`** naming a disposable bench station you created for testing.
- Credentials come from **`PYBOG_STATION_USER`** and **`PYBOG_STATION_PASSWORD`** (or an interactive password prompt). They are not accepted on the command line and are not logged.
- Without `--execute`, the default is **dry-run**: print the plan JSON only.

HTTPS uses the station’s normal web port (default 443). Self-signed certificates are allowed unless you pass **`--verify-tls`**.

## One-time mapping file

Create **`station_manifest.json`** next to your build output (or pass `--manifest`). It maps requirement trace columns to slot paths under a bench folder—for a minimal cooling thermostat example:

```json
{
  "parent": "/Config/PyBogBench",
  "folder_name": "ZoneCoolingThermostat",
  "settle_seconds": 1.0,
  "inputs": {"seq.TZon": "TZon/in16"},
  "outputs": {"seq.yCool": "yCool/out"}
}
```

Paths are relative to `parent` (and `folder_name` when set). Tune `settle_seconds` to your station scan period.

## Windows Workbench workflow

1. Build with requirements, for example `pybog build ... --requirements requirements/zone_cooling_thermostat.json --check-model ...` on Windows or in the toolchain container.
2. Start a **local throwaway** station from Workbench (not production). Note its name and ensure the **web** feature is licensed.
3. Set `PYBOG_STATION_HOST` to the station host (often `localhost` for a soft station) and export credentials.
4. Dry-run: `pybog station-check --build-dir runs/mybuild` — confirms paths and mappings.
5. Execute: `pybog station-check --build-dir runs/mybuild --execute --throwaway-station MyThrowawayBench -o evidence.json`.
6. Read `evidence.json`: `station_behavior_verified` is `PASS` only when both requirement replay and reference equivalence pass. Attach the evidence file to your bench notes.

The command loads the generated `.bog` subtree through the station BOX API (no Workbench UI automation), replays inputs from the reference CSV, writes `*.station_trace.csv`, then runs the same **`check_trace`** and **`compare_output_traces`** helpers used in engineering builds. On success or failure (including Ctrl-C), it attempts to remove the inserted folder.

## Protocol credit

The HTTPS SCRAM login and BOX JSON transport follow the approach documented in the MIT-licensed [niagara-workbench-skill](https://github.com/Maxxis20/niagara-workbench-skill) project (`scripts/nweb.py`). PyBog reimplements a focused subset in `bog_builder.station` for this check only.

## CI

Automated tests use an in-process **mock station** (`tests/test_station_check.py`); they do not contact the network. A licensed Niagara bench proof remains **owner-operated**.