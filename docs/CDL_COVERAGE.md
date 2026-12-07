# CDL Coverage and Parity

ASHRAE 231 / OpenBuildingControl (CDL) elementary blocks mapped to Niagara `kitControl` in PyBog.

## Mapping summary

The counts by kind are generated, with the per-class table, in [kitcontrol-coverage.md](kitcontrol-coverage.md): for every class it lists the `kitControl` blocks it lowers to and the example archive that proves it. Classes listed there as *offline only* have no stock lowering yet and run only in the offline simulator, so an archive that uses them cannot be saved.

`bog_builder.cdl.coverage_summary()` counts the registry rows by their declared kind. It does not separate the offline-only classes, so use the generated table when the question is what can be exported.

**Derivative:** `CDL.Reals.Derivative` maps to stock `kitControl:Derivative` on the wire sheet; the official filtered CDL algorithm is simulated offline (approximate).

Authoritative rows: `CDL_KITCONTROL_MAPPINGS` in `src/bog_builder/cdl/mapping.py`.

Composite blocks (Gain, Limiter, Line, Hysteresis, LimPID, conversions, edges, Nand/Nor, integrator approximation) live in `src/bog_builder/cdl/compose.py`.

## Example wire sheets

- **Elementary:** `examples/cdl_bogs/elementary/*.bog` (75 sequences)
- **Official Guideline 36:** `examples/cdl_bogs/official/*.bog`, one per G36 block class of the Modelica Buildings Library v14.0.0 that imports today. Counts and blockers: [g36-official-sweep.md](g36-official-sweep.md)
- **Importer fixtures:** `examples/cdl_bogs/importer_fixtures/*.bog` (12 small hand-written HVAC sequences, not official G36)

Regenerate: `python examples/cdl_bogs/build_cdl_bogs.py`

## CDL-JSON importer

For which exported blocks behave like the offline result, and the `commissioning` export policy that refuses the ones that do not, see [export-policy.md](export-policy.md).

`import_cdl_json(document, allow_approximate=True)` builds a `BogFolderBuilder` from blocks, connections, and I/O points. Unsupported classes fail at import with a clear error. Multi-target ports (e.g. hysteresis `u` → two comparisons) are supported. Each import adds a plain-English developer note to the wire sheet (`bog_builder.cdl.dev_note`); in both policies it names every stand-in, so an exploratory archive that is not equivalent to the CDL says so on its face.

## Offline simulator

`SimulationGraph` steps a subset of `kitControl` blocks for parity tests (`tests/cdl/test_parity.py`).

### Bundled trace results

| Trace | Signals | Pass |
|-------|---------|------|
| `CDL.Reals.Add` | 2 / 2 | 100% |
| `CDL.Reals.Greater` | 4 / 4 | 100% |
| `CDL.Logical.And` | 3 / 3 | 100% |

```bash
pytest tests/cdl/test_parity.py -q
```

## modelica-json and the flattener

CDL-JSON shape follows [LBNL modelica-json](https://github.com/lbl-srg/modelica-json). `bog_builder.cdl.flatten` turns modelica-json `-o json` output of a composite CDL class into the flat document the importer reads (parameters evaluated, conditional instances removed, arrays expanded, composites expanded down to elementary CDL blocks). `tools/g36_official/sweep.py` applies it to every Guideline 36 block class. The whole path from the Modelica library to a `.bog` is in [making-cdl.md](making-cdl.md). Fixture sources are under `examples/cdl_bogs/sources/` (see `sources/README.md`).