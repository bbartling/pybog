# CXF normalized CDL graph JSON

PyBog and the obc compiler both consume **CXF** (ASHRAE Standard 231 JSON-LD) produced from LBNL
[modelica-json](https://github.com/lbl-srg/modelica-json) (`node app.js -o cxf --elementary -f <model.mo>`).
The parity harness compares a single deterministic graph representation so pybog’s CXF importer
and obc’s parser front end can be checked against the same connectivity and parameters.

## Schema (`schema_version: 1`)

```json
{
  "schema_version": 1,
  "source": "/absolute/path/to/subject.jsonld",
  "blocks": [
    {
      "path": "add1",
      "class": "Buildings.Controls.OBC.CDL.Reals.Add",
      "parameters": { "duration": 1, "height": 4 }
    }
  ],
  "connections": [
    { "from": "ramp1.y", "to": "add1.u1" }
  ]
}
```

| Field | Meaning |
| --- | --- |
| `path` | Instance name within the subject (Modelica component id). |
| `class` | Official CDL type (`Buildings.Controls.OBC.CDL.*`). |
| `parameters` | Literal values on parameter instances for that block (expression text when not literal). |
| `connections` | Directed signal wiring between `block.port` endpoints, taken from `S231P:isConnectedTo` in CXF. |

Sorting: `blocks` by `path`; `connections` by `from` then `to`.

### Scope

- **Included:** elementary `Buildings.Controls.OBC.CDL.*` instances that appear as direct children of the
  subject block in the CXF `@graph` (same slice the obc parity normalizer exports).
- **Not included yet:** nested G36 / sequence composites that require full flattening to elementary CDL.
  Those are covered once `feat/cxf-importer` lands and the manifest is extended.

## Implementations

| Side | Entry point | Notes |
| --- | --- | --- |
| PyBog | `bog_builder.cdl.cxf_graph.cxf_jsonld_to_graph` | Pure Python on CXF `@graph`; target of the CXF importer. |
| obc (read-only) | `validation/obc/normalize_cxf_graph.mts` | Uses pinned obc `parseJsonToGraph` + `buildExecutionGraph` for blocks/parameters; connections from `@graph`. |

Comparison: `validation.harness.compare_cxf_graph.compare_cxf_graphs`.

Manifest of subjects: `validation/cxf_parity/manifest.json` (paths relative to `OBC_ROOT/cxf/modelica-buildings/`).

## Toolchain pins

See `validation/pins.json` (`obc.commit`, `modelica_json.commit`). CI checks out obc at the pinned commit;
it does **not** install obc’s full npm tree (private Buf packages). Only `validation/obc/package.json` is installed,
symlinked into the obc checkout for `@dagrejs/graphlib`.