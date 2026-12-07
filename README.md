# pybog

pybog generates Niagara N4 wire sheets (`.bog` files) from Python, including from ASHRAE Standard 231P CDL sequences, instead of assembling blocks by hand in Workbench.

- Typed Python builder for `kitControl` components, with link and slot validation
- CXF (ASHRAE S231 JSON-LD) importer — primary CDL path; CDL-JSON secondary — 112 CDL elementary blocks: 107 lower to stock `kitControl` blocks (39 exact, 68 approximate) and 5 run in the offline simulator only ([CXF.md](docs/CXF.md), [kitcontrol-coverage.md](docs/kitcontrol-coverage.md))
- Official ASHRAE Guideline 36 sequences from the Modelica Buildings Library v14.0.0: 180 of 187 flatten from CDL, 141 save as stock-`kitControl` `.bog` files and 56 pass the `commissioning` export policy ([g36-official-sweep.md](docs/g36-official-sweep.md))
- 75 elementary CDL examples, and a guide to writing your own CDL block ([making-cdl.md](docs/making-cdl.md))
- Headless `.bog` decode checks with BogCheck under a local Niagara 4.15 `nre` (archive decode only, not a station test)
- Cross-engine validation against LBNL Dymola reference traces and other CDL engines

![pybog wire-sheet example](https://raw.githubusercontent.com/bbartling/pybog/develop/pybog_image.png)

## Validating bogs

Validation is staged; later steps are stronger but may need a local Niagara install.

1. **Builder** — `add_link` slot and type checks (`bog_builder.type_maps`; `strict_link_validation` for station packs).
2. **Pack / pytest** — handle uniqueness and `bog_inspect` where applicable (`examples/station_checks/`).
3. **BogCheck** — archive **decode** under `nre` ([headless-validation.md](docs/headless-validation.md)); PASS means decodes, not runs.
4. **Optional live station parse check** — human-in-the-loop station start and Application Director / console log review ([station-parse-check.md](docs/station-parse-check.md)). Agents must **ask** the human; never auto-start production stations.

## Install

Clone the repository and install in editable mode. Python **3.10–3.14** is tested in CI (3.14 is the primary dev version).

```bash
git clone https://github.com/bbartling/pybog.git
cd pybog
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest
```

With [uv](https://docs.astral.sh/uv/):

```bash
uv pip install -e ".[dev]"
# or, if you add a uv.lock: uv sync
```

## Example

```python
from bog_builder.builder import BogFolderBuilder

builder = BogFolderBuilder("SubtractionLogic")
builder.add_numeric_writable("Input_A", default_value=100.0)
builder.add_numeric_writable("Input_B", default_value=40.0)
builder.add_numeric_writable("Difference")
builder.add_subtract("Subtract")
builder.add_link("Input_A", "out", "Subtract", "inA")
builder.add_link("Input_B", "out", "Subtract", "inB")
builder.add_link("Subtract", "out", "Difference", "in16")
builder.save("SubtractionLogic.bog")
```

Import the `.bog` in Niagara Workbench. Example scripts accept `-o /path/to/output` or `PYBOG_OUTPUT_DIR`; see [docs/installation-and-examples.md](docs/installation-and-examples.md).

## Rebuild every CDL example

One command rebuilds every committed CDL example (elementary blocks, importer fixtures, the official G36 sequences and the worked example in [making-cdl.md](docs/making-cdl.md)) from its CDL-JSON source:

```bash
python examples/cdl_bogs/build_cdl_bogs.py -o out
```

On Windows with a licensed Niagara 4 install, `--bogcheck` also decodes every archive it wrote with BogCheck under that install's `nre` (archive decode only, not a station test):

```powershell
python examples/cdl_bogs/build_cdl_bogs.py -o out --bogcheck C:\Niagara\Niagara-4.15
```

## Status and roadmap

| Item | Status |
| --- | --- |
| Typed `kitControl` graph, slot validation, converters | Done |
| CXF / CDL-JSON import (39 exact / 68 approximate / 0 unsupported; 5 offline only) | In progress — [CXF.md](docs/CXF.md), [CDL_COVERAGE.md](docs/CDL_COVERAGE.md), [examples/cdl_bogs/](examples/cdl_bogs/README.md) |
| Offline CDL parity simulator (Add, Greater, And traces) | In progress |
| Official G36 sequences (180 flattened, 141 save, 56 pass `commissioning`) | In progress — [g36-official-sweep.md](docs/g36-official-sweep.md) |
| Headless Niagara `.bog` **decode** with 4.15 BogCheck (`tools/bogcheck`) — [headless-validation.md](docs/headless-validation.md). Station runtime is UNTESTED. | Done (decode) |
| Niagara 4.x / 5.x field testing | Planned |

Details: [docs/ROADMAP.md](docs/ROADMAP.md).

## How the three engines split the work

PyBog emits Niagara `kitControl` wire sheets (`.bog` files) from CXF or CDL-JSON. Two independent engines check the same sequences:

- **obc** (the Normal Framework CDL compiler, pinned in `validation/pins.json`) is the reference compiler and structure check. Official CDL JS factories are also stepped on example sequences that have no Dymola trace.
- **Open Control Engine (OCE)** is an independent simulation check against the same reference traces, or pairwise against PyBog and obc when no reference exists.

`validation/RESULTS.md` records `pass` / `fail` / `skip` / `unsupported` for each case. Each generated CDL example `.bog` (under `examples/cdl_bogs/elementary` and `examples/cdl_bogs/importer_fixtures`) carries a wire-sheet text note (`b:WsTextBlock`, the same object Workbench creates for a note) that explains in plain English what the sequence does, its inputs and outputs, how faithful the export is, the three verdicts with the pinned OCE and obc revisions, and the source fingerprint.

## Documentation

| Topic | Guide |
| --- | --- |
| Install and examples | [installation-and-examples.md](docs/installation-and-examples.md) |
| Builder tutorial | [builder-tutorial.md](docs/builder-tutorial.md) |
| Architecture and types | [architecture.md](docs/architecture.md) |
| API reference | [api-reference.md](docs/api-reference.md) |
| Analyzer / comparator | [analyzer.md](docs/analyzer.md) |
| `kitControl` checklist | [kitcontrol-components.md](docs/kitcontrol-components.md) |
| CDL mapping | [CDL_COVERAGE.md](docs/CDL_COVERAGE.md) |
| CXF input and parity graph | [CXF.md](docs/CXF.md) |
| kitControl blocks per CDL block | [kitcontrol-coverage.md](docs/kitcontrol-coverage.md) |
| Writing CDL, Modelica to `.bog` | [making-cdl.md](docs/making-cdl.md) |
| Validating bogs (ladder + optional live check) | [station-parse-check.md](docs/station-parse-check.md) |
| Headless decode (BogCheck) | [headless-validation.md](docs/headless-validation.md) |

## License

MIT — see [LICENSE](LICENSE). [Disclaimer](docs/disclaimer.md) for generated `.bog` files.
