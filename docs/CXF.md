# CXF input and normalized CDL graph parity

PyBog's primary CDL input is **CXF** (ASHRAE Standard 231 JSON-LD) as written by [LBNL modelica-json](https://github.com/lbl-srg/modelica-json):

```bash
node modelica-json/app.js -i path/to/Sequence.mo -o cxf --elementary -d out
pybog convert out/cxf/path/to/Sequence.jsonld -o sequence.bog
```

`pybog convert` reads the `.jsonld` file for one block, and the files of the classes it uses from the directory modelica-json wrote them to. `--param NAME=VALUE` gives a value to a parameter of that block, `--cxf-dir DIR` names the directory when the file is no longer in it, `--policy commissioning` refuses a sequence whose archive is known to differ from the CDL ([export-policy.md](export-policy.md)), and `pybog convert --help` lists the rest.

The **CDL-JSON** shape under `examples/cdl_bogs/sources/` is the secondary input (flat blocks and point-to-point connections); `pybog convert` reads it too.

Pins for regeneration live in [`tools/cxf/pins.json`](../tools/cxf/pins.json).

## What the CXF importer reads, and what it does not

modelica-json writes one `.jsonld` file for each class, at the path of the class name under the output directory (`out/cxf/Buildings/Controls/OBC/.../Sequence.jsonld`). A file describes one block: its inputs, outputs and parameters, the blocks it contains, and their connections. `--elementary` adds the files of the classes the sequence uses.

The importer reads the file you name, and the other files of that directory when the sequence refers to them. It finds the directory from the path of the file. `--cxf-dir DIR` (`cxf_dir=` in Python) names it when the file has been moved, or when the CXF is passed as a `dict`. Without the directory, only the one file is read.

From the file:

- Class names from `@type` in either form modelica-json has used (`S231:` with an `ex:` prefix, or `S231P:` with full IRIs), including names relative to the enclosing package.
- Parameter assignments on each instance. A value that refers to a parameter or a constant of the block, does arithmetic on one (`0.5*damPosHys`, `273.15 + 20`), or is a Boolean expression over them (`have_x and not have_y`) is evaluated from the block's own values.
- Connections from `isConnectedTo`, including fan-out and vector ports (`u[2]` becomes `u2`).
- Conditional components. CXF lists an instance or connector declared with `if` whether or not its condition holds. The importer evaluates the condition from the block's parameters: names, enumeration literals, numbers, `not`, `and`, `or`, comparisons and arithmetic. A component whose condition is false is left out with its connections.
- `Utilities.Assert` instances are dropped (no outputs).

From the directory:

- Sequences inside the sequence. An instance of a class outside the `Buildings.Controls.OBC.CDL` package is expanded from the file of that class, to any depth. Its blocks are named `instance__block`, as the flattener names them. `--param instance.name=VALUE` sets a parameter of an inner instance; a name the class of the instance does not have is refused.
- Constants and enumerations. A value such as `Buildings.Controls.OBC.ASHRAE.G36.Types.OperationModes.coolDown` is read from the `package.jsonld` of its package, and an enumeration literal is compared by its full name. modelica-json does not write a package of constants unless asked, so export it to the same directory (`-i Buildings.Controls.OBC.ASHRAE.G36.Types.OperationModes`); until then the name is left as text and the block that needs the number is refused.
- The direction of each port of an instance, from the inputs and outputs its class file lists.

It stops with a `CxfImportError` or `ValueError` that names the block, instead of writing a wrong value, when:

- **A parameter has no value.** A block parameter declared without a default (many Guideline 36 sequences have them) must be supplied: `--param floHys=0.01`, or `import_cxf(cxf, parameters={"floHys": 0.01})`. An `if` condition that needs one is refused the same way, and the error lists the names. An enumeration parameter takes the full name of the literal: `--param heaCoi=Buildings.Controls.OBC.ASHRAE.G36.Types.HeatingCoil.None`.
- **A condition is not an expression over the parameters** (a function call such as `size(u, 1) > 1`, or a name the block does not declare).
- **An instance or connector is an array** (`blk[n]`). CXF describes it once and does not say which elements a connection joins, so it is not written as one block.
- **A class the sequence uses is not in the directory.** The error gives the path the file was expected at.
- **An input has two drivers, or a connector of an inner sequence has none.**
- **A block has no mapping.** See [kitcontrol-coverage.md](kitcontrol-coverage.md) for the classes that do.

Flatten the sequence instead (`python -m bog_builder.cdl.flatten` on modelica-json `-o json` output, see [making-cdl.md](making-cdl.md)) when it has array instances, or a condition the importer cannot evaluate. The flattener also takes parameter values from the library's validation models; the CXF importer has only the values in the files and the ones you give it.

Older `S231P:` output does not mark every `if` declaration. Where the marker is missing both branches are read, which usually ends in the two-drivers error. Export the sequence again with the pinned modelica-json, or flatten it.

[cxf-corpus.md](cxf-corpus.md) shows what the importer does with the modelica-json output kept in the repository for the tests, in both forms. `python tools/cxf/corpus.py sweep DIR` gives the same counts for any directory modelica-json wrote. An archive written from CXF is an archive-level result, like any other import: BogCheck and a station check come after it.

## Python API

```python
from bog_builder.cdl import import_cxf, cxf_to_cdl_document, normalize_cdl_graph

path = "out/cxf/PyBogExamples/ExhaustFanEnable.jsonld"
builder = import_cxf(path)         # same as import_cdl_json(cxf_to_cdl_document(path))
builder.save("sequence.bog")

builder = import_cxf(path, parameters={"TStart": 80}, policy="commissioning")

parity_doc = normalize_cdl_graph(cxf_to_cdl_document(path))
```

A path is read together with its directory. A `dict` (the parsed JSON-LD) is read on its own unless `cxf_dir=` names the directory:

```python
import json

cxf = json.load(open(path))
builder = import_cxf(cxf, cxf_dir="out/cxf")
```

`bog_builder.cdl.cxf_importer.read_cxf` is the one place a CXF file is read: it finds the block the file describes, the blocks inside it and the class of each. `import_cxf` builds on it, and so does `bog_builder.cdl.cxf_graph.cxf_jsonld_to_graph`, the listing of a raw `@graph` that is diffed against obc (below).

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

`cxf_jsonld_to_graph` lists the CDL blocks `read_cxf` finds, so a class name written relative to its package (`Reals.Sources.Constant` inside `Buildings.Controls.OBC.CDL.Reals.Validation`) is listed under its full name, as the importer reads it. The obc-side normalizer filters on the name as written and leaves such a block out. None of the manifest subjects has one.

## G36 example corpus

Flat CDL-JSON: `examples/cdl_bogs/sources/g36/*.json` (worked examples; official G36 flat sequences live under `examples/cdl_bogs/sources/official/`)  
Matching CXF fixtures: `examples/cdl_bogs/sources/cxf/g36/*.jsonld`. These are written from the flat documents by `python tools/cxf/generate_g36_cxf_fixtures.py`, not by modelica-json. The modelica-json CXF output committed in the repository is `examples/cdl_bogs/making_cdl/cxf/` (the worked example in [making-cdl.md](making-cdl.md)) and the corpus under `tests/fixtures/cxf_corpus/` ([cxf-corpus.md](cxf-corpus.md)), which the test job imports.

CI compares normalized graphs (including input defaults when declared) and runs PyBog’s offline archive validator (`assert_valid_bog` in `bog_builder.bog_inspect`) plus link-count checks for each G36 pair. That is **not** a licensed Niagara runtime test. For headless decode with Niagara BogCheck on a local install, see [headless-validation.md](headless-validation.md).
