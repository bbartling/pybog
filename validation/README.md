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
| `cases.json` | Case manifest (step traces + LBNL models + G36 example imports) |
| `fixtures/step/` | PyBog CDL-JSON step traces |
| `fixtures/g36/` | Pairwise stimuli for `g36.import.*` cases (no Dymola reference) |
| `obc/step_cdl.mjs` | Node stepper for official obc CDL JS factories |
| `cxf/` | Flat CXF for OCE elementary step cases |
| `oce_vectors/` | `oce/vectors/v1` files for `oce verify` |
| `references/` | Vendored LBNL Dymola traces |
| `harness/` | Python runners and report generator |
| `obc/compare.mjs` | Node replay/compare (offline obc `out/` models) |
| `pins.json` | Pinned third-party commits |

## obc offline note

The NF app / BOPTEST workflow in obc’s README needs a running Normal Framework server. **This harness does not use that path.** It only `require()`s the pre-translated JavaScript under obc’s `out/` directory and steps `TimeManager`, matching obc’s own `test/reference.cjs` tests.

## Psychrometrics and G36 TimeSuppression

LBNL Dymola traces for `WetBulb_TDryBulPhi`, `DewPoint_TDryBulPhi`,
`SpecificEnthalpy_TDryBulPhi`, and `ASHRAE.G36.Generic.TimeSuppression`
(positive and negative start time) are replayed from CDL-JSON documents under
`cdl_documents/`. PyBog emits stock `kitControl:Psychrometric` or
`kitControl:GreaterThan` on the wire sheet and uses the official CDL
algorithms offline. OCE runs official class names; TimeSuppression is
expanded to elementary CDL before CXF. When a Dymola trace starts before
t = 0, the OCE harness shifts source `startTime` values (including the
CDL default of 0) so the vector clock can start at 0, and steps at the
case `dt` so discrete blocks land on their sample periods.


## Derivative, math functions, and MultiOr

Official CDL `Reals.Sin`, `Cos`, `Tan`, `Asin`, `Acos`, `Atan`,
`Atan2`, `Exp`, `Log`, `Log10`, and `Sqrt` map to the matching stock
`kitControl` math blocks (exact). `Reals.Derivative` emits stock
`kitControl:Derivative` on the wire sheet and uses the official filtered
CDL algorithm offline. `Logical.MultiOr` is a chained `kitControl:Or`,
same pattern as `MultiAnd`.

All of these rows replay vendored LBNL Dymola reference traces
(`references/CDL_Reals_Validation_*.txt`, `CDL_Logical_Validation_MultiOr.txt`).

## Integers, thresholds, rounding, and current CDL names

Current official names `Reals.Multiply` and `Reals.Divide` map to stock
`kitControl:Multiply` / `Divide`. `AddParameter`, `GreaterThreshold`,
`LessThreshold`, and the integer threshold blocks wire a `NumericConst` into
the stock comparison or `Add`; CDL hysteresis (`h > 0`, also on `Reals.Less`)
is applied offline on top of stock `GreaterThan` / `LessThan`. `MultiMax` /
`MultiMin` are chained `Maximum` / `Minimum`. `Reals.Round` and
`Conversions.RealToInteger` round half away from zero using only stock
`Multiply`, `AbsValue`, `Add`, `Modulus`, `Subtract`, `GreaterThan`,
`NumericSwitch`, and `Divide` (the remainder only ever sees non-negative input).
Integer blocks use the numeric wire-sheet blocks (approximate: no integer
overflow semantics).

`Reals.Sources.TimeTable` is supported only as an offline replay source for
the official integer validation models; there is no stock table source, so a
sequence that contains it cannot be saved to a `.bog`.

Validation documents are converted from the obc CXF export of the official
validation models. Dymola traces are vendored as
`references/CDL_{Reals,Integers,Conversions}_Validation_<Name>.txt`. OCE
receives Integer connectors and exact expectations for Integer outputs; the
TimeTable rows are marked unsupported for OCE because the harness does not
emit TimeTable to CXF.

## CI

See `.github/workflows/cdl-validation.yml`.

## G36 example sequences (pairwise)

The `g36.import.*` rows are simplified example CDL-JSON sequences, not official LBNL
validation models, and they have no Dymola reference traces. The harness drives the
same fixture inputs through:

- **PyBog** — `import_cdl_json` plus `TimedSimulationGraph`
- **OCE** — official CDL (after normalizing aliases such as `Division` → `Divide`
  and expanding `Reals.GreaterEqual` to `Not(Less)`), converted to CXF
- **obc** — the same normalized document, stepped with official JS factories
  under `out/` via `obc/step_cdl.mjs`

Outputs are compared pairwise with the documented tolerance
`abs(a-b) <= tol * max(1.0, abs(a), abs(b))`. The default `tol` is
`defaults.lbnl_tol` in `cases.json` (currently 0.001), read by the G36 runner;
a case may override it with `tol` or `lbnl_tol`. Booleans must both be booleans
and must match exactly. If the pinned toolchain is present but an engine cannot
officially run a block (for example unofficial `Reals.G36.TrimAndRespond`, whose
official counterpart is `ASHRAE.G36.Generic.TrimAndRespond` with different
parameters and ports), the row is **unsupported** with that reason. `skip` is
used when `OCE_BIN` or `OBC_ROOT` is unset (or not a usable file/directory),
and also for engines that a case kind does not compare — the three elementary
step-trace rows skip obc even when `OBC_ROOT` is set, because those fixtures
use explicit expected tables rather than official JS replay.


## Known offline-simulator limits (event-style blocks)

These follow from how the emitted wire sheet behaves on the controller, so the simulator mirrors them instead of hiding them:

- **Back-to-back `Change` events.** `Logical.Change` is emitted as two stock `OneShot` blocks joined by an `Or`. Two transitions on consecutive steps keep the `Or` output high for both steps, so a downstream `TriggeredSampler` (a rising-edge `NumericLatch`) sees one edge, not two. A boolean line cannot carry two distinct events without a gap.
- **Sampler-to-edge chains.** A `TriggeredSampler` whose output feeds an edge detector that clocks a second sampler resolves in one evaluation pass: the second sampler sees the new edge one step later. The simulator settles combinational logic twice per step, not to a fixed point, to match the scan-order latency of the controller.
- **State keys.** Edge and sampler history is stored under `<block>#in`, `<block>#clk`, and `<block>#trig`, so a block id such as `e__in` cannot overwrite another block's state.
