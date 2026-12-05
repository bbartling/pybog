# pybog

**pybog** is a Python toolkit for building Niagara `kitControl` wire sheets as a typed, validated component graph and writing them to `.bog` files. The longer-term direction is a compiler pipeline from CDL (ASHRAE Standard 231) representations into Niagara wire-sheet logic, with validation and parity testing along the way.

![pybog wire-sheet example](https://raw.githubusercontent.com/bbartling/pybog/develop/pybog_image.png)

## Project status

**Today.** pybog builds typed, validated Niagara `kitControl` wire sheets and writes them to `.bog` files. Links are checked against a slot ontology, and mismatched types receive automatic converter blocks where supported. An analyzer and comparator can parse `.bog` / `.dist` archives, and the example library is covered by golden XML tests. Generated files have been validated so far by importing them into Niagara Workbench by hand.

An early CDL (ASHRAE 231) front end maps elementary blocks to `kitControl`: **16 exact**, **9 approximate**, and **1 unsupported** (Trim and Respond). A Python simulator can step a subset of those blocks offline; initial parity on Add, Greater, and And is **9 / 9 signals** against bundled reference traces. Composite CDL-JSON import is limited to exact elementary blocks. Mapping detail: [docs/CDL_COVERAGE.md](docs/CDL_COVERAGE.md).

**Where it left off.** Headless validation against a Niagara runtime is designed but not built. Composite CDL import for full sequences, CDL-aligned PID and timer semantics, and Guideline 36 patterns (including Trim and Respond as custom palette blocks) are not started.

**Next up.** Details and checkboxes: [docs/ROADMAP.md](docs/ROADMAP.md). Immediate direction:

- Headless validation via Niagara runtime decode and a test station
- Composite CDL-JSON import
- PID and timer semantics aligned with CDL reference behavior
- Guideline 36 sequences, including Trim and Respond as custom palette blocks
- Simulator parity against LBNL reference traces, cross-checked with other CDL engines
- Testing on the latest Niagara 4, then Niagara 5

## Install

```bash
pip install pybog
```

For development (matches CI; also tested on Python 3.10–3.13):

```bash
python3.14 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

PyPI: [https://pypi.org/project/pybog/](https://pypi.org/project/pybog/)

## Quick start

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

Import the `.bog` in Niagara Workbench, or run an [example script](examples/) with `-o /path/to/station` or `PYBOG_OUTPUT_DIR` set. See [docs/installation-and-examples.md](docs/installation-and-examples.md).

## Features

- **Typed slot validation** — links are checked against a slot ontology; mismatched types get automatic Niagara converter blocks where supported.
- **Analyzer & comparator** — parse `.bog`/`.dist` archives to JSON, chart `kitControl` usage, and diff two graphs.
- **Golden-tested examples** — regression tests keep example wire sheets stable across changes.

More depth: [architecture](docs/architecture.md) · [API reference](docs/api-reference.md) · [analyzer](docs/analyzer.md)

## Documentation

| Topic | Guide |
| --- | --- |
| Install, env vars, running examples | [installation-and-examples.md](docs/installation-and-examples.md) |
| Builder tutorial & raw XML | [builder-tutorial.md](docs/builder-tutorial.md) |
| Typed graph & converters | [architecture.md](docs/architecture.md) |
| `BogFolderBuilder` API | [api-reference.md](docs/api-reference.md) |
| Graph traversal | [graph-traversal.md](docs/graph-traversal.md) |
| Analyzer / comparator | [analyzer.md](docs/analyzer.md) |
| `kitControl` coverage checklist | [kitcontrol-components.md](docs/kitcontrol-components.md) |
| LLM context bundles | [llm-context.md](docs/llm-context.md) |
| Conversational agent workflow | [ai-agent-workflow.md](docs/ai-agent-workflow.md) |
| Community | [community.md](docs/community.md) |

## License

MIT — see [LICENSE](LICENSE). [Disclaimer](docs/disclaimer.md) for generated `.bog` files.