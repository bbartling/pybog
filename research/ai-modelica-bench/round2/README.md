# AI Modelica/CDL benchmark — Round 2

Round 2 scores contestant CDL against **official LBNL Buildings 14.0.0 ASHRAE Guideline 36 blocks**, not prose specs written by an earlier agent. Round 1 remains in [`../`](../).

| Item | Location |
|------|----------|
| Contestant instructions | [`CONTESTANT_BRIEF.md`](CONTESTANT_BRIEF.md) |
| Task specs | [`tasks/`](tasks/) |
| Task metadata (G36 paths, URLs) | [`task_registry.yaml`](task_registry.yaml) |
| Reference wrappers (organizers only) | [`reference/AIBenchR2/`](reference/AIBenchR2/) |
| Harness + scoring | [`bench/`](bench/) |
| Reference trajectories + manifest | [`results/trajectories/reference/`](results/trajectories/reference/), [`results/reference_manifest.json`](results/reference_manifest.json) |
| Report specification (Phase 2) | [`docs/REPORT_SPEC.md`](docs/REPORT_SPEC.md) |

## Tasks (Phase 1)

| ID | Class | Official G36 block |
|----|-------|-------------------|
| T1 | `DuctStaticTrimRespond` | `Buildings.Controls.OBC.ASHRAE.G36.Generic.TrimAndRespond` |
| T2 | `ZoneSupplyTemperature` | `Buildings.Controls.OBC.ASHRAE.G36.AHUs.SingleZone.VAV.SetPoints.SupplyTemperature` |
| T3 | `SetpointTimeSuppression` | `Buildings.Controls.OBC.ASHRAE.G36.Generic.TimeSuppression` |
| T4 | `EconomizerDamperEnable` | `Buildings.Controls.OBC.ASHRAE.G36.AHUs.MultiZone.VAV.Economizers.Subsequences.Enable` |
| T5 | `ChillerStageUp` | `Buildings.Controls.OBC.ASHRAE.G36.Plants.Chillers.Staging.SetPoints.Subsequences.Up` |
| T6 | `EconomizerOutdoorAirCutoff` | `Buildings.Controls.OBC.ASHRAE.G36.Generic.AirEconomizerHighLimits` |
| T7 | `LeadLagPumps` | *(novel; hand-checked CDL — no G36 block)* |

Upstream documentation for each G36 block (v14.0.0 help + GitHub tag) is listed in `task_registry.yaml`. Wrappers are thin facades in `reference/AIBenchR2/*.mo`.

## Reproduce reference traces

From the repository root, with Docker and the pinned toolchain image:

```bash
export PYBOG_TOOLCHAIN_IMAGE='ghcr.io/bbartling/pybog-toolchain@sha256:0eb0fb3b0d2888a52e5c9b6ea5b1f804b6d32dd3186d84cfcf2ff4314b4f9584'
docker pull "$PYBOG_TOOLCHAIN_IMAGE"
docker run --rm --network none --user "$(id -u):$(id -g)" \
  -v "$PWD:/work:ro" \
  -v "$PWD/research/ai-modelica-bench/round2/results:/work/research/ai-modelica-bench/round2/results:rw" \
  -w /work \
  -e PYBOG_IN_TOOLCHAIN=1 -e HOME=/tmp \
  "$PYBOG_TOOLCHAIN_IMAGE" \
  python3 research/ai-modelica-bench/round2/bench/simulate_references.py
```

Inside the container, `simulate_references.py` copies `reference/`, generates each `AIBenchR2.T*n*Bench` model ([`bench/driver_gen_r2.py`](bench/driver_gen_r2.py)), simulates with OpenModelica 1.26.3, and writes CSVs plus [`results/reference_manifest.json`](results/reference_manifest.json) (wrapper hashes and image digest).

**Results:** [REPORT.md](REPORT.md) · [scores.json](results/scores.json)

Phase 2 scoring (after submissions land):

```bash
cd research/ai-modelica-bench/round2
export PYBOG_TOOLCHAIN_IMAGE='ghcr.io/bbartling/pybog-toolchain@sha256:<digest-from-reference_manifest.json>'
python3 bench/score_r2.py --submissions submissions --reference reference
```

See [`docs/REPORT_SPEC.md`](docs/REPORT_SPEC.md) for the human-facing report checklist.