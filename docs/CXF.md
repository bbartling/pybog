# CXF input and normalized CDL graph parity

PyBog’s primary CDL interchange is **CXF** (ASHRAE Standard 231 JSON-LD) as emitted by [LBNL modelica-json](https://github.com/lbl-srg/modelica-json) with elementary expansion:

```bash
node modelica-json/app.js -i path/to/Sequence.mo -o cxf --elementary -d out
```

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

CLI dump:

```bash
python -m bog_builder.cdl.graph_cli examples/cdl_bogs/sources/cxf/g36/economizer_high_limit.jsonld
python -m bog_builder.cdl.graph_cli examples/cdl_bogs/sources/g36/economizer_high_limit.json --format cdl
```

## G36 example corpus

Flat CDL-JSON: `examples/cdl_bogs/sources/g36/*.json`  
Matching CXF fixtures: `examples/cdl_bogs/sources/cxf/g36/*.jsonld` (regenerate with `python tools/cxf/generate_g36_cxf_fixtures.py`).

CI compares normalized graphs and `.bog` decode checks for each pair.

## Importer notes

- Accepts `S231:` and `S231P:` property names (modelica-json vs. older exports).
- Follows `S231:isConnectedTo` edges to recover driver-to-sink connections, including multi-fanout (array / repeated ports).
- Drops `Utilities.Assert` instances (no outputs).
- Conditional instances absent from `--elementary` CXF are not reconstructed; use modelica-json’s elementary export for parity tests.