# CXF input and normalized CDL graph parity

PyBog's primary CDL input is **CXF** (ASHRAE Standard 231 JSON-LD) from [LBNL modelica-json](https://github.com/lbl-srg/modelica-json):

```bash
node modelica-json/app.js -i examples/cdl_bogs/making_cdl/PyBogExamples/ZoneCoolingThermostat.mo \
  -o cxf --elementary -d out
pybog convert out/cxf/PyBogExamples/ZoneCoolingThermostat.jsonld -o zone_cooling.bog
```

`pybog convert` reads one block `.jsonld` and, from the same output tree, the elementary classes it references. `--param NAME=VALUE` sets block parameters, `--cxf-dir DIR` points at that tree when the file moved, `--policy commissioning` refuses sequences with known CDL/Niagara gaps ([export-policy.md](export-policy.md)). CDL-JSON under `examples/cdl_bogs/sources/` is the secondary input; `pybog convert` accepts that shape too.

Regeneration pins: [`tools/cxf/pins.json`](../tools/cxf/pins.json). Worked CXF committed in-repo: `examples/cdl_bogs/making_cdl/cxf/` ([making-cdl.md](making-cdl.md)).

## What the importer reads

modelica-json writes one `.jsonld` per class (path mirrors the Modelica name). The importer loads the file you name plus sibling files in that directory (`--cxf-dir` / `cxf_dir=` when the file is elsewhere or you pass a parsed `dict`).

From the CXF it takes class names (`S231:` / `S231P:`), parameter values and expressions over block parameters, `isConnectedTo` wiring (including `u[2]` → `u2`), conditional components (`if` evaluated from parameters), and drops `Utilities.Assert`. From the directory it expands non-CDL child sequences (`instance__block` naming), resolves enumeration literals via `package.jsonld`, and infers port directions from class files.

It raises `CxfImportError` or `ValueError` (never silent wrong output) when a parameter lacks a value (`--param` / `parameters={...}`), a condition is not parameter-only, array instances appear, a referenced class file is missing, a connector has zero or two drivers, or kitControl has no mapping ([kitcontrol-coverage.md](kitcontrol-coverage.md)). Use flattening (`python -m bog_builder.cdl.flatten` on modelica-json JSON; [making-cdl.md](making-cdl.md)) for arrays or conditions CXF cannot evaluate. Older `S231P:` without `if` markers often hit double-driver errors—re-export with pinned modelica-json or flatten.

Fixture behaviour counts: [cxf-corpus.md](cxf-corpus.md); `python tools/cxf/corpus.py sweep DIR` on any modelica-json tree. CXF import is one build stage; BogCheck decode and optional station checks follow ([headless-validation.md](headless-validation.md), [station-parse-check.md](station-parse-check.md)).

## Python API

```python
from pathlib import Path

from bog_builder.cdl import cxf_to_cdl_document, import_cxf, normalize_cdl_graph

path = Path("examples/cdl_bogs/making_cdl/cxf/PyBogExamples/ZoneCoolingThermostat.jsonld")
builder = import_cxf(path)  # same as import_cdl_json(cxf_to_cdl_document(path))
builder.save("zone_cooling.bog")

builder = import_cxf(path, parameters={"TOn": 80}, policy="commissioning")

parity_doc = normalize_cdl_graph(cxf_to_cdl_document(path))
```

With JSON already loaded:

```python
import json

path = "examples/cdl_bogs/making_cdl/cxf/PyBogExamples/ZoneCoolingThermostat.jsonld"
cxf = json.loads(Path(path).read_text(encoding="utf-8"))
builder = import_cxf(cxf, cxf_dir="examples/cdl_bogs/making_cdl/cxf")
```

`bog_builder.cdl.cxf_importer.read_cxf` is the single-file reader; `import_cxf` and `cxf_jsonld_to_graph` (for obc parity) build on it.

## Normalized graph schema

`normalize_cdl_graph` turns flat CDL-JSON (or a document from CXF) into sorted JSON for diffing:

| Field | Meaning |
| --- | --- |
| `name` | Root sequence name |
| `blocks[]` | `{path, class, parameters}` per elementary instance |
| `connections[]` | `{from, to}` sorted |
| `inputs[]` | Optional boundary inputs with defaults |

CLI: `python -m bog_builder.cdl.graph_cli examples/cdl_bogs/sources/cxf/g36/economizer_high_limit.jsonld`

## obc parity (CI)

Elementary subjects in `validation/cxf_parity/manifest.json` are compared to obc's pinned normalizer (`validation/obc/normalize_cxf_graph.mts` vs `cxf_jsonld_to_graph`). Harness: `python -m validation.harness.cxf_parity_run`. Pins: `validation/pins.json`.

## G36 corpus

Flat CDL-JSON: `examples/cdl_bogs/sources/g36/*.json`. Matching CXF fixtures: `examples/cdl_bogs/sources/cxf/g36/*.jsonld` (from `python tools/cxf/generate_g36_cxf_fixtures.py`). CI normalizes graphs and runs offline `assert_valid_bog` plus link-count checks—not licensed Niagara runtime.