# CDL validation harness

Cross-check PyBog’s offline CDL simulator against:

- **Open Control Engine** ([open-control-engine](https://github.com/jscott3201/open-control-engine)) via the `oce` CLI and flat CXF subjects
- **obc** ([normalframework/obc](https://github.com/normalframework/obc)) by stepping translated Modelica Buildings validation models in Node (no Normal Framework server required for this path)

Ground truth for time-series cases is the **LBNL Modelica Buildings Library** Dymola reference results (`Buildings/Resources/ReferenceResults/Dymola`), vendored under `references/` with citations in `SOURCES.md`.

## Quick run (PyBog only)

```bash
pip install -e ".[dev]"
pytest tests/test_cdl_validation.py -q
```

## Full parity table

```bash
export OBC_ROOT=/path/to/obc   # checkout at commit in pins.json
export OCE_BIN=/path/to/oce    # open-control-engine at `pins.json` commit
export VALIDATION_RESULTS_STAMP='pins.json pinned toolchains (full cross-engine run)'
PYTHONPATH=src:. python -m validation.harness
```

Writes `validation/RESULTS.md`.

## Layout

| Path | Role |
| --- | --- |
| `cases.json` | Case manifest (step traces + LBNL validation models) |
| `fixtures/step/` | PyBog CDL-JSON step traces |
| `cxf/` | Flat CXF for OCE elementary step cases |
| `oce_vectors/` | `oce/vectors/v1` files for `oce verify` |
| `references/` | Vendored LBNL Dymola traces |
| `harness/` | Python runners and report generator |
| `obc/compare.mjs` | Node replay/compare (offline obc `out/` models) |
| `pins.json` | Pinned third-party commits |

## obc offline note

The NF app / BOPTEST workflow in obc’s README needs a running Normal Framework server. **This harness does not use that path.** It only `require()`s the pre-translated JavaScript under obc’s `out/` directory and steps `TimeManager`, matching obc’s own `test/reference.cjs` tests.

## CI

See `.github/workflows/cdl-validation.yml`.