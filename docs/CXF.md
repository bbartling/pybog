# CXF input and normalized CDL graph parity

PyBog’s primary CDL interchange is **CXF** (ASHRAE Standard 231 JSON-LD) as emitted by [LBNL modelica-json](https://github.com/lbl-srg/modelica-json):

```bash
node modelica-json/app.js -i path/to/Sequence.mo -o cxf --elementary -d out
```

The `--elementary` flag pulls **elementary CDL block definitions** into the export alongside your sequence. It does **not** flatten composite instances inside the sequence graph. PyBog’s importer expects a **flat elementary graph** (resolved parameters, no nested composite wiring). Use `bog_builder.cdl.flatten` on modelica-json `-o json` output for official Guideline 36 sequences (see the `#54` flattener stack and `docs/making-cdl.md` on `develop` once merged), then translate that flat document to CXF or import the flattened CDL-JSON directly.

The **CDL-JSON** shape under `examples/cdl_bogs/sources/` remains a supported secondary input (flat blocks and point-to-point connections).

Pins for regeneration live in [`tools/cxf/pins.json`](../tools/cxf/pins.json).

## Python API

```python
import json
from bog_builder.cdl import import_cxf, cxf_to_cdl_document, normalize_cdl_graph

cxf = json.load(open("sequence.jsonld"))
builder = import_cxf(cxf)          # same as import_cdl_json(cxf_to_cdl_document(cxf))
builder.save("sequence.bog")

parity_doc = normalize_cdl_graph(cxf_to_cdl_document(cxf))
```

For raw CXF `@graph` slices (obc parity manifest subjects), `bog_builder.cdl.cxf_graph.cxf_jsonld_to_graph` applies the same endpoint rules before diffing against obc.

## Normalized CDL graph schema (parity with obc)

Tools on both sides should reduce a flat elementary CDL document to this JSON shape before diffing. Sort keys are fixed so byte-stable comparisons work.

| Field | Type | Description |
| --- | --- | --- |
| `name` | string | Sequence name (root block `S231:label` or CDL-JSON `name`) |
| `blocks` | array | Elementary instances, sorted by `path` then `class` |
| `blocks[].path` | string | Instance id relative to the root (e.g. `and1`, `timSup`) |
| `blocks[].class` | string | Full CDL class name (e.g. `Buildings.Controls.OBC.CDL.Logical.And`) |
| `blocks[].parameters` | object | Resolved literal parameters only, keys sorted; Modelica arrays as JSON arrays |
| `connections` | array | Sorted by `from` then `to` |
| `connections[].from` | string | Source: `instance.port` for block outputs (`*.y` when the CDL source omits `.y`), or root input name for boundary inputs |
| `connections[].to` | string | Target: `instance.port` for block inputs, or root output name for boundary outputs |
| `inputs` | array | Optional. Present when the document declares inputs; sorted by `name`, includes `default` when set |

Canonical normalizer: `bog_builder.cdl.normalized_graph.normalize_cdl_graph` (CDL-JSON document in → parity dict out).

CLI dump:

```bash
python -m bog_builder.cdl.graph_cli examples/cdl_bogs/sources/cxf/g36/economizer_high_limit.jsonld
python -m bog_builder.cdl.graph_cli examples/cdl_bogs/sources/g36/economizer_high_limit.json --format cdl
```

## obc graph parity (pinned checkout)

CI compares PyBog’s `cxf_jsonld_to_graph` output to obc’s pinned normalizer on elementary CXF subjects listed in `validation/cxf_parity/manifest.json` (paths relative to `OBC_ROOT/cxf/modelica-buildings/`).

| Side | Entry point |
| --- | --- |
| PyBog | `bog_builder.cdl.cxf_graph.cxf_jsonld_to_graph` |
| obc (read-only) | `validation/obc/normalize_cxf_graph.mts` (uses pinned obc `parseJsonToGraph`) |

Harness: `validation.harness.compare_cxf_graph.compare_cxf_graphs` and `python -m validation.harness.cxf_parity_run`. Toolchain pins: `validation/pins.json` (`obc.commit`, `modelica_json.commit`).

## G36 example corpus

Flat CDL-JSON: `examples/cdl_bogs/sources/g36/*.json` (worked examples; official G36 flat sequences live under `examples/cdl_bogs/sources/official/`)  
Matching CXF fixtures: `examples/cdl_bogs/sources/cxf/g36/*.jsonld` (regenerate with `python tools/cxf/generate_g36_cxf_fixtures.py`).

CI compares normalized graphs (including input defaults when declared) and runs PyBog’s offline archive validator (`assert_valid_bog` in `bog_builder.bog_inspect`) plus link-count checks for each G36 pair. That is **not** a licensed Niagara runtime test. For headless decode with Niagara BogCheck on a local install, see [headless-validation.md](headless-validation.md).

## Importer notes

- Accepts `S231:` and `S231P:` property names (modelica-json vs. older exports).
- Follows `S231:isConnectedTo` edges to recover driver-to-sink connections, including multi-fanout (array / repeated ports).
- Drops `Utilities.Assert` instances (no outputs).
- Conditional instances absent from `--elementary` CXF are not reconstructed; use modelica-json’s elementary export for parity tests.