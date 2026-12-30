# Contributing to pybog

Issues and pull requests are welcome at <https://github.com/bbartling/pybog>. Pull requests target the `develop` branch.

## Set up

```bash
git clone https://github.com/bbartling/pybog.git
cd pybog
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

## Before you open a pull request

Run what CI runs (Python 3.10 through 3.14):

```bash
pytest -q
ruff check src tests validation run_all_examples.py run_all_playgrounds.py
```

Some documents and examples are generated, and tests fail when they are stale. Regenerate them instead of editing by hand:

| File | Command |
| --- | --- |
| `docs/kitcontrol/` (site reference) | `python tools/kitcontrol_coverage.py` |
| `docs/g36-official-sweep.md` | `python tools/g36_official/sweep.py report` |
| `context/llms.txt`, `context/llms-full.txt` | `python tools/generate_llm_docs.py --examples examples --output context` |

The example archives are not committed. `python examples/cdl_bogs/build_cdl_bogs.py -o out` builds all of them from the sources under `examples/cdl_bogs/sources/`.

## What a change needs

- **A test that fails without it.** For a lowering, assert on the blocks, links and property values in the archive, not only that a file was written.
- **A source for Niagara behavior.** Use the public kitControl documentation, a `.bog` saved by Workbench, a black-box BogCheck result, or an owner station check of a pybog-generated bog (documented result). If none of these shows how a block behaves, mark the lowering `undemonstrated` in `bog_builder.cdl.export_policy` so a `commissioning` export refuses it.
- **Numbers that come from running the code.** Counts in the docs are generated or checked by tests; do not type them in.
- **Accurate claims.** A BogCheck pass means the archive decodes under a Niagara runtime. It does not mean the logic was run in a station. See [docs/station-parse-check.md](docs/station-parse-check.md) for the validation levels and the wording to use for each.

Do not start a station or save into one from a script or an automated agent; the live check is done by a person on a disposable station.

The old kitControl guide PDF was removed from the tree; it remains in git history. Rewriting that path would need a force-push, so leave it there.

## Adding a CDL block

1. In `src/bog_builder/cdl/mapping.py`, move the class from `_NOT_MAPPED` to `_MAPPED` with its kind (`exact` or `approximate`) and a note that states the difference. Every class of the v14 CDL package has exactly one row; a name that is not in that package goes in `CDL_ALIAS_MAPPINGS`.
2. Lower it in `src/bog_builder/cdl/importer.py`, or as an installer in `compose.py` when it takes more than one stock block.
3. If the archive differs from the CDL for some parameter values, add the finding in `export_policy.py`.
4. Add an elementary example under `examples/cdl_bogs/sources/elementary/` and a test under `tests/cdl/`.
5. Regenerate the coverage table.

[https://bbartling.github.io/pybog/writing-cdl.html](https://bbartling.github.io/pybog/writing-cdl.html) walks a new CDL sequence from Modelica to a `.bog`.
