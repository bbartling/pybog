# Installation and running examples

## Install from source

PyBog is installed from this repository, not from a package index.

```bash
git clone https://github.com/bbartling/pybog.git
cd pybog
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

CI runs on **Python 3.10–3.14** (3.14 is primary). The package declares `requires-python >= 3.10` in `pyproject.toml`.

With [uv](https://docs.astral.sh/uv/):

```bash
uv pip install -e ".[dev]"
```

Run tests and lint (same as CI):

```bash
pytest -q
ruff check src tests run_all_examples.py run_all_playgrounds.py
```

To remove an editable install: `pip uninstall pybog` (the importable package is `bog_builder`).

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

CDL-generated examples:

```bash
python examples/cdl_bogs/build_cdl_bogs.py
```

See [examples/cdl_bogs/](../examples/cdl_bogs/README.md) for CDL-generated sequences, and [examples/](../examples/) and [playgrounds/](../playgrounds/) for single-block kitControl primitives (PID, schedules, lead/lag, linear reset, math). Retired hand-written sequences are in [archive/](../archive/README.md), unmaintained.

Pull requests that add CDL sequences or kitControl primitives are welcome; large refactors are easier to review with a short heads-up in the PR description.