![pybog](https://raw.githubusercontent.com/bbartling/pybog/develop/pybog_image.png)

# pybog

Translate CDL control sequences (ASHRAE Standard 231) into Niagara `.bog` wire sheets.
Stock `kitControl` blocks only — no custom Niagara module. Where stock cannot match CDL,
pybog reports the difference and can refuse to write the file.

- **Input:** CXF (JSON-LD from [modelica-json](https://github.com/lbl-srg/modelica-json)) or CDL-JSON.
- **Output:** one folder of linked Niagara blocks, plus a wire-sheet note of inputs, outputs, and stand-ins.
- **Policies:** `exploratory` writes and lists differences; `commissioning` refuses known mismatches.
- **Coverage:** 132 Buildings v14 elementary classes accounted for — see the [65-class tracker](https://github.com/bbartling/pybog/blob/develop/docs/approximate-65.md) and [full table](https://github.com/bbartling/pybog/blob/develop/docs/kitcontrol-coverage.md).

## Where to look

| | |
|---|---|
| Install / CLI | [PyPI](https://pypi.org/project/pybog/) · `pip install pybog` |
| CXF and Modelica → `.bog` | [CXF.md](https://github.com/bbartling/pybog/blob/develop/docs/CXF.md) · [making-cdl.md](https://github.com/bbartling/pybog/blob/develop/docs/making-cdl.md) |
| What is mapped | [kitcontrol-coverage.md](https://github.com/bbartling/pybog/blob/develop/docs/kitcontrol-coverage.md) · [approximate-65.md](https://github.com/bbartling/pybog/blob/develop/docs/approximate-65.md) |
| Export findings | [export-policy.md](https://github.com/bbartling/pybog/blob/develop/docs/export-policy.md) · [disclaimer](https://github.com/bbartling/pybog/blob/develop/docs/disclaimer.md) |
| Hand-built sheets | [builder tutorial](https://github.com/bbartling/pybog/blob/develop/docs/builder-tutorial.md) |
| Agents | [AGENTS.md](https://github.com/bbartling/pybog/blob/develop/AGENTS.md) · [CONTRIBUTING.md](https://github.com/bbartling/pybog/blob/develop/CONTRIBUTING.md) |

## Quick start

```bash
pip install pybog
```

Python 3.10+. With modelica-json, the Modelica Buildings Library, and the folder that holds your package on `MODELICAPATH`:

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

Use `--policy commissioning` to refuse sequences with known differences from CDL. An accepted
archive can still differ in ways not yet found — validate on a station before deployment.
Use `--param NAME=VALUE` for sequence parameters with no default.

![A CDL hysteresis block compiled with pybog convert, the resulting Niagara Workbench wire sheet, and a close-up of its feedback loop.](https://raw.githubusercontent.com/bbartling/pybog/develop/docs/media/pybog-flow.gif)

Try the [hysteresis example](https://github.com/bbartling/pybog/blob/develop/docs/media/src/deadband.json) or [inspect its Workbench wire sheet](https://github.com/bbartling/pybog/blob/develop/docs/media/src/hysteresis-workbench.png).

Before loading a generated `.bog` onto a live station or JACE, run your own Application Director check.
BogCheck (headless decode) is not a station test — see [station-parse-check.md](https://github.com/bbartling/pybog/blob/develop/docs/station-parse-check.md).

## Development

```bash
git clone https://github.com/bbartling/pybog.git
cd pybog
pip install -e ".[dev]"
pytest -q
```

## Support

Questions: [Discord](https://discord.gg/qjT3w9y3pu).

MIT license. See [LICENSE](https://github.com/bbartling/pybog/blob/develop/LICENSE), [CHANGELOG.md](https://github.com/bbartling/pybog/blob/develop/CHANGELOG.md), and
[LICENSE-modelica-buildings.html](https://github.com/bbartling/pybog/blob/develop/LICENSE-modelica-buildings.html) for bundled CDL class descriptions.
