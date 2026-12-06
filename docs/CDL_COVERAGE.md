# CDL Coverage and Parity

ASHRAE 231 / OpenBuildingControl (CDL) elementary blocks mapped to Niagara `kitControl` in PyBog.

## Mapping summary

Current counts (from `bog_builder.cdl.mapping.coverage_summary()`):

| Kind | Count |
|------|------:|
| **exact** | 41 |
| **approximate** | 63 |
| **unsupported** | 0 |
| **total** | 104 |

**Derivative:** `CDL.Reals.Derivative` maps to stock `kitControl:Derivative` on the wire sheet; the official filtered CDL algorithm is simulated offline (approximate).

Authoritative rows: `CDL_KITCONTROL_MAPPINGS` in `src/bog_builder/cdl/mapping.py`.

Composite blocks (Gain, Limiter, Line, Hysteresis, LimPID, G36 TrimAndRespond, conversions, edges, Nand/Nor, integrator approximation) live in `src/bog_builder/cdl/compose.py`.

## Example wire sheets

- **Elementary:** `examples/cdl_bogs/elementary/*.bog` (75 sequences)
- **G36 / HVAC:** `examples/cdl_bogs/g36/*.bog` (14 sequences)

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

## modelica-json

CDL-JSON shape follows [LBNL modelica-json](https://github.com/lbl-srg/modelica-json). Fixture sources are under `examples/cdl_bogs/sources/` (see `sources/README.md`).