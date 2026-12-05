# Installation and running examples

## PyPI

```bash
pip install pybog
pip install pybog --upgrade   # frequent updates during active development
```

Package page: [https://pypi.org/project/pybog/](https://pypi.org/project/pybog/)

## Editable install for contributors

Development targets **Python 3.14** (see CI). **Python 3.10–3.13** remain in the compatibility matrix; PyPI declares `requires-python >= 3.8`.

```bash
python3.14 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest
ruff check .
```

To remove an editable install: `pip uninstall bog_builder`

## Output directory for generated `.bog` files

Example scripts accept `-o` / `--output_dir`. The default is the `examples` folder, or the directory in the **`PYBOG_OUTPUT_DIR`** environment variable:

```bash
export PYBOG_OUTPUT_DIR=/path/to/your/Niagara/station/files
python examples/pid_example.py
```

Or pass `-o` explicitly:

```bash
python examples/pid_example.py -o /path/to/workbench/station
```

On WSL, use `/mnt/c/...` paths to reach a Windows Workbench tree. Open the generated `.bog` in Niagara Workbench under your station.

## Run all examples

```bash
python run_all_examples.py
```

See the [examples/](../examples/) directory for HVAC, scheduling, PID, and playground scripts.

Pull requests that extend [examples/](../examples/) are welcome; large refactors are easier to review with a short heads-up in the PR description.