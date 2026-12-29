# AI Modelica / CDL benchmark

Research harness for scoring coding agents on HVAC sequences in **OpenModelica CDL** (`AIBench` package) through compile, CDL validation, simulation, behavioral equivalence, and **pybog** export.

## Layout

| Path | Purpose |
|------|---------|
| `tasks/` | Task specs (interface + tolerances) |
| `reference/AIBench/` | Gold Modelica blocks (verified in `pybog-toolchain` image) |
| `submissions/<model-id>/` | Contestant trees (`attempt_0/`, `final/`, `log.json`) |
| `bench/score.py` | Five-stage funnel scorer |
| `bench/report.py` | Figures + `results/REPORT.md` |
| `results/` | `scores.csv`, `scores.json`, `figures/` |

## Run (Linux + Docker)

Pin the same digest as PyBog 0.4.0 (`pybog doctor`), then:

```bash
export PYBOG_TOOLCHAIN_IMAGE=ghcr.io/bbartling/pybog-toolchain@sha256:0eb0fb3b0d2888a52e5c9b6ea5b1f804b6d32dd3186d84cfcf2ff4314b4f9584
docker pull "$PYBOG_TOOLCHAIN_IMAGE"
docker run --rm --network none \
  -v "$PWD/../../..:/repo:ro" \
  -v "$PWD/results:/results:rw" \
  -e PYBOG_IN_TOOLCHAIN=1 \
  -w /repo/research/ai-modelica-bench \
  "$PYBOG_TOOLCHAIN_IMAGE" \
  python3 bench/score.py --results /results
docker run --rm \
  -v "$PWD/results:/results:rw" \
  -w /results \
  "$PYBOG_TOOLCHAIN_IMAGE" \
  python3 -c "import matplotlib; import bench.report"  # or use host Python
python3 bench/report.py --results results
```

Without OpenModelica, stages are marked `skipped: no compiler`.

## Add a contestant

1. Create `submissions/<model-id>/T<n>/{attempt_0,final}/<BlockName>.mo` under package `AIBench` with the task I/O from `tasks/`.
2. Optional `log.json`: `{model, task, repair_iterations, compiler_available, notes}` (+ cost fields for future charts).
3. Run `bench/score.py` and `bench/report.py`.

Do not commit proprietary site metadata. Reference solutions are not contestant submissions.