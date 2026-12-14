![pybog](https://raw.githubusercontent.com/bbartling/pybog/develop/pybog_image.png)

# pybog

Translate CDL control sequences (ASHRAE Standard 231) into Niagara `.bog` wire sheets.
Stock `kitControl` blocks only — no custom Niagara module. Where stock cannot match CDL,
pybog reports the difference and can refuse to write the file.

- **Input:** CXF (JSON-LD from [modelica-json](https://github.com/lbl-srg/modelica-json)) or CDL-JSON.
- **Output:** one folder of linked Niagara blocks, plus a wire-sheet note of inputs, outputs, and stand-ins.
- **Policies:** `exploratory` writes and lists differences; `commissioning` refuses known mismatches.
- **Coverage:** 132 Buildings v14 elementary classes accounted for — see the [65-class tracker](docs/approximate-65.md) and [full table](docs/kitcontrol-coverage.md).

## Where to look

| | |
|---|---|
| Install / CLI | [PyPI](https://pypi.org/project/pybog/) · `pip install pybog` |
| CXF and Modelica → `.bog` | [CXF.md](docs/CXF.md) · [making-cdl.md](docs/making-cdl.md) |
| What is mapped | [kitcontrol-coverage.md](docs/kitcontrol-coverage.md) · [approximate-65.md](docs/approximate-65.md) |
| Export findings | [export-policy.md](docs/export-policy.md) · [disclaimer](docs/disclaimer.md) |
| Hand-built sheets | [builder tutorial](docs/builder-tutorial.md) |
| Agents | [AGENTS.md](AGENTS.md) · [CONTRIBUTING.md](CONTRIBUTING.md) |

## Quick start

```bash
pip install pybog
```

Python 3.10+. With modelica-json and the Modelica Buildings Library on `MODELICAPATH`:

```bash
node modelica-json/app.js -i MyPackage/MySequence.mo -o cxf --elementary -d out
pybog convert out/cxf/MyPackage/MySequence.jsonld -o my_sequence.bog
```

```python
from bog_builder.cdl import import_cxf
import json

builder = import_cxf(json.load(open("out/cxf/MyPackage/MySequence.jsonld")))
builder.save("my_sequence.bog")
```

Use `--policy commissioning` when the archive must not silently differ from CDL.
Use `--param NAME=VALUE` for sequence parameters with no default.

![A CDL hysteresis block compiled with pybog convert, the resulting Niagara Workbench wire sheet, and a close-up of its feedback loop.](docs/media/pybog-flow.gif)

Try the [hysteresis example](docs/media/src/deadband.json) or [inspect its Workbench wire sheet](docs/media/src/hysteresis-workbench.png).

Before loading a generated `.bog` onto a live station or JACE, run your own Application Director check.
BogCheck (headless decode) is not a station test — see [station-parse-check.md](docs/station-parse-check.md).

## Development

```bash
git clone https://github.com/bbartling/pybog.git
cd pybog
pip install -e ".[dev]"
pytest -q
```

## Support

Questions: [Discord](https://discord.gg/qjT3w9y3pu).

MIT license. See [LICENSE](LICENSE), [CHANGELOG.md](CHANGELOG.md), and
[LICENSE-modelica-buildings.html](LICENSE-modelica-buildings.html) for bundled CDL class descriptions.
