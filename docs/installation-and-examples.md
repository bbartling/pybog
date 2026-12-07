# Installation and running examples

## Install

```bash
pip install pybog
```

This installs the `bog_builder` package and the `pybog` command. Python 3.10 or newer is required; CI runs 3.10 through 3.14.

## Install from source

The examples, tests and tools on this page live in the repository, not in the package. To run them, or to work on pybog:

```bash
git clone https://github.com/bbartling/pybog.git
cd pybog
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

With [uv](https://docs.astral.sh/uv/):

```bash
uv pip install -e ".[dev]"
```

Run tests and lint (same as CI):

```bash
pytest -q
ruff check src tests validation run_all_examples.py run_all_playgrounds.py
```

To remove either install: `pip uninstall pybog` (the importable package is `bog_builder`).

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