# CXF input and normalized CDL graph parity

PyBog's primary CDL input is **CXF** (ASHRAE Standard 231 JSON-LD) as written by [LBNL modelica-json](https://github.com/lbl-srg/modelica-json):

```bash
node modelica-json/app.js -i path/to/Sequence.mo -o cxf --elementary -d out
pybog convert out/cxf/path/to/Sequence.jsonld -o sequence.bog
```

`pybog convert` reads the `.jsonld` file for one block. `--param NAME=VALUE` gives a value to a parameter of that block, `--policy commissioning` refuses a sequence whose archive is known to differ from the CDL ([export-policy.md](export-policy.md)), and `pybog convert --help` lists the rest.

The **CDL-JSON** shape under `examples/cdl_bogs/sources/` is the secondary input (flat blocks and point-to-point connections); `pybog convert` reads it too.

Pins for regeneration live in [`tools/cxf/pins.json`](../tools/cxf/pins.json).

## What the CXF importer reads, and what it does not

CXF from modelica-json describes one block: its inputs, outputs and parameters, the blocks it contains, and their connections. The importer reads that file as written:

- Class names from `@type` in either form modelica-json has used (`S231:` with an `ex:` prefix, or `S231P:` with full IRIs), including names relative to the enclosing package.
- Parameter assignments on each instance. A value that refers to a parameter of the block, or does arithmetic on one (`0.5*damPosHys`, `273.15 + 20`), is evaluated from the block's own parameter values.
- Connections from `isConnectedTo`, including fan-out and vector ports (`u[2]` becomes `u2`).
- `Utilities.Assert` instances are dropped (no outputs).

It stops with a `CxfImportError` or `ValueError` that names the block, instead of writing a wrong value, when:

- **A parameter has no value.** A block parameter declared without a default (many Guideline 36 sequences have them) must be supplied: `--param floHys=0.01`, or `import_cxf(cxf, parameters={"floHys": 0.01})`. An enumeration literal is supplied the same way, under its full name.
- **The sequence contains a composite block.** `--elementary` adds the elementary class definitions next to the sequence; it does not expand a composite instance into its elementary blocks. Flatten the sequence first (`python -m bog_builder.cdl.flatten` on modelica-json `-o json` output, see [making-cdl.md](making-cdl.md)) and import the flattened CDL-JSON.
- **The sequence has conditional components.** CXF lists an instance or connector declared with `if` whether or not its condition holds, and the importer does not evaluate the condition. A block that contains one marked `isConditionalComponent` is refused with a `CxfImportError` that names the components and their conditions (a conditional `Utilities.Assert` is dropped like any other). Not every file carries the marker; without it both branches are read, which usually ends in a "Multiple drivers" error. Flatten the sequence first in both cases.
- **A block has no mapping.** See [kitcontrol-coverage.md](kitcontrol-coverage.md) for the classes that do.

In practice a self-contained sequence of elementary blocks converts directly from CXF, and a Guideline 36 sequence from the Modelica Buildings Library generally needs the flattener.

## Python API

```python
import json
from bog_builder.cdl import import_cxf, cxf_to_cdl_document, normalize_cdl_graph

cxf = json.load(open("sequence.jsonld"))
builder = import_cxf(cxf)          # same as import_cdl_json(cxf_to_cdl_document(cxf))
builder.save("sequence.bog")

builder = import_cxf(cxf, parameters={"TStart": 80}, policy="commissioning")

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
Matching CXF fixtures: `examples/cdl_bogs/sources/cxf/g36/*.jsonld`. These are written from the flat documents by `python tools/cxf/generate_g36_cxf_fixtures.py`, not by modelica-json. The modelica-json CXF output committed in the repository is `examples/cdl_bogs/making_cdl/cxf/` (the worked example in [making-cdl.md](making-cdl.md)).

CI compares normalized graphs (including input defaults when declared) and runs PyBog’s offline archive validator (`assert_valid_bog` in `bog_builder.bog_inspect`) plus link-count checks for each G36 pair. That is **not** a licensed Niagara runtime test. For headless decode with Niagara BogCheck on a local install, see [headless-validation.md](headless-validation.md).
