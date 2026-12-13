![pybog](https://raw.githubusercontent.com/bbartling/pybog/develop/pybog_image.png)

# pybog

pybog translates control sequences written in CDL (the Control Description Language of ASHRAE Standard 231) into Niagara `.bog` wire sheets. It reads a sequence as CXF or CDL-JSON and writes it with the stock `kitControl` blocks that ship with Niagara 4, so no custom module is needed. Where a stock block cannot reproduce a CDL block exactly, pybog reports the difference for that sequence and can refuse to write the file.

## Install

```bash
pip install pybog
```

Python 3.10 or newer. The distribution installs the `bog_builder` package and the `pybog` command.

## Quick start

CXF is the JSON-LD exchange format of Standard 231. [modelica-json](https://github.com/lbl-srg/modelica-json) writes it from a CDL sequence in a Modelica `.mo` file. With `MODELICAPATH` set to the Modelica Buildings Library and the folder that holds your package:

```bash
node modelica-json/app.js -i MyPackage/MySequence.mo -o cxf --elementary -d out
pybog convert out/cxf/MyPackage/MySequence.jsonld -o my_sequence.bog
```

Open `my_sequence.bog` in Niagara Workbench. The sequence is one folder of linked blocks, with a text note on the wire sheet that lists its inputs, outputs and every block that differs from the CDL. Before importing a generated `.bog` onto a live station or JACE in production, run your own Application Director check for errors.

The same step from Python:

```python
import json
from bog_builder.cdl import import_cxf

builder = import_cxf(json.load(open("out/cxf/MyPackage/MySequence.jsonld")))
builder.save("my_sequence.bog")
for finding in builder.export_diagnostics:
    print(finding)
```

Two options matter early:

- `--param NAME=VALUE` gives a value to a parameter of the sequence that has no default (`parameters={...}` in Python).
- `--policy commissioning` refuses to write a sequence whose archive is known to differ from the CDL. The default, `exploratory`, writes it and lists the differences.

![A CDL hysteresis block compiled with pybog convert, the resulting Niagara Workbench wire sheet, and a close-up of its feedback loop.](docs/media/pybog-flow.gif)

Try the [hysteresis example](docs/media/src/deadband.json) or [inspect its Workbench wire sheet](docs/media/src/hysteresis-workbench.png). Above 2, the output turns on. When the input falls to 1.5, the feedback loop holds it on until the input drops below 1.

[65-class qualification tracker](docs/approximate-65.md) Â· [Full CDL coverage table](docs/kitcontrol-coverage.md)

Future directions include broader [Python replay (#80)](https://github.com/bbartling/pybog/issues/80) and a proposed [WebAssembly target for edge hosts (#117)](https://github.com/bbartling/pybog/issues/117).

[CXF.md](https://github.com/bbartling/pybog/blob/develop/docs/CXF.md) describes the input in detail, and [making-cdl.md](https://github.com/bbartling/pybog/blob/develop/docs/making-cdl.md) walks a new sequence from Modelica to a `.bog`, including the modelica-json setup.

## What is supported

- **CDL blocks.** Of the 132 elementary block classes in the CDL package of the Modelica Buildings Library v14.0.0, 127 classes are mapped: 39 exact, 65 with a documented difference, and 23 that only run in the offline simulator and cannot be saved. The other 5 are not mapped; one of them stops the import with an error that names it and says why. The 65 approximate classes are the current qualification set ([approximate-65.md](docs/approximate-65.md)). [kitcontrol-coverage.md](https://github.com/bbartling/pybog/blob/develop/docs/kitcontrol-coverage.md) lists each class, the `kitControl` blocks it becomes, and what backs the mapping.
- **Guideline 36 sequences** from the Modelica Buildings Library v14.0.0. Of 187 sequence classes, 180 flatten to elementary blocks, 144 save as a `.bog`, and 67 pass the `commissioning` policy. [g36-official-sweep.md](https://github.com/bbartling/pybog/blob/develop/docs/g36-official-sweep.md) lists what blocks the rest.
- **Input.** CXF directly, read from the directory modelica-json wrote: sequences inside the sequence are expanded from their files, and `if` conditions are evaluated from the parameters. A sequence with array instances, or a parameter with no value that you do not supply, has to be flattened first with `python -m bog_builder.cdl.flatten`; this still covers many Guideline 36 sequences.
- **A Python builder**, `BogFolderBuilder`, for writing `kitControl` logic by hand ([builder tutorial](https://github.com/bbartling/pybog/blob/develop/docs/builder-tutorial.md)), and `python -m bog_builder.analyzer` to inspect or diff archives.

## Validation and limits

Checks run in this order. Each one proves less than its name may suggest.

| Check | What it shows | Where it runs |
| --- | --- | --- |
| Link checks in the builder | Slots exist, slot types match, and an input has one driver | Every `add_link` call |
| `bog_builder.bog_inspect` | The written archive has unique handles and every link resolves | CI, or `assert_valid_bog(path)` |
| Offline simulation | pybog's Python model of the block graph matches reference traces for the cases in `validation/RESULTS.md` | CI |
| BogCheck | The archive decodes under the runtime of a local, licensed Niagara install | By hand; not in CI |
| Station check | The station starts and activates the links | By a person, on a disposable station |

Limits to know before using a generated file:

- **BogCheck is headless and decodes archives. It is not a station test.** A pass means Niagara can read the file and resolve its types, slots and links. It says nothing about what the logic does when it runs.
- **The offline simulation is not Niagara.** It executes pybog's own model of each `kitControl` block, so it can agree with the CDL where a station would not.
- **Behavior in a running station has not been fully verified.** Timing and execution order are largely untested. Stock PI (`Reals.PID` with `Td = 0`, including `k â‰  1`) may pass `commissioning` after the 2026-12-12 and 2026-12-13 station checks. Derivative action, discarded `Utilities.Assert`, and `PIDWithReset` triggerâ†’`y_reset` still block. Five matrix classes are not mapped.
- **`commissioning` refuses known differences only.** A sequence that passes it can still differ from the CDL in ways nobody has found.

[export-policy.md](https://github.com/bbartling/pybog/blob/develop/docs/export-policy.md) explains the findings, and [station-parse-check.md](https://github.com/bbartling/pybog/blob/develop/docs/station-parse-check.md) the full ladder. Read the [disclaimer](https://github.com/bbartling/pybog/blob/develop/docs/disclaimer.md) before loading a generated file on equipment.

## Development

Only needed to work on pybog itself, or to run the examples and tools in the repository:

```bash
git clone https://github.com/bbartling/pybog.git
cd pybog
pip install -e ".[dev]"
pytest -q
ruff check src tests validation run_all_examples.py run_all_playgrounds.py
```

## Contributing

See [CONTRIBUTING.md](https://github.com/bbartling/pybog/blob/develop/CONTRIBUTING.md). Changes are listed in [CHANGELOG.md](https://github.com/bbartling/pybog/blob/develop/CHANGELOG.md).

## License

MIT. See [LICENSE](https://github.com/bbartling/pybog/blob/develop/LICENSE).

The package includes class descriptions taken from the Modelica Buildings Library (`bog_builder/cdl/cdl_class_docs.json`). They remain under that library's license, which is distributed with pybog unchanged: [LICENSE-modelica-buildings.html](https://github.com/bbartling/pybog/blob/develop/LICENSE-modelica-buildings.html).
