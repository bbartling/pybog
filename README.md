# pybog

PyBog is a Python library for building Niagara `kitControl` wire sheets as a typed component graph and writing them to `.bog` files. It validates links against a slot ontology, can import ASHRAE Standard 231 (CDL) JSON into `kitControl` blocks, and is intended to grow into a full CDL-to-Niagara compiler with offline parity checks.

![pybog wire-sheet example](https://raw.githubusercontent.com/bbartling/pybog/develop/pybog_image.png)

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

## Status and roadmap

| Item | Status |
| --- | --- |
| Typed `kitControl` graph, slot validation, converters | Done |
| CDL-JSON import (21 exact / 15 approximate / 2 unsupported mappings) | In progress — [CDL_COVERAGE.md](docs/CDL_COVERAGE.md), [examples/cdl_bogs/](examples/cdl_bogs/README.md) |
| Offline CDL parity simulator (Add, Greater, And traces) | In progress |
| Full CDL sequences, G36 trim/respond, PID semantics | Planned |
| Headless Niagara `.bog` validation — [headless-validation.md](docs/headless-validation.md) | Planned |
| Niagara 4.x / 5.x field testing | Planned |

Details: [docs/ROADMAP.md](docs/ROADMAP.md).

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

## License

MIT — see [LICENSE](LICENSE). [Disclaimer](docs/disclaimer.md) for generated `.bog` files.